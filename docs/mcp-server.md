# MCP server — design & scoping

**Status:** **BUILT — v1 (2026-07-04, golden `4867eec`); glossary tools added (#20, 2026-07-12).**
`scripts/mcp_server.py` implements this design (stdio: `search_second_brain` + `get_note`,
plus the exact-match `list_glossary_terms` + `lookup_glossary_term` — §3, task #20), a thin
wrapper over the brain's own `embedder`/`db`/`search_vault`; the MCP SDK is an
isolated optional dep (`requirements-mcp.txt`). Registration is print-and-instruct in
the README for v1 (auto-insert deferred). Build-time decisions settled in
[OQ-6](../open-questions.md#oq-6); tracked in
[PLAN.md](../PLAN.md#milestone-g6--the-ai-interface-reach-the-brain-from-any-project).
This doc remains the design rationale. For the step-by-step user journey (install →
register → enable → use), see [claude-desktop-workflow.md](claude-desktop-workflow.md).

This document scopes an **MCP server** that lets a chat client reach the brain when
it **cannot shell out to local Python**. It is deliberately the *secondary* path —
the emitted `second-brain` skill (Bash → `query.py`) already serves every
CLI/agent client at near-zero standing token cost. Read [PLAN G6](../PLAN.md) first
for why the skill is primary.

---

## 1. Why (and why secondary)

The skill works by having the agent run `python3 query.py "…"` via its Bash tool.
That covers Claude Code, Gemini CLI, and any agent with shell access. It does **not**
cover a chat surface with no local shell — the motivating case is **Claude Desktop**,
where the user chats with the brain but the client can only call **MCP tools**, not
run arbitrary local commands.

Standing cost is the reason it stays secondary: an MCP server's tool schemas load
into context **every session** whether or not the brain is consulted, whereas the
skill uses progressive disclosure (only its name + description preload; the body
loads on invoke) and adds **zero** new tool schema by reusing the existing Bash
tool. So MCP is added *only* for clients the skill cannot serve — never as the
default.

## 2. The constraint that reshapes scope — local vs. web

MCP transport determines which clients are actually reachable, and this is the
single most important scoping decision:

- **`stdio` (local subprocess).** The client launches the server as a local
  process and talks over stdin/stdout. **Claude Desktop supports this.** The server
  runs on the user's machine, so it can read the local vault + `data/brain.db` and
  call the local Ollama server directly. **This is the realistic target.**
- **Remote (HTTP/SSE).** Required for **claude.ai in the browser** — a web page
  cannot spawn or reach a local `stdio` process. But a remote server contradicts the
  brain's **local-first, no-cloud** invariant (SPEC §7): it would mean hosting the
  vault + embeddings + Ollama somewhere reachable from the public web, with auth.

**Scoping conclusion:** target **`stdio` + Claude Desktop only**. Treat claude.ai
web as **out of scope** — serving it would require a hosted brain, which breaks
local-first. Document that limitation rather than pretend the skill/MCP split
covers web chat. (If web access is ever wanted, it's a separate "hosted brain"
project with its own security model, not this server.)

## 3. What it exposes (tools)

Mirror the skill's surface, plus one writer (§3.1):

- **`search_second_brain(query: str, k: int = 5) -> [{source_file, distance, ...}]`**
  The core tool. Embeds `query` with the brain's configured backend and runs the
  same cosine-KNN as `search_vault.py`. Returns **absolute** note paths (the client
  isn't in the brain's cwd), matching what `query.py` already does.
- **`get_note(source_file: str) -> str`** *(optional, likely yes).* Return a note's
  Markdown so the model can read the hit without a second round-trip. Path must be
  validated to live under the brain's `vault/` (no arbitrary file reads).
- **`list_glossary_terms()` + `lookup_glossary_term(term)`** *(**BUILT** — task #20, 2026-07-12).*
  Exact-match, **no-embedding** access to `vault/glossary/` (a non-PARA sibling, kept out of the
  vector index by design — see [glossary.md](glossary.md)). `list_` returns all term names + aliases
  (call it first when unsure a term exists); `lookup_` normalizes (lowercase, strip punctuation,
  spaces/underscores → `-`) + alias-matches (frontmatter `aliases:`) and returns the whole short note,
  with a lead-in-strip miss-fallback (`what is X` → `X`) and `difflib` near-miss suggestions on a real
  miss. The index scans `glossary/*.md` on demand, **mtime-cached on the directory** so a new term
  appears without a restart. Descriptions scope them to explicit "what is X" intent and state the
  glossary is absent from `search_second_brain` — the tool-layer guard that keeps hub-avoidance
  intact. Both register `structured_output=False` like the two above. Behavioral coverage lives in
  `check_mcp_server.py` (the seven-tool surface + the six #20 acceptance checks); its failure modes —
  traversal, substrate disjointness, embedding-free — are the #21 negative suite (§11.1).

- **`add_note(title, para_root, body, tags)` + `list_vault(para_root)` + `get_note_template()`**
  *(**BUILT** — task #5, 2026-07-13; §3.1 below).* The write path, and the browse/template tools
  that let the model decide *where* a note belongs before writing it.

### 3.1 The write path — `add_note` commits **and pushes** (task #5)

v1 was read-only, on the reasoning that an MCP write tool would bypass the git-committed vault
flow and let the cache drift. **The resolution inverts that:** `add_note` doesn't bypass the flow,
it *uses* it. Writing the file and embedding it inline would have been the real bypass — a second
ingestion path forked from the hooks, to be kept in step with them forever. Instead:

- **The commit IS the embed.** `add_note` writes the note and commits it; the **pre-commit** hook
  embeds it and the **post-commit** hook re-hydrates the cache. The note is searchable at once,
  through the one ingestion path the brain already has. Nothing new to keep in sync.
- **The push is what makes it real for anyone else.** A note that lives only on the laptop that
  wrote it is invisible to every other client of the brain (a second machine, a shared or served
  brain — see [big-brain.md](big-brain.md)). Committing without pushing would be a half-measure.

Everything that follows is a consequence of writing to a repo a **human also uses**:

| Hazard | What `add_note` does |
| --- | --- |
| The user has work in progress | Stages **only its own file** and commits with a **pathspec** — never `git add -A`/`commit -a`. Their staged work stays staged, uncommitted. An agent must not author a commit containing someone else's changes. |
| Another client pushed first | Non-fast-forward rejection is *expected* in the multi-client story. Fetch, rebase, retry once. |
| ...and the tree is dirty | **Refuse to rebase** and say so. Rebasing over a user's uncommitted edits from a chat tool is worse than telling them. |
| The push fails anyway | Report it. **The note is committed and searchable locally regardless — a failed push is not a lost note.** Never roll back, never pretend. |
| No remote configured | Commit, and say the brain is local-only. Not an error. |
| Credentials needed, no terminal | `GIT_TERMINAL_PROMPT=0`. The server is headless under Desktop, so a credential prompt has nowhere to appear and would **hang the tool call forever**. Fail fast instead. |
| A traversal payload in the title | The filename comes from a strict **allow-list** slug (`[a-z0-9-]` only), so `../../../etc/passwd` collapses to a plain stem. A resolve-based guard backs it up (defense in depth — and the negative suite confirms *each* layer independently blocks an escape). |
| The note already exists | Refused. `add_note` is **create-only**; use `replace_note` to change an existing note (§3.6). |
| The hooks aren't installed | Then the commit lands but the note is **not** embedded — a silent, confusing failure. Detected via the missing sidecar and reported loudly. |

**Still not offered:** deleting or renaming a note. Both are destructive in a way an edit is
not — a wrong edit is visible in `git diff` and recoverable from the previous commit, while a
delete removes the thing you would compare against.

### 3.6 `replace_note` — changing an existing note (task #67, 2026-10-27)

`add_note` creates and refuses to overwrite. `replace_note` is the other half: it changes a note
that already exists, and never creates one.

**The risk it introduces is a stale write, not a bad one.** A client reads a note, the owner
edits it in Obsidian, the client writes the version it read — and the owner's change is gone,
under a success message. So an edit carries a token:

1. `get_note(source_file, with_hash=True)` returns `{"source_file", "hash", "content"}`.
2. `replace_note(source_file, body, expected_hash)` refuses unless the file still hashes to
   `expected_hash`.

**The token is a whole-file sha256, not `note_view.content_hash`.** This is the one place the
agreed design changed on inspection. `content_hash` runs over the *canonical view*, which strips
`no-embed` and `lexical-only` regions — deliberately, so that editing inside a fence costs no
re-embed. That makes it **blind** to the edits a fence invites: a ticked checkbox, a corrected
phone number. Measured: after ticking a box inside a `lexical-only` fence the content hash is
**equal** while a whole-file digest differs. Used as the token it would have admitted exactly
the write it exists to stop.

**One call, not two.** There is no `get_note_hash` tool, because two calls race: the file can
change between them and hand back a token for content nobody read.

**Order of operations**, and the order is the design:

| Step | Why there |
| --- | --- |
| Resolve + allow-list | Before anything else; "not editable" and "does not exist" are different answers |
| Refuse a missing file | Creating is `add_note`'s job, and silently creating would hide a wrong path |
| Compare the token | The stale-write guard |
| `fence_errors(body)` | On the **new string**, so a malformed fence never reaches disk. A fence that never closes excludes *nothing*, silently — the note still commits and still renders |
| Write | — |
| Encrypt, commit, push | Shares `add_note`'s tail exactly, so there is one write path to keep correct |
| On commit failure, **restore** | `add_note` unlinks a half-written new note; an edit has a previous version, and leaving an uncommitted rewrite behind is worse than the failed commit |

**Editable targets are an allow-list:** Markdown notes under the four PARA roots, plus a small
set of files at the vault root. A deny-list would admit every file type nobody thought of.
Refused: the **glossary** (it has `add_glossary_term`, which cascades a term's links across the
vault — a raw edit would leave that graph stale), `templates/`, non-`.md` assets, sidecars, and
anything resolving outside `vault/`.

**Encryption needs no special case.** `get_note` reads the working tree, which stays plaintext,
so the token describes the bytes a write replaces. Gate 27 asserts that rather than assuming it.

**Where the logic lives.** The allow-list and the token are in `scripts/note_edit.py`, which
imports nothing optional — not in `mcp_server.py`. CI cannot import that module, because the
`mcp` SDK is an optional dependency, so rules left there are checked only by a by-hand tier.
That tier has drifted twice. Gate 27 covers the rules; `check_mcp_server.py` covers the tool.

### 3.7 The status files — what `second_brain_overview` tells a client to read (task #71, 2026-11-25)

**The overview names the inbox and the dashboard, because search never will.** Both files sit at
the vault root, outside every PARA root, so neither is embedded. An agent in the repo learns them
from `CLAUDE.md`. A Desktop client never sees `CLAUDE.md`, so before #71 it never read the inbox
and answered "what should I work on?" from similarity-ranked search. `get_note` could already
read both files; the gap was discovery, not access.

| File | The overview's instruction |
| --- | --- |
| `vault/inbox.md` | At session start, `get_note(..., with_hash=True)`. Handle each message, then delete its line with `replace_note`. Leave an unhandled one with a reason. |
| `vault/dashboard-index.md` | For "what is live / what next / where did we leave off", `get_note` it. After a write changes a project, update that row. A row points at a note; it does not copy the checklist. |

- **A missing file is reported `ABSENT`**, not pointed at. An encrypted brain does not get the
  seeds (`VAULT_SEEDED` skips it), so this is a real case. The overview checks existence only,
  and stays read-only.
- **The rule text is a deliberate duplicate of `CLAUDE.md`**, like the note gate (gate 9). The
  `status-file:<name>` blocks in `CLAUDE.md` are canonical. **Gate 31**
  (`tools/check_status_files.py`) fails when the server copy differs, and `--sync` rewrites it.
  Only the MCP-specific steps (which tool to call) live in the server alone. Generating the text
  at runtime from the brain's `CLAUDE.md` was rejected: the sections also name in-repo commands
  (`doctor.py`, the post-commit audit) that a Desktop client cannot run.
- **This reverses #67's "need-to-know" dashboard.** #67 allowed `replace_note` on the dashboard
  but named it nowhere. Need-to-know turned out to mean never-known.
- **No new tool.** `get_note` and `replace_note` are enough, and each tool is one more thing a
  client must remember.

- **`add_glossary_term(term, definition, aliases)`** *(**BUILT** — task #25, 2026-07-14; §3.3).*
  The write path for the **glossary** — define a term, link it across the vault, commit and push.
- **`list_tags(match)`** *(**BUILT** — task #27, 2026-07-15).* The vault's frontmatter tag
  vocabulary as `{tag, count}` sorted by count — the **only** tool that exposes it, so an assistant
  tagging a new note reuses an existing tag instead of inventing a near-miss that splits the group.
  `list_vault` and `list_glossary_terms` also gained a `match` filter and an **honest cap** (§3.4).

### 3.4 List tools: filter and rank, never paginate or truncate silently (task #27)

The list tools are consumed by a **model**, not a scrolling human, so the primitives are **filter**
and **rank**, not **pagination** — an agent handed "page 1 of 12" either treats it as the whole
truth or burns a round-trip per page. Each takes a `match` substring filter, and results are
**capped** (`SECOND_BRAIN_LIST_CAP`, default 50). The cap is the load-bearing part: a truncated
list that *doesn't say so* reads to the model as "this is everything", so it fails to find a value
and invents one. On overflow the reply's last element is a `{_truncated: …}` marker stating how many
were omitted and how to narrow — a silent cap is a bug, and the MCP tier fails if the marker is
missing. `list_tags` ranks by count so the reusable (common) tags survive the cap;
`list_glossary_terms` returns whole (a controlled vocabulary big enough to page is a smell, not a
requirement); `list_vault` stays *structural* and points the "does a note like this exist?" question
at `search_second_brain`, which answers by meaning rather than by scanning titles.

### 3.3 The glossary write path — `add_glossary_term` (task #25)

`add_note` writes PARA notes; it is allowlist-restricted to the four PARA roots and cannot touch
`glossary/`. So the controlled vocabulary was *readable* from Desktop (#20) but not *writable* —
the same asymmetry #5 closed for notes. This closes it, and its one interesting departure from
`add_note` is deliberate:

**The auto-link cascade is the feature, not a side effect.** Adding a term runs the whole-vault
"link on use" sweep — it wikilinks the term's first occurrence in every note that already mentions
it — and commits the term note **plus every note it linked** in one commit. That relaxes `add_note`'s
one-file-per-commit rule, and the relaxation is principled: `add_note` stages a single file so it can
never sweep up *the user's* in-progress work, whereas the sweep's multi-file edit is **the tool's own
intended output**, not someone else's changes caught by accident. It still stages **only** the files
it created or linked (never `git add -A`), so your unrelated staged work is still safe. **#26 is what
makes this affordable** — a wikilink insertion no longer re-embeds a note, so linking a term across
the vault costs zero re-embeds.

The rest mirrors the glossary's design invariants:

- **Built from the shared scaffold.** Reuses `glossary_new.scaffold()` — the single source of the
  term shape — so a term added over MCP is byte-identical to one added by the CLI. The definition is
  substituted on the stable `Term ? …` marker, not the placeholder's wording, so a scaffold change
  can never silently ship the placeholder (it raises instead).
- **Refuses a collision on the term slug *or any alias*.** The vocabulary is controlled; a duplicate
  key is a vault bug, not a merge. (The server-side index only *warns* on collision and picks
  first-writer — invisible over MCP, so the tool refuses loudly.)
- **Never embedded.** The glossary note is non-PARA, so it stays out of the vector index and the term
  is reachable only through `lookup_glossary_term` / `list_glossary_terms`, never `search_second_brain`
  — the hub-avoidance split that #20/#21 enforce, now held at the write boundary too.
- **A "what earns a term" bar** in the tool description: a controlled vocabulary an assistant can mint
  into freely stops being controlled. Jargon/acronyms/named methods whose *exact* meaning recurs — not
  whole topics (those are `add_note`), not passing mentions.

### 3.2 The gap `add_note` opened — and the gate that closes it

A write tool makes notes *cheap*, and cheap notes are how a brain fills with things nobody will
ever search for. The rules for **what deserves to be a note at all** (durable over transient; the
six-month retrieval test; link don't copy) lived only in the brain's `CLAUDE.md` — which is at the
repo root, so it is **not embedded** (invisible to `search_second_brain`), and which **Claude
Desktop never reads** (it's a Claude Code convention). So the moment `add_note` shipped, a Desktop
assistant could produce a mechanically perfect note about something utterly disposable, and the
tool would dutifully commit and push it. The mechanics were discoverable; the judgment wasn't.

The gate is therefore **deliberately duplicated** into `seeds/templates/new-note.md` — the file
`get_note_template()` returns, and Desktop's only route to it. This is the one place the project
knowingly breaks its own link-don't-copy rule, and the justification is that **the two audiences
are disjoint**: an agent inside the repo reads `CLAUDE.md` and can never call an MCP tool; an
assistant in Desktop reads the template and can never see `CLAUDE.md`. Neither can reach the
other's copy, so there is no "which is right?" to resolve — it is one rule delivered down two pipes
that don't connect, a *delivery* problem rather than a duplication problem.

Leaving a mere **pointer** in `CLAUDE.md` ("go read the template") was rejected: it converts an
always-loaded rule into one the model must remember to fetch, and forgetting is **silent** — the
note still gets written, just unfiltered. A rule whose violation produces no signal is not a rule.

Duplication is only safe if it cannot drift, so drift is made **mechanical, not promised**:
`CLAUDE.md` is canonical, the block is delimited by markers in both files, and **CI gate 9**
(`tools/check_note_gate.py`) fails the build if the two disagree (`--sync` rewrites the mirror).
The MCP tier additionally asserts the gate actually *arrives* — that `get_note_template()`'s text
contains it — because a gate that never reaches the client protects nothing.

**Known limit:** `update_brain.py` never writes `vault/` (it's user data), so an *existing* brain
upgraded later keeps its old template — the same constraint that forced #19's term scaffold into
`glossary_new.py`. This guarantee covers **newly generated** brains. That is also arguably correct:
once the template is in your vault it is *yours*, and `get_note_template()` should return your bar,
not ours.

## 4. Architecture — thin wrapper over existing scripts

The server is a **thin adapter**, not new retrieval logic. It reuses the brain's
own modules so there is exactly one embedding/search implementation:

```
Claude Desktop ──stdio──▶ scripts/mcp_server.py
                              │  reuses, in-process:
                              ├─ embedder.py   (embed the query; same-model invariant)
                              ├─ db.py         (connect w/ WAL + busy_timeout, sqlite-vec)
                              └─ search_vault  (cosine-KNN over data/brain.db)
                                     │
                              Ollama (localhost:11434) + data/brain.db
```

- Resolve the brain root **relative to the server file** (like `query.py`'s
  `parents[2]`) so it works wherever it's installed/symlinked — no hardcoded path.
- Reuse `search_vault.py`'s query path. It's currently a CLI `main()`; scope a small
  refactor to expose a reusable `search(query, k) -> rows` function that both the
  CLI and the MCP server call (avoid shelling out from inside a long-lived server).
- Ensure-cache-on-start like `query.py` (hydrate if `data/brain.db` is missing).

## 5. Concurrency coupling — this is what unlocks OQ-5 layers 2 & 3

The MCP server is a **long-lived reader**: it holds a `db.connect()` open across
many queries while, in another process, a **post-commit `hydrate_cache.py`** may
fire and `unlink()`+rebuild `data/brain.db`. That is exactly the hazard
[OQ-5](../open-questions.md#oq-5) flagged and the reason layers 2 & 3 are scoped
**here**, not earlier:

- **Layer 1 (done)** — `db.connect()` already sets `journal_mode=WAL` +
  `busy_timeout`, so a reader and a writer no longer collide on locking.
- **Layer 2 (build with the server)** — replace `hydrate`'s `unlink()`+rebuild with
  an **in-transaction** rebuild (`DELETE FROM notes`, or temp-table swap) so the
  long-lived reader sees old rows until commit, then new, atomically. Without this,
  the server can observe a missing/half-built DB mid-rebuild.
- **Layer 3 (if needed)** — a `flock` writer lock if overlapping writers
  (post-commit vs. `doctor --repair`) prove real in practice.

**Sequencing:** land layer 2 **before or with** the server; ship layer 3 reactively.

## 6. Dependencies — keep the core lean and CI stdlib-only

The server needs an MCP SDK (the `mcp` Python package). Hard rules:

- **Optional, isolated dependency.** MCP must **not** enter the base
  `requirements.txt` (which the plumbing/CI rely on staying minimal —
  `sqlite-vec` + `apsw`). Put it in an **extra** (e.g. `requirements-mcp.txt` or an
  optional group) installed only by users who want the Desktop path.
- **CI never runs it.** Like `doctor.py`/`update_cache.py`, the emitted
  `mcp_server.py` is **byte-compared + forbidden-ref-scanned**, never executed in
  CI (CI is `test`-backend, no Ollama, no MCP SDK). Generation fires no server.
- **Zero forbidden references** (SPEC §5.2) — nothing devkit-internal leaks in.

## 7. Registration & install

Claude Desktop reads a JSON config (`claude_desktop_config.json`) listing MCP
servers to launch. Follow the installer philosophy already set by
`install_skill.py`: **detect + instruct, `--apply`-gated, never silently mutate a
user's config.**

- Extend `install_skill.py` (or a sibling) with an opt-in step that prints/inserts
  the server stanza — `command: python3`, `args: [<brain>/scripts/mcp_server.py]` —
  into the Desktop config, dry-run by default, idempotent (marker-guarded like the
  `--nudge` block), and reversible via `--uninstall`.
- Detect a missing config/app and instruct rather than create blindly.

## 8. Emission plan (when built)

- `scripts/mcp_server.py` → **verbatim** emit (manifest), like the other scripts.
- `requirements-mcp.txt` (or optional group) → verbatim.
- `search_vault.py` refactor to expose `search()` → still verbatim, byte-diffed.
- README: a short "Use from Claude Desktop (MCP)" section; installer `--help`.
- Prototype in the golden first (build a live server, point Claude Desktop at it,
  confirm a real query returns hits) → vendor → template → `ci.py` green.

## 9. Open questions → [OQ-6](../open-questions.md)

All five build-time sub-decisions are **settled** in
[OQ-6](../open-questions.md#oq-6) now that v1 is built: SDK = official `mcp`
(`mcp>=1.2`); `get_note` shipped in v1; per-brain root resolution; registration =
print-and-instruct for v1 (auto-insert deferred); claude.ai-web confirmed out of
scope. This section is retained as the original design record.

## 10. Verifying the server (dev recipe — no Claude Desktop needed)

An MCP server speaks JSON-RPC over stdin/stdout, so you don't test it by running it
and typing — a **client** launches it as a subprocess and calls its tools. This is
the exact recipe used to accept v1 (2026-07-04); keep it as the reproducible check.

```python
# mcp_smoke.py — drive the server the way Claude Desktop does.
#   pip install mcp            (already in the brain's requirements-mcp.txt)
#   python3 mcp_smoke.py
import asyncio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

SERVER = "/ABSOLUTE/PATH/TO/second-brain/scripts/mcp_server.py"

async def main():
    params = StdioServerParameters(command="python3", args=[SERVER])
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()                                   # MCP handshake
            print("tools:", [t.name for t in (await s.list_tools()).tools])
            res = await s.call_tool("search_second_brain",
                                    {"query": "how do vector databases work?", "k": 3})
            hits = json.loads(res.content[0].text)                 # text block (see §11)
            for hit in hits:
                print(f"  {hit['distance']:.4f}  {hit['source_file']}")
            note = await s.call_tool("get_note", {"source_file": hits[0]["source_file"]})
            print("first note starts:", repr(note.content[0].text[:60]))
            bad = await s.call_tool("get_note", {"source_file": "/etc/passwd"})
            print("outside-vault refused:", bad.isError)           # -> True

asyncio.run(main())
```

(Import `json` at the top. The results arrive as a **text block**, not
`structuredContent`, because of the compatibility decision in §11.)

## 11. Compatibility gotcha — Claude Desktop drops tools with `outputSchema` (2026-07-04)

**Symptom found live:** the server connected, appeared in **Customize → Connectors**
as `second-brain (LOCAL DEV)`, and logged a clean `tools/list` — but the pane said
**"This connector has no tools available,"** so the model never called it. A
standalone Python MCP client (latest SDK) connected to the *same* server and saw
both tools, which localized the fault to Desktop's client.

**Cause:** the tools have typed returns (`-> list[dict]`, `-> str`), so modern
FastMCP auto-advertises an **`outputSchema`** ("structured output," a newer MCP
feature; the server negotiated protocol `2025-11-25`). Claude Desktop's embedded MCP
client (as of this date) predates that field and **silently discards any tool
carrying it**.

**Fix (shipped):** `@mcp.tool(structured_output=False)` on every tool. No
`outputSchema` is emitted; each tool becomes a classic text-output tool every client
accepts, and the return still reaches the model as a JSON text block. Verified end to
end in Claude Desktop after a full restart.

**Lessons for future MCP work here:** (1) **test against the real target client**, not
just a same-SDK Python client — the same SDK speaks the same newest protocol and hides
exactly this skew; (2) prefer classic text-output tools for broad client
compatibility; (3) *"no tools available"* ≠ *"server broken"* — a clean handshake
proves nothing about callability; confirm a real `CallToolRequest` reaches the server
log. Revisit `structured_output` once Desktop's MCP client supports `outputSchema`.
Expected: two tools listed; `search` returns absolute vault paths with cosine
distances (real Ollama backend clusters relevant notes near ~0.3–0.5; the `test`
backend is meaningless-but-nonzero); `get_note` returns Markdown; an out-of-vault
read is refused (`isError: True`). Requires Ollama running for a real brain. The
server prints its own progress to **stderr**, so stdout stays a clean JSON-RPC
channel — if a client ever fails to handshake, suspect something writing to stdout.

## 11.1 Negative / security suite — what the server must *refuse* or *survive* (task #21)

The checks in §10 are the happy path: they prove the server works when used correctly.
`check_mcp_server.py` also drives the failure modes — the security boundary and the
two-substrate isolation — because a contract nobody tests at the edges is a contract that
quietly rots. All of it stays `mcp`-gated (SKIP + exit 0 without the SDK), `test` backend,
no Ollama.

**Path traversal on `get_note`.** `get_note` takes a caller-supplied path, so it is the
server's only untrusted-input surface. The guard resolves the path first and then requires
`vault/` among its parents, which means `..` is collapsed *before* the check. Both halves of
that are asserted: every escape is refused (absolute `/etc/passwd`, a `..` climb out of the
vault, a hop to a real sibling like `config/embedder.toml`, and a relative path — which
resolves against the *brain root*, not `vault/`), **and** a `..` that stays inside the vault
(`<dir>/../<dir>/note.md`) is still served. Refusals must fail *on the vault guard*, not on
an incidental `FileNotFoundError` — a missing file would "pass" a naive test while proving
nothing about the guard. Known gap, out of scope: a symlink inside the vault pointing out
would resolve out and so be refused by the same guard, but nothing in a brain creates one.

**Substrate disjointness.** Semantic search returns only PARA notes; the glossary tools
return only glossary notes. Neither leaks into the other.

**The glossary is embedding-free.** This is the invariant that keeps the glossary out of the
vector index (see [glossary.md](glossary.md) — a definition sits semantically next to every
note that mentions the term, so embedding it would make it a retrieval hub). It is pinned
from two directions, and *both are needed*:

- **Behavioral** — a second server runs against a brain whose vector substrate is destroyed:
  sidecars deleted and `data/brain.db` **poisoned** with garbage bytes. Poisoned, not deleted,
  and that is the whole point: `main()` re-hydrates a *missing* cache on startup, so a deleted
  db is back — empty but valid — before the first tool call, and a glossary that secretly read
  it would still pass. A corrupt db cannot be opened, so any read of the cache now raises.
  Search fails; the glossary must still answer in full.
- **Static** — an AST check that the glossary functions do not so much as *name* `DB_PATH`,
  `brain.db`, `search_vault`, `hydrate_cache`, or `embedder`. This catches the coupling the
  behavioral test cannot see: gating the glossary on `DB_PATH.exists()` changes behavior
  without ever opening the file.

**The suite is itself negative-tested.** Each assertion was confirmed to *fail* when the
invariant it guards is deliberately broken: a naive `".." in path` reject (kills escape
detection), the vault guard removed entirely, the glossary gated on `DB_PATH.exists()`, the
glossary made to query `brain.db`, and `glossary/` added to `PARA_ROOTS` (breaching the
exclusion). A green suite that cannot go red is decoration — the first draft of the
embedding-free check passed against a glossary wired straight into the cache, which is
exactly how the poisoned-db design was found.
