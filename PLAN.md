# Second Brain Devkit — Build Plan

The durable milestone tracker for **this repo** (the generator + system home).

Distinct from:
- the daily plan — single-day, forward-looking. **No longer in this repo** (2026-08-04):
  plans are per-developer and live in the tracking workspace, at
  `<workspace>/.workspace/daily-plans/second-brain-devkit/daily-plan.md`.
- `SPEC.md` — the spec (what the system *is*), not a progress tracker.

Status: `[x]` done & committed · `[~]` in progress · `[ ]` not started

## ▶ Next up (2026-11-17)

Open work only. Each line points at the section that owns it; the detail lives there.

1. **#76 — `doctor` cannot see or repair a vault PDF with no search data.** Report it, and
   rebuild its sidecar and cache rows with `--repair`. Found while cleaning up after #75.
2. **#69 — port `mcp_server.py` to the mcp 2.x API** and lift the `<2` pin.
3. **#49 — encrypted brains drop every non-`.md` vault file.** Instance A is live in shipped
   brains and is a one-line fix (`!/vault/templates/not-a-note.md`). Instance B blocks assets on
   an encrypted brain.
4. **#70 — on an encrypted brain, an MCP write is committed but never embedded.** Found in a
   real encrypted brain; `add_note` blames inactive hooks and `replace_note` claims a re-embed,
   both wrongly. Suspected: the tools encrypt before the hook asks what changed.
5. **#65 — drop checkbox lines from the embed input without a fence.** Found in a real brain: two
   unfenced checkboxes pushed a note over the embed budget.
6. **#66 — a generic md2pdf tool** for rendering a note to a PDF to send.
7. **#71 — make Claude Desktop aware of the inbox and the dashboard.** The MCP server names
   neither file, so a Desktop client never reads the inbox and answers status questions from
   search.
8. **#73 — `replace_note` claims a re-embed for a file outside the PARA roots.** Since #71
   this false line appears on every inbox and dashboard edit from Desktop. Open question:
   should MCP writes keep pushing?
9. **Human passes still owed:** the Desktop e2e suites (#33, #35) and the pure-client
   cross-session test (#36); the review of the #28 partial-commit fix (§6 of
   [docs/partial-commit-index-poisoning.md](docs/partial-commit-index-poisoning.md)); the
   glossary tail (#19, needs an Obsidian window).
10. **Backlog, unscheduled:** #77 doctor misses a stale dashboard row before the commit, #43 usage log, #44 spaced resurfacing, #54 stable graph view, #8b
   auto-link calibration, #12 feature toggles + ablation, #14 Medium post, #11 project rename,
   OQ-5 writer lock, G4 lifecycle, big-brain roadmap.

## Earlier "Next up" entries (2026-07 to 2026-08-14, kept for provenance)
- **Done 2026-08-14 — #42, a brain's committed form is unreadable: bodies and filenames both.**
  All nine steps shipped; **19 CI gates green**. The working tree stays plaintext `.md`, so
  Obsidian, search, embedding and auto-linking are untouched — **encryption is a git-layer
  concern, not a note-layer one**. `enc/<opaque>.md.enc` per note, the name a keyed HMAC of
  the path (so nobody can test whether a brain holds `salary-negotiation.md`) and the path
  itself inside the envelope, which is why **no manifest file is needed** and a two-machine
  brain cannot conflict on one. Off by default, and off means off: `cryptography` is optional
  and every import of it is lazy, enforced by a gate.

  **What the build actually taught, none of it found by a test:**

  - **Git-ignoring the vault blinds everything that asks git what changed.** Four selectors
    went silent (embedding stopped, `add_note` broke); a fifth went *destructive* —
    `update_cache` read the untracking of the vault as the deletion of every note in it and
    **unlinked every sidecar**, wiping the brain's vectors in the one commit meant to be a
    safe migration. Untracking is not deleting; the **working tree** is now the authority.
  - **A canary needs a baseline.** The twin's first verification reported 14 leaks that were
    the scaffold's own vocabulary (`seeds/` ships the notes a brain was seeded from).
  - **Round-tripping bytes is not restoring a brain.** Vectors are never committed, so
    "clone, then decrypt" left an empty search index — the README was wrong until gate 19
    asked the restored brain a question and got nothing.
  - **Enabling encryption cannot reach backwards**, and that limit is now pinned by a test
    rather than promised by a doc.

  Verified beyond CI: the twin (`tools/mirror_brain.py`) mirrored **47 real notes**, passed
  all nine checks, was pushed, and the remote was **confirmed by hand to hold only `.enc`
  blobs**. Known gap, stated rather than counted as covered: the MCP `add_note` write path
  under encryption has no automated test. → [docs/encrypted-notes.md](docs/encrypted-notes.md)
- [x] **#42 spec (kept for provenance) — encrypt a brain's notes at rest so a git remote holds
  nothing readable.** **Steps 1–4 of 8 done (2026-08-13).** **Steps 3–4** — the migration a user
  actually runs: `--enable` / `--decrypt` / `--disable` / `--sync`, plus `--name-of`,
  `--path-of`, `--set-hint`, and the default-deny vault ignore block spliced as a marked
  region. Enable encrypts the content set, untracks the plaintext with `--cached` so the
  working tree is untouched, and commits once; preflight runs **before any write**, so a
  refused migration leaves the brain exactly as it was. Decrypt rebuilds the tree from the
  path inside each envelope and recreates the PARA skeleton from a constant, because no
  directory under the vault is committed at all. **20 end-to-end tests against real git
  repos**, canaries planted separately in a note body, a filename and a subdirectory name;
  mutation-tested with a pass-through encryptor, all three go red. **The tests found the
  limit rather than trusting the doc:** written first against the whole object store they
  *failed*, because pre-migration plaintext is still reachable — so the assertion was
  narrowed to what a commit actually contains, **and a new test now pins the limit itself**,
  which will fail loudly if anyone quietly "fixes" it. Consequence: a brain that has ever
  committed plaintext **cannot be made retroactively private** by switching this on, so the
  twin must start from a history that never held any. **Step 2** — all four blinded call-sites
  now share one selector (`scripts/note_selection.py`) instead of each asking git
  `diff --cached -- '*.md'`, a question git cannot answer once the vault is ignored; plus
  `scripts/passphrase.py` (a file, never a prompt — the MCP server and a pre-commit hook can
  neither of them answer one, and a server waiting on stdin hangs forever), the encryptor's
  working-tree layer, and **CI gate 17** (now 17 gates). 15 tests over both modes, each
  asserting a note is *selected* rather than that nothing crashed; **mutation-tested** by
  restoring the old selector, which turns 5 of the 7 encrypted-mode cases red. Notable calls:
  a missing passphrase **raises** (an empty list is indistinguishable from "nothing changed" —
  the original bug, reintroduced by its own fix); `add_note` stages the blob and titles the
  commit with the opaque name; and the `encryption` key is deliberately **not** in
  `features.toml` yet, since shipping a switch whose documented migration does not exist is a
  trap — it lands at step 5, which is when gate 10's coverage rule starts applying to it.
  **Step 1** — `scripts/encrypt_vault.py` + 36 unit tests
  + `requirements-crypt.txt`, prototyped in the golden and vendored, classified `exclude`
  so no brain receives a module it cannot yet switch on; 16/16 CI gates green, emitted brain
  unchanged. Two findings: the **orphan sweep decrypts nothing** (the name is a pure
  function of the path, so live names are computed and the leftovers *are* the orphans —
  the planned header-decrypt was unnecessary), and **`hashlib.scrypt` needs `maxmem` raised
  explicitly** or OpenSSL's 32 MB cap makes the shipped cost *refuse to run* rather than run
  slowly, which only the people on the defaults would ever hit. The plaintext-absence
  assertion was mutation-tested: stubbing the encryptor to pass bytes through turns it red
  while the round-trip test stays green. **Blocker cleared 2026-08-13** — step 1 had to vendor
  its three files by hand because `vendor_golden.py`/`build_template.py` were broken by the
  golden's tracker migration; that was **#41's scenario arriving early and failing loudly
  rather than leaking**, and #41 is now done, so step 2 has a working loop. A remote-backed brain (`--remote`, shipped in #6) pushes every note in the
  clear to a server the user does not own. Opt-in encryption makes the *committed* form
  unreadable — **bodies and filenames both** — while the working tree stays plaintext
  `.md`, so Obsidian, search, embedding and auto-linking are untouched. **Encryption is a
  git-layer concern, not a note-layer one.** Off by default; a brain that never enables it
  is bit-identical to today's.

  **Design** (full write-up in [docs/encrypted-notes.md](docs/encrypted-notes.md)):
  `vault/projects/foo.md` stays in the working tree and is git-ignored; git tracks
  `enc/<opaque>.md.enc`, where the name is `HMAC(k_name, <path>)` — **keyed** so nobody can
  test whether the brain holds `salary-negotiation.md`, **deterministic** so an unchanged
  note never churns. The plaintext path travels in an encrypted header prefixed to the note
  before encryption and stripped after, so a restore is byte-identical and needs **no
  manifest** — a single mapping file would conflict on *every* concurrent commit of a
  two-machine brain and, being ciphertext, could not be merged. AES-256-GCM +
  scrypt(n=2¹⁷) via `cryptography` as an **optional** dep (the `pypdf` precedent); `age`
  rejected (a binary prerequisite for every user and CI runner). Passphrase from a
  **file outside the repo**, never a prompt — the MCP server cannot answer one without
  hanging (`docs/mcp-hardening.md`). A tracked `enc/keyfile.json` carries the KDF salt, an
  optional **hint**, and a **verifier tag** so a wrong passphrase fails once, clearly,
  before any note is touched.

  **Subdirectories: none of them are committed.** The HMAC covers the *full relative path*,
  so a nested tree encrypts like anything else — and since git tracks files rather than
  directories, ignoring `vault/**` means a subfolder's **name never reaches a tree object**.
  A folder called `divorce/` is a tell even when every note inside it is unreadable. The
  tree is therefore **reconstructed**, not restored: `--decrypt` `mkdir -p`s each header's
  parent, and the PARA skeleton comes from the `seed_vault.py` constant. Notably **no
  `.gitkeep` is committed** — the golden ships them only in the buckets that happen to be
  *empty* (`archive/`, `glossary/`), so committing them under encryption would advertise
  exactly which buckets you use. Known gap: an empty subdirectory does not survive a clone,
  because the only way to represent one is the placeholder that leaks.

  **What makes this a real task rather than a wrapper around AES:** git-ignoring `vault/**`
  **blinds four mechanisms that select work by what git staged**, and none of them fails
  loudly — the "observer goes blind" shape. `embed_staged.py:39` filters staged `.md`, so
  **notes silently stop being embedded on commit** while the hook still exits 0;
  `mcp_server.py:497` runs `git add` on an ignored pathspec, so `add_note` fails mid-commit
  (the #28 poisoning shape); the pre-commit line-count guard never fires again;
  `glossary_autolink_staged.py` goes quiet the same way. Rewiring those to trigger on the
  note being encrypted *is* the work. Commit messages leak too — `note: add {title}` — and
  switch to the encrypted name, keeping traceability at one level of indirection.

  **What is encrypted follows a rule, not a list:** *if `update_brain.py` may overwrite it,
  it is machinery and stays plaintext; otherwise it is content and gets encrypted*
  (`update_brain.py:126`). That yields `vault/**/*.md` minus the one `VAULT_OWNED` carve-out
  `vault/templates/new-note.md` (whose byte-identity with `CLAUDE.md` **gate 9** requires —
  encrypting it would put a build-time invariant behind a passphrase). `GLOSSARY.md` stays
  plaintext: it is documentation *about* the glossary layer, ships with no terms, and is
  byte-identical in the template and in the real brain — the vocabulary itself is one note
  per term under `vault/glossary/`, which **is** encrypted. The classification is **enforced
  by a gate**, so a newly emitted Markdown file cannot ship unclassified, and `GLOSSARY.md`
  is flagged the moment it stops matching the template — i.e. the moment it becomes content.

  **Honest limits, stated up front rather than discovered:** enabling encryption does **not**
  reach back into history — plaintext already pushed stays pushed until the history is
  rewritten. Note count, ciphertext sizes and commit cadence remain visible (size padding
  deliberately out of scope). Losing the passphrase loses the brain *unidentifiably* — with
  names encrypted you cannot enumerate what you lost — so escrow is a documented prerequisite.

  **Acceptance — 20 enumerated cases, and the OFF case lands first.** That a plaintext brain
  commits its notes under `vault/` is asserted in exactly **one** place today
  (`tests/test_pdf_gitignore.py:50`), written as an over-reach guard on the PDF rule rather
  than as coverage of the property: one PARA root, no subdirectory, and it asks
  `git check-ignore` ("would this be ignored") rather than `git ls-files` ("is the content
  actually tracked"). So cases 1–5 widen that net **before** any ignore rule is touched —
  otherwise the regression that "encryption silently stopped committing notes" has nothing
  to catch it. The golden stays plaintext (toggle off), pinning the no-op path bit-identical;
  the ON path gets a **hermetic gate** that generates a throwaway brain (the
  `check_config_matrix.py` pattern), enables, clones, decrypts, and asserts a byte-identical
  round-trip, plus no-churn, stable-name, orphan-sweep, wrong-passphrase, commit-message and
  resumable-migration cases. The load-bearing assertions are the **canaries** — a known
  phrase *and* a known filename absent from a fresh clone's object store and from
  `git log -p` — and they are **mutation-tested**, because a check that greps for absence is
  exactly the kind that passes forever without comparing anything. `enabled` also needs a special-cased gate-10 MATRIX
  entry: its "flip" is a **migration** (`encrypt_vault.py --enable/--decrypt/--disable`), not
  a value.

  **Subtask — a parallel encrypted twin, for the question a fixture cannot answer.** The
  hermetic gate proves the mechanism on throwaway notes; it cannot tell the owner of a brain
  *"my real content is absent from my real git history"*, because a fixture contains nothing
  he would recognise. So the feature also gets a **human-driven twin** at
  `~/second-brain-encrypt/` — a **note-for-note copy** of `~/second-brain/` with encryption
  ON, so every note has a plaintext original to compare against. Same framing as the
  desktop-e2e suites (#33/#34/#35): **not a CI gate**, a thing a person looks at, backed by a
  verifier so that "I looked and it seemed fine" is not the whole check.
  `tools/mirror_brain.py` (**devkit-owned, never emitted** — a script living inside a
  *generated* brain is lost on regenerate, unknown to `update_brain.py`, and would need a
  manifest entry; the real brain stays untouched either way, which was the constraint):
  `--mirror` one-way real→twin (`--reverse` exists for the Desktop write path but is
  explicit and non-overwriting — bidirectional-by-default would put test junk in the one
  brain that matters) — **no MCP server and no skill for the twin**: it is a *copy target*,
  not a brain anybody uses, and a second server would buy another way to write notes nobody
  reads at the cost of both collisions below (`~/second-brain-encrypt` already exists as an
  empty clone of its remote), `--verify` (every note decrypts byte-identically; `ls-files` under
  `vault/` returns only the note template; no real filename **stem** in any tracked path or
  commit message; no real content line anywhere in the object store via `cat-file` over all
  blobs; note counts agree), `--teardown`. **Two one-machine-two-brains collisions**, neither
  severe, both worth writing down: there is **one skill slot** per machine —
  `install_skill.py` symlinks the fixed path `~/.claude/skills/second-brain` whichever brain
  it runs from, so running it from the twin repoints every project's query at the test brain
  (workaround: don't — the twin is driven through Desktop and `git`, and
  `scripts/search_vault.py` works directly; `ls -l` shows the slot, re-running from the real
  brain restores it); and both MCP servers expose identically-named tools, so the twin
  registers under the distinct key `second-brain-encrypt`, ideally only for a run's duration.
  **The twin does get a remote, deliberately** — a leak that never left a local `.git` is not
  the failure mode this guards against, and what a *server* ends up holding is the thing
  being tested. Risk bounded by disposability: a private repo, deleted when the run ends,
  never anything's only copy. Verification still runs locally first, since catching a leak
  before the push is cheaper than after. Sequenced after build steps 1–5, the same
  relationship #34 has to #33.
- **Done 2026-08-13 — #41, the guard now describes a *class*, and the vendor loop runs again.**
  The predicted leak had already half-happened: the live golden was un-bootstrapped from the old
  tracker, so `vendor_golden.py` refused (the refreshed snapshot no longer partitioned the
  manifest — two `.claude/` dev-process files were classified but gone) and `build_template.py`
  died on a cleaning transform anchored to a managed block that no longer existed, **after**
  wiping `template/`. Found by #42 step 1 trying to use the loop, not by a test.
  Fixed on three levels: the manifest drops the two vanished paths and adds the new tracker's
  tokens; `clean_claude` matches a foreign managed block **by shape** (`<!-- x:begin -->` where
  `x` is not `second-brain`) and tolerates its absence, with the "no blank line before the END
  marker" rule now stated outright instead of surviving as a side effect of the old removal; and
  the guard gained `ALLOWED_MARKER_NAMES` — **any** non-`second-brain` managed block is
  devkit-internal by construction, so the next tracker swap is caught on the day it happens
  rather than the day someone remembers to add a name. **Mutation-tested both ways**: a block
  from a tracker called `some-future-tracker` (a name the guard has never seen) and the new
  tracker named in prose are both caught, exit 1. `template/` rebuilt **byte-identical**, so no
  emitted brain changes; 16/16 gates green. *Original description below.*
- [x] **#41 spec (kept for provenance) — the forbidden-reference denylist names one tracker;
  it should describe a *class*.** `tools/check_no_forbidden_refs.py` has `DEFAULT_DENYLIST = ("ai-project-status",)`,
  written when there was exactly one thing that could leak. On **2026-08-04** this repo's
  tracker was replaced by a **git-workspace**, which injects its own marker block into
  `CLAUDE.md` — a block the old denylist cannot see. The guard did not fail; it simply
  stopped covering the thing it exists to cover, which is the worse failure of the two
  because CI stays green.

  **The leak path is real, not hypothetical.** `tests/golden/CLAUDE.md` currently carries
  the old tracker's managed block (vendored in from the live golden, which still has it).
  Emission scrubs it and CI gate `check_no_forbidden_refs` is what proves that. When the
  live golden is stripped of the old tracker and a git-workspace kernel is injected in its
  place — which the workspace's retirement plan requires — `vendor_golden.py` will carry
  the *new* block into `tests/golden/`, and nothing will be watching for it.

  Fix: add the new injector's tokens (`git-workspace`, `create-git-workspace`) to the
  denylist. Consider whether the durable form is a **marker-shape** rule rather than a
  name list — any `<!-- *:begin -->` managed block from a tracker is by definition
  devkit-internal, and a shape-based check would have survived this swap without an edit.

  _Filed by the tracking workspace, which states problems in its members rather than
  fixing them. Nothing here is urgent: the guard is correct for today's content._
- **Done 2026-07-28 — #39, an embed-excluded block so decorative text stays in a note
  without polluting its vector.** A region fenced between
  `<!-- second-brain:no-embed:begin -->` and `<!-- second-brain:no-embed:end -->` is cut from
  `canonical_body()`, so it leaves the embedding, the content hash, and the FTS body together —
  which is what makes **redrawing a diagram free**: no re-embed, no `doctor` staleness. HTML-comment
  markers (Obsidian hides them, so the art renders exactly as written), same
  `second-brain:<feature>:begin/end` shape as the other marked blocks; `marked_block.py` gained a
  *total* read side (`remove_all_blocks` / `unpaired_markers`) because a projection must not throw
  on the malformed note `doctor` is trying to explain. Two **advisory** pre-commit warnings — an
  unpaired marker excludes nothing; a canonical view near the context budget — where
  `estimate_tokens` measures the right thing (**tokens, not lines**: the reconstructed motivating
  note is 50 lines and ~1882 tokens, 10 once fenced). Rejected raising `num_ctx`: art that *fits*
  still degrades the vector. The **unmarked** path is bit-identical and pinned twice, so no existing
  brain reads as stale. Ships in every brain (incl. a `self_test` invariant and an `add_note`
  docstring for the Desktop write path); dev-only `tests/test_note_view.py` (21 tests) + **CI gate
  15**. → [docs/embed-excluded-block.md](docs/embed-excluded-block.md)
- [x] **#39 spec (kept for provenance)** — A note can carry visual, non-semantic content — an ASCII roadmap, a box-drawn diagram — that a *reader* wants but the *embedder* should never see. Two problems today: (1) `canonical_body()` keeps everything except frontmatter + wikilink markup, so the art is embedded, **diluting the semantic vector** with tokens that carry no meaning; and (2) box-drawing/table characters are brutally token-dense, so a note **well under the 300-line guideline can still overflow nomic-embed's 2048-token context** and fail to embed at all (`{"error":"the input length exceeds the context length"}`). **Found by dogfooding, not a test:** adding `projects/career-plan.md` to the real brain (2026-07-20) — a 148-line note with one ASCII roadmap — 500'd on commit; the art had to be stripped by hand to ingest. **Line-count is the wrong proxy for the embed budget** — measure tokens, not lines. Fix: a marker convention (reuse `scripts/marked_block.py` from task #10) fences the decorative region; `canonical_body()` strips it **before embedding** — the same view the content hash / stale-embedding detector (task #30) reads, so editing the art must **not** re-embed or flag the vector stale. Note the design choice: the answer is to *exclude* the block, **not** to raise `num_ctx` — even if a bigger context fit the art, embedding decorative box-art degrades retrieval quality. The marker must be Obsidian-benign (renders as a normal code block for the human). Prototype in the golden → vendor → template → CI gate. → new `docs/embed-excluded-block.md`.
- **Done 2026-07-20 — #38, a source folder you cannot read is no longer reported as empty.**
  Fixed everywhere it surfaces: `list_pdfs` raises instead of returning `[]`, a new
  `folder_readable()` answers the question cheaply, `list_inbox_pdfs` reports `readable`
  alongside `exists` and raises a `ValueError` that *tells the model not to call it empty*, the
  CLI explains the denial and exits nonzero, `add_pdf_guided` stops offering folders it cannot
  read, and `doctor.py` gained `check_pdf_sources` (informational — a protected folder is a local
  setup fact, not a broken brain). Verified end-to-end against the real TCC-denied `~/Downloads`.
  **Negative-tested:** the old expression was confirmed to return `[]` on the same fixture the new
  test raises on, so the test discriminates rather than merely passing. Golden `d5fb3e6`;
  62 golden tests + 14 CI gates green. *Original description below.*
- **~~▶▶ NEXT~~ — #38, a source folder you cannot read is reported as empty.** `add_pdf.list_pdfs`
  tests `folder.is_dir()` (true) and then `folder.glob("*.pdf")` — which **swallows
  `PermissionError` and returns `[]`** — so "denied" and "empty" are the same answer, in the
  function, in the `list_inbox_pdfs` MCP tool, and in that tool's `"exists": true` field. Found by
  **dogfooding, not by a test**: ingesting a real PDF hit macOS TCC on `~/Downloads`, which is
  both a default source folder and protected by default on macOS, so this is on the **happy
  path** for any Mac user. The failure is silent — a CLI/daemon process gets no consent prompt,
  just `EPERM`. Fix: distinguish the two in `list_pdfs`, surface a `readable` signal on
  `list_inbox_pdfs`, and preflight source folders in `doctor.py`. **The fixture worth building is
  a folder the test process genuinely cannot read** — a test that only covers "empty" reproduces
  the bug's own blind spot. Prototype in the golden → vendor → template → `tools/ci.py`.
- **▶▶ NEXT — #34, Desktop e2e against your real brain (disposable-branch harness).** The #33 suite
  assumes a throwaway fixture brain, but Desktop is configured to point at the real `~/second-brain`,
  so a fresh brain means reconfiguring Desktop every run. Instead run the scenarios on a **disposable
  git branch**: `setup.sh` branches off a clean `main` (the write scenarios commit onto the branch;
  the no-upstream push fails harmlessly), paste the #33 prompts in Desktop **unchanged**, then
  `teardown.sh` deletes the branch, re-hydrates the cache, removes orphan sidecars, and **asserts the
  brain is byte-identical** to before. Devkit-only tooling; no emission, no CI gate (human at Desktop,
  like #33). → **[docs/desktop-e2e-disposable-branch.md](docs/desktop-e2e-disposable-branch.md)**.
- **Done 2026-07-16 — #32, tag hygiene as a vault deliverable (Stages 1–6, emitted).** Deterministic
  tooling for tag drift in a living vault: a detector (near-miss / discrimination / overlap /
  format-lint), a backfill applier (dry-run default, idempotent), `tag_lint.py` + `tag_apply.py`
  CLIs, and a **non-blocking** near-miss warning on `add_note` and `add_glossary_term` — the
  near-miss rule shared so lint and the write path cannot drift. Detection is deterministic string
  statistics; only the canonical-form choice needs a human, sandwiched between two mechanical layers.
  Prototyped in the golden (`3431858`), 12 fixture tests assert exactly the planted flags and no
  false positives. **Now emitted into every brain** (manifest `[verbatim]`, **CI gate 13**): the
  detector suite runs against the emitted bytes and the lint CLI is smoke-tested. The lint tool is
  informational (exit 0 on findings); the gate fails on a detector regression. **Deferred:** Stage 7
  (read-only `lint_tags` MCP tool — hold until a brain is big enough to feel drift).
  → **[docs/tag-hygiene.md](docs/tag-hygiene.md)**.
- **Done 2026-07-16 — #33, Claude Desktop e2e (canned prompts + side-effect verifiers).** Closes the
  gap G6 (`check_mcp_server.py`) cannot: it drives a *Python* MCP client, so it is blind to
  Desktop-client bugs (the `outputSchema` drop, §11). No API drives Desktop's GUI, so the driver is
  a **human** pasting ready-made prompts stored in the devkit (`desktop-e2e/`), but the **oracle is a
  script** — 5 verifiers assert deterministic **side effects** (a note created + committed, a
  glossary term defined), never the model's prose; the near-miss/traversal/search bits stay
  human-observed. Validated against a simulated fixture (passes on a correct brain, fails when the
  side effect is absent). Human-in-the-loop **release acceptance, not a CI gate** — same pattern as
  the Obsidian hand-tests. → **[docs/desktop-e2e.md](docs/desktop-e2e.md)**.
- **Done 2026-07-14 — #28, a live content-corruption bug, FIXED.** `add_note`'s pathspec commit left
  the **real index holding the pre-hook blob** when `glossary_autolink` edited the note, so **the
  next commit by anyone silently reverted the link** — observed in the real brain. Fixed + regression
  test under the non-default config, negative-tested.
  → **[docs/partial-commit-index-poisoning.md](docs/partial-commit-index-poisoning.md)**;
  **@david still to review §6** (the judgement calls, not the code).
  It spawned **#29**: CI ran only the *default* config, so the toggle that triggers the bug was
  never on. **A matrix that only exercises defaults does not test the product.**
- **Done 2026-07-14 — #29, CI gate 10: non-default config is now tested.** #28 shipped through a
  green suite because the toggle that triggers it is off by default. Every `features.toml` toggle is
  now flipped off its default at least once — and **the gate reads the toggle space from the config
  file, so a new toggle with no coverage fails the build.** Forgetting is a build error now.
- **Done 2026-07-14 — #26: a link insertion no longer re-embeds a note.** The canonical view strips
  wikilink markup before hashing/embedding, so auto-linking a term across the vault now costs
  **zero** re-embeds — while a real prose edit still re-embeds. It also closes the feedback loop the
  design only half-shut: the loop was barred for frontmatter but the body (where `glossary_scan`
  writes its links) was still being embedded verbatim, round-tripping the system's own output into
  its own vectors.
- **Done 2026-07-14 — #25 `add_glossary_term`: the glossary is now writable from Claude Desktop.**
  Define a term, and it link-cascades across the whole vault in one commit (the cascade is the
  feature) — #26 made that nearly free. Eighth tool; refuses slug/alias collisions; never embedded;
  the "what earns a term" bar is in the description. → [mcp-server.md §3.3](docs/mcp-server.md).
- **Done 2026-07-15 — #30: doctor now detects a stale embedding** (a vector that predates the note's
  current canonical view) and `--repair`s it; `update_brain` warns on a view-defining change. CI gate
  11. The silent-staleness #26 could leave in an upgraded brain is now loud.
- **Done 2026-07-15 — #24: nothing the server does can hang.** The embedder's HTTP call is bounded
  (a stalled Ollama errors, not hangs), and git subprocesses spawn non-interactively with DEVNULL
  stdin, ssh BatchMode, and a caught timeout. CI gate 12, negative-tested.
- **Done 2026-07-15 — #27: list tools are bounded + filterable, and `list_tags` exposes the tag
  vocabulary** (filter/rank not pagination; a silent cap fails CI). Nine-tool surface.
- **▶▶ NEXT — #23** (investigate shipping the brain as a Claude Code plugin — docs/research, no code).
  Still human-blocked: the #28 review + the glossary flashcard/graph Obsidian hand-test. Still human-blocked: the #28 review + the glossary
  flashcard/graph Obsidian hand-test.
- **▶ STANDING MANUAL ACCEPTANCE — run `desktop-e2e/` (task #33).** After any Claude Desktop update
  or MCP-surface change, run the human-driven e2e: generate a throwaway fixture brain, point Desktop
  at it, paste `desktop-e2e/prompts/01..05`, then `python3 desktop-e2e/verify/run_all.py --brain
  <fixture>`. Confirms the write-time `TAG HINT` (#32) and the tool contract survive the **real**
  Desktop client — the class of bug G6's Python client cannot see (the `outputSchema` drop). Not a
  CI gate; blocked on a human at the app. → **[docs/desktop-e2e.md](docs/desktop-e2e.md)**.
- **Also open, from #26 — [#30] stale vectors after an embed-view change.** `update_brain` ships a
  new canonical view but never re-embeds, so an upgraded brain silently holds vectors built by the
  *old* view. The real brain is correct only because the migration was run **by hand** — and a
  migration that depends on remembering is not a migration. `doctor.py` should detect the stale
  hash and `--repair` it.
  *Recorded dissent on ordering:* **#24 arguably belongs first.** #25 is a feature; #24 is a live
  defect in shipped code — the embedder's `urlopen()` has **no timeout**, so a cold Ollama model
  load can hang the server **forever**, reachable from both `search_second_brain` and `git commit`.
  A new write tool sits on top of that same substrate. The user's call stands; noting it so the
  order is a decision, not an oversight.
- **Then — the glossary tail (needs a human at an Obsidian window).** Both remaining glossary
  items are docs-only but **cannot be verified from CI** (it never opens Obsidian), so each now
  carries a hand-test as its acceptance criterion: install the *Spaced Repetition* plugin and see a
  term render as a card, and add the graph colour group — settling which query actually works
  (`path:glossary/` vs `tag:#glossary`; the docs currently contradict each other, which is proof
  nobody has run it). Blocked on a human, not on code.
- **Done 2026-07-28 — #40, an upgraded brain now receives its documentation, not just its code.**
  `CLAUDE.md` joins `README.md` as a managed block: same markers, same splice, user space
  outside preserved byte-for-byte. A **marker-less** file (a brain older than the markers) is
  no longer skipped in silence: it is named on every run and **adoptable** via an opt-in
  `--adopt`, which writes the devkit block **first** (agents read top-down) and keeps the
  previous file verbatim below a prune notice. The flag is the consent — a marker-less file
  cannot be told from one whose owner deliberately deleted the markers, so the report names
  both readings rather than guessing.
  **Course correction, same day:** the first cut made only `CLAUDE.md` adoptable, on the theory
  that a stale README is at least *visible* to its human reader. Dogfooding killed that — the
  real brain's README was 142 lines behind and missing an entire feature section (#39's own).
  **"A human will notice" guards against wrong content, never against missing content:** you
  cannot see prose that was never written. Both files are adoptable on the same terms
  (`55fae4b` adopt, `a15e389` prune — the pruned copy still called hybrid search "not yet
  built", years after it shipped).
  **Dogfooded on `~/second-brain`** (`77f2ce7` adopt, `04a35a3` prune): adoption surfaced a
  `<!-- task-system:begin -->` block the devkit body knows nothing about — **a wholesale
  replace would have deleted it silently**, which is the case that justifies preserve-don't-
  replace. Two smaller findings: the sign-off was lying (reporting the gap then printing
  `✅ already up to date` restores the very silence the task exists to end — now a warning,
  asserted by the gate), and the emitted template must be a **fixed point of its own splice**
  (a blank line added for readability made a *pristine* brain report CHANGED forever; gate 8
  caught it). **Follow-on CLOSED 2026-08-03:** `vault/templates/new-note.md` duplicates the
  note gate that gate 9 keeps in sync with `CLAUDE.md` but sat under the preserved `vault/`, so
  an upgrade could leave a brain violating a build-time invariant. Shipping it as a *report* was
  half a fix; it is now the **one named exception** (`VAULT_OWNED`) and is refreshed on every
  upgrade. A carve-out of one path, not a relaxed `vault/` rule — the file is devkit-owned in
  everything but location (it lives there only so Obsidian's Templates plugin can reach it, and
  `templates/` is not a PARA root, so it is never embedded or searched). Gate 16 asserts both
  halves: the template refreshes, and a real note beside it survives untouched. **CI gate 16**
  (`tools/check_claude_block.py`, 9 checks). → [docs/readme-managed-block.md §6](docs/readme-managed-block.md)
- [x] **#40 spec (kept for provenance)** — `update_brain.py`
  refreshes tooling but lists `CLAUDE.md` in `PRESERVE_FILES` and skips a marker-less
  `README.md`, so a brain created before a feature gets the *code* and never the *prose that
  says the code exists*. New brains are fine (both files are emitted — `CLAUDE.md` is a
  `cleaned` manifest entry), which is what makes this **invisible**: every generated-from-scratch
  check passes, and only a real, upgraded brain is missing the docs. **Found by dogfooding #39:**
  `~/second-brain` took the tooling cleanly, then needed its `CLAUDE.md` and vault note template
  hand-edited to learn the no-embed convention — and a feature nobody is told about does not get
  used, which is the whole failure mode.
  **Fix:** apply the task-#9 pattern already proven on the README — a devkit-owned marked block
  inside a user-owned file (`scripts/marked_block.py`, `docs/readme-managed-block.md`) — to
  `CLAUDE.md`, so `update_brain` splices the directives while personal notes outside the markers
  survive byte-for-byte. Two wrinkles the README case did not have: (a) an **existing** brain's
  `CLAUDE.md` has no markers yet, so the first upgrade must *adopt* the file (insert the block)
  rather than skip it, and skipping is what the README does today — decide deliberately which
  behaviour is right for each; (b) `vault/templates/new-note.md` lives under the preserved
  `vault/`, and it duplicates the CLAUDE.md note-gate under **CI gate 9**, so leaving it stale
  makes an upgraded brain violate an invariant the devkit enforces at build time. Consider whether
  gate 9's equality check should extend to the upgrade path. Acceptance: upgrade a brain whose
  `CLAUDE.md` carries user edits, assert the directives land, the user's text is untouched, the
  splice is idempotent, and gate 9 still holds afterwards.
- **Done 2026-07-28 — #8a, auto-linking is on across the whole vault.** `autolink.py --apply` run
  on `~/second-brain` (29 notes): **16** notes gained a `related_auto:` block, **7** had theirs
  revised, **5** came out byte-identical, and a re-run reports 0 changes — the idempotence the
  managed block exists for. Committed `bd74fe7` in the brain.
  **Framing correction:** #8a was *not* a first turn-on. An earlier apply (`d7467ed`) had already
  linked the 12-note tech cluster; the 17 college/career notes added since had never been linked.
  So the real deliverable was a **refresh over a grown corpus**, and that is the mode the feature
  will actually live in.
  Findings worth keeping: (a) **`t_max` never fired** — every one of the 145 directed distances
  fell under the 0.45 default (max 0.4287), so **mutual-KNN alone selected every link**, confirming
  §2.1 on real data; (b) it held the two topic clusters **disjoint** — no college note linked a
  tech note; (c) **the embed invariant paid off visibly** — 23 edited files moved **zero** vectors
  (the pre-commit hook printed `skip (substance unchanged)` for all 23) and `doctor` stayed green,
  because `related_auto:` lives in frontmatter, which the canonical view excludes.
  **Churn note (fed #8b, now closed):** links *dissolve* as the corpus grows — `knowledge-management` lost its
  only edge because it fell out of `second-brain`'s top-5 and the mutual condition broke. That is
  exactly the churn the `t_hi`/`t_lo` hysteresis band is meant to damp, and it now has a concrete
  reproduction rather than a hypothesis. **#8b was CLOSED 2026-08-03** — the corpus was finally
  run and refuted its premise; see the Track-B entry below.
  (#23 plugin route is CLOSED.)
- **Done 2026-07-13 — the note-quality gate reaches Claude Desktop (follow-on to #5).** `add_note`
  made notes cheap to add, which is exactly how a brain fills with things nobody will ever search
  for — and the rules for *what earns a note* lived only in `CLAUDE.md`, which is unembedded **and**
  never read by Desktop. The gate is now **deliberately duplicated** into the note template (what
  `get_note_template()` returns), justified because **the audiences are disjoint** — an in-repo
  agent can't call an MCP tool, a Desktop assistant can't see `CLAUDE.md`; one rule, two pipes that
  don't connect. A pointer was rejected: it trades an always-loaded rule for one the model must
  remember to fetch, and forgetting is **silent** (the note still gets written, just unfiltered).
  Drift is made impossible rather than promised — **CI gate 9** (`tools/check_note_gate.py`, CI is
  now 9 gates) fails the build if the copies disagree, and the MCP tier asserts the gate actually
  *arrives* in `get_note_template()`'s text. Both negative-tested.
- **Done 2026-07-13 — #5 `add_note`, the write path.** You can now add a note to the brain **from
  Claude Desktop**: it creates the note, commits it (which is what *embeds* it — so it is searchable
  immediately) and pushes it, so the note reaches the brain's other clients rather than living on
  one laptop. The MCP arc is closed: seven tools, happy path + failure modes, every assertion
  negative-tested. See #5 below.
- **Also unblocked:** the real-brain auto-link `--apply` calibration (task #8 — the bench corpus
  proved a confident `t_max ≈ 0.30`).
- **Done 2026-07-13 — #21 MCP negative / security suite.** The MCP tier now tests what the server
  must **refuse** (path traversal on `get_note` — the one untrusted-input surface) and **survive**
  (its vector cache destroyed), not just what it does when used correctly. Headline lesson, learned
  the hard way: **a test whose setup the system silently repairs proves nothing** — deleting
  `brain.db` to prove the glossary never reads it is vacuous, because the server re-hydrates a
  missing cache on startup. Poison it instead, and pin the invariant statically too. See #21 below.
- **Done 2026-07-11 — #22 IT-corpus ablation bed (+ hardened).** Authored
  `tests/seed-corpus/queries.jsonl` + a `--corpus {bench,it}` flag on `tools/ablation.py`, then
  **hardened** the query set (lay/symptom phrasing) to restore headroom (recall@1 0.675, recall@5
  0.975). **Methodology finding:** the nomic-vs-mxbai ranking **flips with query phrasing** (mxbai
  won the first set +13pp, nomic the second +7pp, the hardened set a tie) — so the earlier "mxbai
  decisively wins" was a phrasing artifact, **not** a robust embedder win. Stable across all sets:
  symmetric prefix hurts, canonical view flat. The hardened set is now the honest bed for #3.
- **Done 2026-07-12 — #20 glossary over MCP.** Exposed `vault/glossary/` through two exact-match,
  no-embedding MCP tools (`list_glossary_terms` / `lookup_glossary_term`) so an assistant can
  *discover and use* the glossary — definitions stay out of `search_second_brain` on purpose (hub
  avoidance), enforced in the tool text. mtime-cached index, alias + normalized matching, near-miss
  suggestions; `check_mcp_server.py` at the four-tool surface + six acceptance checks, MCP tier + CI
  green. Built on #19's namespace. Its negative/security depth lands in **#21**.
- **Done 2026-07-11:** **#12 increment 2** — extended `tools/ablation.py` with the two index-time
  ablations (canonical view ON/OFF, embedder model swap nomic vs mxbai-embed-large) + a memoized,
  model-parametrized embedder. Results ([benchmark-corpus §6](docs/benchmark-corpus.md)): canonical
  view is retrieval-**flat** (its value is graph legibility, not search); the model swap is a
  **wash** on far-apart domains (the lever needs closely-related topics); the symmetric task prefix
  measurably hurts. **Decision:** defer `config/features.toml` (Half B) — no built feature is
  situational; the config surface waits for #3/#7. Devkit-side only, CI 8/8 green, nothing emitted.
  **Half B now BUILT 2026-07-12** as **#3 increment 2** — `config/features.toml` shipped with the
  first genuinely situational toggle (`hybrid_search` on/off + `rrf_k`), the query-time lever the
  index-time features never gave it. See #3 in [Retrieval quality](#retrieval-quality-backlog-surfaced-2026-07-04).
- **Done 2026-07-10:** **#15 COMPLETE** — 200-note diverse corpus + 30-query eval set + corpus-driven
  tooling; **acceptance passed on real Ollama** (purity@1 98%, separation +0.136, retrieval top-5
  30/30, the performing-arts trio separates). #18 (corpus-separation decision — grade the #16/#17
  corpus *supervised*; IT = supervised + adversarial, #15 = unsupervised); scoped #19 (glossary
  layer) + seeded a PARA(G) glossary in the real brain.
- **Then queued:** #12/#13 (feature
  catalog + ablation harness), #3 (hybrid FTS5 retrieval), #5 (`add_note` write tool), #19 (glossary
  controlled-vocabulary layer — local-first brain feature, alongside #3/#8), #20 (glossary over MCP
  — exact-match lookup/list tools, depends on #19), #21 (MCP negative/security tests — path-traversal
  now, glossary-isolation with #20), #22 (IT-corpus query set + `--corpus` flag — the hard-topic
  ablation bed, DONE + hardened — embedder ranking flips with query phrasing, no robust winner).
- **Done recently:** #9 README managed block (2026-07-09: markers around the golden/template README
  body + `update_brain.py` splices the devkit block into a brain's existing markers, preserving the
  user's preamble/appendix; hermetic CI gate 8/8 — closes the #10→#8→#9 thread);
  #17 test-corpus clustering improvement (2026-07-09: rewrote all 100 notes
  ~3× longer + topic-anchored; purity@1 69%→79%, purity@5 55%→75%, separation +0.053→+0.072 —
  84%/+0.086 under the `clustering:` prefix; only bodies changed, tooling untouched);
  #16 test-corpus seed/teardown utility (2026-07-09); #8 auto-linking
  (2026-07-08: canonical view + nomic prefixes + KNN calibration + `related_auto:` write path +
  Obsidian-format CI gate + `content_hash` skip-gate; `--apply` deferred to #15). Bigger roadmap:
  big-brain Approach A (sync loop on task #6), then Approach B (Postgres, capability-gated).
- [x] **Remote-backed brains — connect a new brain to a git remote at creation
      (task #6; BUILT 2026-07-07).** `create_second_brain.py --remote <URL>` (+ `--no-autosync`):
      after `git init` + first commit + hooks, `git remote add origin` + `git push -u
      origin HEAD`. **Preflight (detect + instruct, never configure creds), run BEFORE
      generating so a failure creates nothing:** git identity set, `git ls-remote <URL>`
      authenticates + reaches, remote **empty** — each fails early with the exact fix.
      The push runs **after** the local brain is complete, so a mid-push failure still
      leaves a usable local brain (prints how to push by hand). **State:** a per-machine,
      uncommitted `secondbrain.autosync` git config — **auto-sync ON by default** whenever
      a remote exists (absent/`true` → on); `--no-autosync` writes `false`; cloned peers
      auto-sync by default. This task *sets* it; big-brain Approach A *consumes* it (the
      sync loop is out of scope here — connect-at-creation only). README gained a "Back it
      up / share it (git remote)" prerequisites section; the devkit **CLAUDE.md** pointer
      updated. **Hermetic CI coverage** (`tools/check_remote_sync.py`, wired as `ci.py`
      gate 6/6): connect → push → clone-as-peer → autosync default/`--no-autosync` → both
      preflight rejections (non-empty + unreachable, non-destructive), all against a local
      **bare repo** (`file://`) — git + stdlib only, no network/creds, so it lives in the
      gate (unlike the Ollama/`mcp` opt-in checks). Emitted brain unchanged (Mode A ≡ B,
      45/45). Full design in [docs/remote-backed-brains.md](docs/remote-backed-brains.md).
- [x] **Author two devkit docs (done).** (task #4)
  - [x] **`docs/source-map.md`** — inventory of every source file (emitted brain
        `scripts/`+`skill/`, devkit `tools/`, hooks/config) with a one-line purpose,
        grouped by role, cross-checked against `emit-manifest.toml`. Referenced from
        `README.md` (Project Layout) + `CLAUDE.md` (Where things are specified).
  - [x] **`docs/claude-desktop-workflow.md`** — the consolidated end-to-end Claude
        Desktop journey (own/generate a brain → deps + Ollama → embed → register with
        the absolute-interpreter gotcha → enable connector → use → verify → the
        `outputSchema` lesson), linking the README steps + `mcp-server.md` §10/§11.
- Then the previously-queued work: MCP CI coverage (tasks #1 py_compile, #2 behavioral),
  `tools/update_brain.py` (G4), hybrid FTS5 retrieval (task #3, backlog).

> **Sequencing — read first.** Do **not** start the generator milestones (G1+)
> until the brain (`../second-brain-test/`) is working and committed. The brain is
> built prototype-first; this devkit then *productizes* it. Use the brain's
> `PLAN.md` + git history as the spec for what to generate. Working all repos at
> once is intentionally avoided.

## Milestone 0 — System docs ✅
- [x] `SPEC.md` — system & generator spec (three-repo workflow, roles, knowledge flow, lifecycle, validation loop, non-goals)
- [x] `CLAUDE.md` — trimmed to devkit scope; product detail moved to the product docs; pointers added
- [x] `README.md` — authoritative-specs callout; removed the duplicated sidecar schema
- [x] `open-questions.md` — OQ-1 decided (interim: golden = standalone sibling repo)

## Milestone G1 — Generator core (after the brain works)  ✅
The brain (`../second-brain-test`) is complete through M2 + Task 0004, so G1 was
unblocked. **Done:** strategy → manifest → golden rework → templatize → `generate()`
+ Mode-A runner. A generated brain is emitted from the tracked `template/` tree and
the seed-vault post-step, and validated by the Mode-A harness (guard + self-test +
structural diff, all green). **Next: G2's semantic tier and/or G3 (Mode B).**
The generator is a **pure function** `generate(target, params)` that writes a
brain scaffold into `target` — the shared core both generation modes call
([SPEC §5.1](SPEC.md); validation = Mode A, production = Mode B).
- [x] Choose template strategy — DECIDED (2026-07-01): **copy a tracked template
      tree** (no engine); the template is a *curated, cleaned subset* of the
      golden ([SPEC §5.2](SPEC.md)). No parameterization exists yet, so a copy
      suffices; revisit if a real per-brain variable appears.
- [x] Author the emit **manifest** — `emit-manifest.toml`: every golden file
      classified into `verbatim`/`cleaned`/`generated`/`exclude` (24/4/5/8).
      Source of truth for "what a brain contains" (G1) + the G2 diff's include
      list. `tools/check_manifest_partition.py` proves it partitions the golden's
      41 tracked files exactly (no missing/extra/dup) — verified passing.
- [x] **Golden rework (prototype-first, in `../second-brain-test`)** before
      templatizing ([OQ-4](open-questions.md#oq-4)):
  - [x] `SPEC.md` is `exclude`d from emission but **kept in the golden** as its
        build-time design reference (promotion to the devkit stays at
        [G4](#milestone-g4--lifecycle)/mothball, not now). Scrubbed its `SPEC.md §X`
        pointers from the golden's *emitted* files (scripts, hook, `.gitattributes`,
        `tests/README.md`) so a brain is coherent without it. Golden `self_test`
        green. (golden `f675fe3` + `e934dcb`.)
  - [x] **Rewrote `README.md`** as the brain's operational guide (Setup → Everyday
        use → Layout → How it works → Registering). The golden keeps its
        "golden reference" top note → local `SPEC.md`; the emitted variant swaps
        that for a **provenance back-reference to the devkit** at templatize time.
        (golden `9ed9356`.)
- [x] Templatize the reworked golden into the devkit-tracked `template/` tree —
      `tools/build_template.py` copies the 24 `verbatim` files byte-for-byte and
      transforms the 4 `cleaned` ones (strip the `ai-project-status` block +
      North-star + golden-isms from `CLAUDE.md`; drop `register.py`'s
      ai-project-status note; swap `README.md`'s top note for the devkit provenance
      line; `GEMINI.md` → `CLAUDE.md` symlink). Fail-loud anchors; runs the
      forbidden-ref guard (zero hits) and the 24 verbatim files are byte-identical
      to the golden. 28 files emitted.
- [x] Scaffold: `generate(target, params)` (`tools/generate.py`) — copies
      `template/` → target (symlinks + modes preserved) then runs the seed-vault
      post-step (the emitted `scripts/seed_vault.py`, `seeds/** → vault/**`). No
      embed step: the `test` fixtures ship pre-embedded in the template and
      live-vault sidecars are git-ignored/not emitted (OQ-3). Emits exactly the
      manifest's 33-file set (28 emitted + 5 `vault/**`); the 5 vault files are
      byte-identical to the golden. Refuses a non-empty target unless `force`
      (protects Mode-B user data, G3). The Mode-A runner (`tools/run_sandbox.py`)
      wipe-and-regenerates `sandbox/scratch/` every run, then gates on the
      forbidden-ref guard + the brain's own `self_test.py` + the structural diff —
      all green.
- [x] Sidecar policy ([OQ-3](open-questions.md#oq-3)): gitignore live-vault
      sidecars; emit committed `tests/fixtures/vault/` (`test` backend) + a `type`
      field pinned to `test`. Carried into the template (verbatim `.gitignore` +
      committed fixtures) and verified end-to-end: the generated brain's
      `self_test.py` reproduces the fixtures byte-for-byte and the G2 diff confirms
      no live sidecar is emitted.
- [x] Emit `scripts/self_test.py` (structural self-test) into every generated brain
      — ships verbatim in the template; runs green *inside* the generated scaffold
      as Mode-A gate 2/3.

## Milestone G2 — Validation harness  ✅
Two complementary tiers (see [OQ-2](open-questions.md#oq-2)):
- **Structural tier** — the acceptance oracle. `test` embedder, byte-exact diff.
  - [x] `sandbox/scratch/` wipe-and-regenerate runner (never test stale state) —
        `tools/run_sandbox.py` (Mode A). Gates on the forbidden-ref guard +
        the in-scaffold `self_test.py` + the structural diff (3/3), all green.
  - [x] Diff generated output vs the golden (`../second-brain-test`) → clean diff =
        acceptance test. `tools/check_structural_diff.py` — manifest-driven: the
        generated tree must be **exactly** the emitted set, byte-for-byte
        (`verbatim` + `vault/**` vs the golden, `cleaned` vs their `template/`
        variant since the golden holds the *un*cleaned original), with no stray
        files. 33/33 match. Negative-tested: catches DIFF / MISSING / SYMLINK-DIFF
        / EXTRA and exits non-zero. Wired as Mode-A gate 3/3.
  - [x] Confirm determinism (the `test` embedder) makes the diff stable — the diff
        is byte-exact and repeatable: the vault notes are plain copies and the only
        committed vectors are `test`-backend fixtures (no neural float drift, OQ-3).
        Two consecutive wipe-and-regenerate runs produce an identical clean diff.
  - [x] Forbidden-reference guard ([SPEC §5.3](SPEC.md)) — `tools/check_no_forbidden_refs.py`
        greps the generated tree against a denylist (`ai-project-status`) and
        fails on any hit. Now wired into `tools/run_sandbox.py` as gate 1/3 over
        the freshly-generated `sandbox/scratch/` tree — green.
- **Semantic tier** — opt-in, local, real `ollama` embedder. Asserts *behavior*,
  not bytes (never byte-diff a neural model — brittle even same-machine).
  **Unblocked (2026-07-02):** Ollama + `nomic-embed-text` available; the real
  embed→hydrate→search path is validated (correct top-1 retrieval with clear
  separation). Depends on the runtime setup in [G5](#milestone-g5--runtime-setup-ollama--embedder).
  - [x] Retrieval-quality check: known queries put expected notes in top-k / above
        a cosine threshold. `tools/check_semantic_retrieval.py` — generates a brain,
        `embed_vault.py` (ollama) → `hydrate_cache.py` → `search_vault.py`, asserts
        each distinct-phrasing query ranks the expected note #1 under a distance
        threshold. **4/4 pass** (top-1 distances ~0.25–0.41). Embedding primitive:
        `scripts/embed_vault.py` (golden `135bcfb`, now emitted).
  - [x] Exercises the real production path (Ollama call, 768-dim check, L2-normalize,
        sqlite-vec KNN) that `test` never touches.
  - [x] Gated on Ollama being available; **not** part of the portable/CI acceptance
        gate — prints SKIP + exits 0 when Ollama/model absent (verified), so CI
        stays stdlib-only. Run on demand: `python3 tools/check_semantic_retrieval.py`.

## Milestone G3 — Production generation (Mode B)  ✅
The durable product path ([SPEC §5.1](SPEC.md)): generate a real, persistent brain
the end user owns — distinct from the throwaway `sandbox/scratch/` of G2.
`tools/create_second_brain.py` is the end-user entry point (`python3 tools/create_second_brain.py ~/my-brain`).
- [x] Generate to a **user-chosen path** (not `sandbox/`) — calls the same
      `generate()` core as Mode A, so nothing about the output is mode-specific.
- [x] Refuse to overwrite a non-empty target unless `--force` — `generate()`'s
      guard fires before any git work; verified it declines and leaves no dir.
- [x] Bootstrap the generated repo as its **own** git repo: `git init` +
      `core.hooksPath .githooks` + first commit. History starts at generation,
      owned by the user. First commit is `--no-verify` so it never depends on a
      working embedder (fixtures ship pre-embedded; live vault sidecars are
      git-ignored); the wired hook then embeds the user's *subsequent* note commits
      — verified end-to-end (a note commit fires the hook, writes a gitignored
      sidecar, commits only the note).
- [x] **Never** nest the generated repo inside the devkit's git (OQ-1 antipattern)
      — refuses if the target's location is already under any git repo (checks the
      parent's toplevel); verified it rejects a path inside the devkit and creates
      no dir. The brain's own toplevel == itself, not the devkit.
- [x] Assert Mode A ≡ Mode B — the Mode-B tree passes the *same*
      `check_structural_diff.py` oracle (33/33 vs the golden), because both modes
      call the identical `generate()` core. So production is trusted without
      re-diffing.
- [x] Document the end-user "generate your brain" flow — `README.md` "Generate a
      brain" section + `create_second_brain.py`'s own `--help`/docstring.

## Milestone CI — Self-sustaining automation  ✅
Robust, hands-off regression checking on every push/PR. **Hard requirement: the
devkit is self-contained — CI checks out only this repo and never reaches the
external golden.** That forces the long-deferred [OQ-1](open-questions.md#oq-1)
resolution: vendor the golden's *expected output* **into** the devkit as a tracked
regression baseline (Option A). The live `../second-brain-test/` reverts to a
hand-prototyping surface only, and its mothball ([G4](#milestone-g4--lifecycle))
gets closer. Vendoring loses no coverage: the pre-commit hook is still exercised
**for real** via Mode-B generation (`create_second_brain.py` git-inits and the hook fires on
a note commit), so the vendored golden only needs to be static expected output.
- [x] **Vendor the golden (resolve [OQ-1](open-questions.md#oq-1) → Option A).**
      `tools/vendor_golden.py` snapshots the live golden's 42 *tracked* files
      (`git ls-files`; symlinks + exec bits preserved, no `.git`/git-ignored
      artifacts) into the devkit-tracked `tests/golden/`. A **dev-machine** step,
      run by hand when the live golden changes; **CI never runs it** — the committed
      snapshot is what CI diffs against. The sync self-gates: it runs the partition
      check over the fresh snapshot and fails loudly if the golden no longer
      matches the manifest. All 42 files track cleanly (the vendored `.gitignore`
      ignores none of them; fixture sidecars included).
- [x] **Repoint the harness at the in-repo golden.** `check_structural_diff.py`,
      `check_manifest_partition.py`, `build_template.py`: `GOLDEN` → `REPO_ROOT/tests/golden`.
      Partition now enumerates `tests/golden/` via a filesystem walk (no external
      `git ls-files`), fully self-contained. Verified: partition green,
      `template/` rebuilds byte-identical from the snapshot, Mode-A diff 33/33.
- [x] **`.github/workflows/ci.yml`** — on push + PR to `main`, Python 3.11+
      (stdlib only), runs `python3 tools/ci.py`. No external repo, network, or pip.
- [x] **Local ≡ CI parity.** `tools/ci.py` is the single entry point CI invokes,
      running the full gate: partition → template-in-sync (rebuild + `git diff`
      guard) → Mode-A harness → Mode-B smoke (`create_second_brain.py` + the same diff
      oracle). Passes locally end-to-end; a self-contained git identity lets the
      Mode-B commit run on a bare CI runner.

### MCP coverage (follow-on, surfaced 2026-07-04)
The `outputSchema`/Claude-Desktop regression proved a real gap: CI **byte-diffs**
`mcp_server.py` but never **runs** it (and `mcp` isn't installed), so a syntax error
or a behavior regression ships green. Two layers, only the first in the hermetic gate:
- [x] **Layer 1 — compile every emitted script in `tools/ci.py`** (incl.
      `mcp_server.py`). Done: new gate `3/5 emitted scripts compile` uses builtin
      `compile()` over `template/**/*.py` (post-clean emitted tree) — no import, no
      `.pyc` written, zero new deps, stays stdlib-only. Verified it catches an injected
      `SyntaxError` (exact file+line) and passes on the 15 real scripts. (task #1)
- [x] **Layer 2 — opt-in behavioral MCP test** — DONE: `tools/check_mcp_server.py`
      (modeled on `check_semantic_retrieval.py`). Spawns the emitted stdio server on a
      generated `test`-backend brain via a real MCP client and asserts (1) exactly the
      two tools listed, (2) **no `outputSchema`** on either (locks in the Desktop fix),
      (3) `get_note` refuses a path outside `vault/`, (4) `search_second_brain` returns
      absolute vault paths + `get_note` reads one back. **SKIP + exit 0** when `mcp`
      absent (stays out of the portable gate); needs `mcp`+`sqlite-vec`, **not** Ollama.
      Verified: passes green, and a negative test (reverting `structured_output=False`)
      is caught on both tools. (task #2)
- [x] **Layer 2b — MCP negative / security cases (task #21).** DONE (2026-07-13):
      `check_mcp_server.py` now drives the failure modes as well as the happy path —
      traversal refusals (each asserted to fail *on the vault guard*, not on an
      incidental `FileNotFoundError`), an in-vault `..` still served (proving escape
      detection, not a naive `..` reject), substrate disjointness both ways, and the
      glossary's embedding-free contract. **Every assertion was negative-tested** by
      deliberately breaking the invariant it guards (5 regressions, all caught).
      That pass earned the task's real lesson: the first embedding-free check was
      **vacuous** — it deleted `data/brain.db`, but the server *re-hydrates a missing
      cache on startup*, so a glossary wired straight into the vector store passed
      it clean. The fix is to **poison** the db with garbage bytes (exists, so no
      re-hydrate; corrupt, so any read raises) and to add a **static AST check** that
      the glossary functions never even name `DB_PATH`/`brain.db`/`search_vault` —
      catching the coupling the behavioral test cannot see (`DB_PATH.exists()` gating
      changes behavior without opening the file). Generalizes: *a green test that
      cannot be made to go red is decoration* — and a test whose setup the system
      silently repairs is the sneakiest kind. Also hardened the harness to report a
      broken tool as a legible FAIL rather than a `JSONDecodeError` traceback.
      Original scope, all shipped:
      - **Path traversal on `get_note`.** The guard is resolve-based (`p.resolve()` then
        `vault not in p.parents`), so `..` is collapsed *before* the check — assert that
        explicitly: refuse an absolute path outside the vault (`/etc/passwd`), refuse a
        `..`-escape that leaves the vault (`vault/../<file outside>`, `../../etc/passwd`,
        and a relative hop to a real sibling like `../config/embedder.toml`), **and**
        confirm the block is escape-detection not a naive `..`-string reject — a `..` that
        stays *inside* (`vault/resources/../resources/<note>`) is still **allowed**. (Note
        symlink-escape as a known gap, out of scope unless cheap.)
      **Gated on #20 (needs the glossary tools):**
      - **Search excludes the glossary.** `search_second_brain("ablation")` returns
        **zero** `glossary/` paths — the embedding-exclusion holds end-to-end at the tool,
        not just structurally (regression guard for #20 acceptance #5).
      - **The glossary tool is embedding-free.** `list_glossary_terms` /
        `lookup_glossary_term` never read `data/brain.db` and never return a PARA/vector
        note — assert they still work with the **cache removed** (proving no vector
        dependency) and that their results are drawn only from `glossary/*.md`.
      - **Substrate disjointness.** Glossary tools return only glossary notes; search
        returns only PARA notes — the two retrieval substrates are provably disjoint.
      - **Tool-count update.** #20 makes the existing `tools/list ==
        {search_second_brain, get_note}` assertion grow to the four-tool set — this task
        owns that change so the tier stays green when #20 lands.
      Stays `mcp`-gated (SKIP + exit 0 when `mcp` absent), `test` backend, no Ollama —
      same envelope as Layer 2. The traversal half can land immediately; the glossary half
      lands with #20.

## Milestone G5 — Runtime setup (Ollama + embedder)
Make a generated brain **runnable for real semantic search**, not just structurally
valid. The `test` backend proves plumbing; real relevance needs Ollama +
`nomic-embed-text`. This milestone is the documented + scripted path from a
freshly-generated brain to a working semantic index.
- [x] **Usable out of the box — no env var.** The embedder backend is a per-brain
      config (`config/embedder.toml`), read by `embedder.py` (env override > config
      > `test` fallback). A generated brain ships `backend = "ollama"` (cleaned from
      the golden's `test`), so embed + search both default to Ollama and agree —
      real semantic search works with zero `SECOND_BRAIN_EMBEDDER` fiddling. The
      golden/CI stay `test` (fixtures + self-test pin it explicitly). Verified: a
      fresh brain embeds→hydrates→searches correctly with the env var unset.
- [x] **Auto-hydrate on commit (write→queryable in one step).** BUG: the pre-commit
      hook writes a note's `.embed.json` sidecar but never rebuilds the cache
      (`data/brain.db`), so a committed note is invisible to search until a manual
      `hydrate_cache.py` — the brain isn't useful without it. Fix: a **`post-commit`**
      hook that runs `hydrate_cache.py` (after the commit, so it never blocks/undoes
      it; warns on failure; needs sqlite-vec, not Ollama). Standard flow becomes
      write note → commit → searchable. `create_second_brain.py` must commit the scaffold
      **before** wiring `core.hooksPath` so generation fires neither hook (no
      embedder / no derived `brain.db` in the diffed tree).
- [x] **Incremental cache updates (no teardown → no downtime).** BUG: the only
      cache op was `hydrate_cache.py`, which **deletes and rebuilds** `data/brain.db`
      wholesale — during that window a concurrent query hits a missing/empty DB, and
      it's O(all notes) for a one-note change. Fix: `scripts/update_cache.py` with
      **`--upsert <note>`** (DELETE+INSERT one row from its sidecar) and
      **`--delete <note>`** (drop one row + its orphan sidecar), operating on the
      **existing** table (`CREATE … IF NOT EXISTS`, never torn down). The post-commit
      hook uses `--from-commit HEAD` (upsert added/modified PARA notes, delete
      removed) so the brain stays query-able throughout. `hydrate_cache.py` stays for
      full/bulk rebuilds.
- [x] Document the Ollama runtime in the brain's **first-time setup** (README):
      install Ollama (`brew install ollama` / download), start it (`ollama serve`),
      pull the model (`ollama pull nomic-embed-text`), then verify with `doctor.py`.
      A fresh brain defaults to `backend = "ollama"`, so no env var is needed. Golden
      `c08be09`; Setup gains a "Turn on semantic search (Ollama)" block, the
      self-check pairs `self_test.py` (plumbing) with `doctor.py` (runtime). Emitted
      (README cleaned), CI green.
- [x] Ship `scripts/embed_vault.py` into every brain (bulk-embed) — landed in the
      golden (`135bcfb`) and propagated: `emit-manifest.toml` (verbatim 24→25),
      re-vendored `tests/golden/` (43 files), rebuilt `template/` (29 files), CI
      green (34 emitted). First-run flow: `pip install` → Ollama ready →
      `embed_vault.py` → `hydrate_cache.py` → `search_vault.py`.
- [x] A **`scripts/doctor.py`** preflight: checks Python deps (sqlite-vec/apsw),
      Ollama reachable + model pulled, and full vault↔sidecar↔db consistency
      (missing/orphan sidecar, note-missing-from-cache drift, stale row, wrong-backend
      stamp, wrong dim) with `--repair` — a single "is my brain ready?" command with
      actionable fixes. Golden `c3f15da`, emitted verbatim (`e180069`). **Live-verified
      against a real Ollama server** (`c08be09` session): reachable/model-pulled → ok,
      unreachable + model-missing → actionable FAILs, `--repair` embeds all notes via
      real Ollama and rebuilds the cache to green, and semantic search then ranks the
      expected note #1. All six consistency classes exercised. Documented in the README.
- [x] **Cache concurrency-safety, layer 1 ([OQ-5](open-questions.md#oq-5)).**
      `db.connect()` PRAGMAs: `journal_mode=WAL` + `busy_timeout=5000` (default 0 →
      errors on contention), both `sqlite3`/`apsw`, re-applied per open. A cheap,
      general robustness win shipped now. Golden `0520c0f`; WAL `-wal`/`-shm` already
      covered by the `data/*` gitignore. Verified hydrate→search→doctor green under
      WAL; vendored + template rebuilt, CI green (db.py stays verbatim, never run in
      CI). **Layers 2 + 3 moved to the MCP server ([G6](#milestone-g6--the-ai-interface-reach-the-brain-from-any-project))**
      — they only matter once a long-lived reader exists.
- [x] **Install automation vs guidance — DECIDED: detect + instruct, never
      auto-install.** Consistent with the whole devkit stance (`install_skill.py`
      never mutates config silently; `--apply`-gated). Auto-running `brew install
      ollama` is invasive, platform-specific (brew = macOS only; Linux/Windows
      differ), sometimes needs sudo, and can clash with an existing setup — high
      risk for no gain when `doctor.py` already prints the exact command
      (`ollama pull nomic-embed-text`, "is `ollama serve` running?",
      `pip install -r requirements.txt`). **`doctor.py` already implements this
      policy** — no code needed. An opt-in guided installer stays a possible future
      nicety, not built now. Ollama remains a runtime dependency of a *brain*, never
      of the devkit's CI (which is `test`-only).

## Milestone G6 — The AI interface: reach the brain from any project
**Default usage (decided):** the AI is **not** working inside the brain — it is
building system X in *X's own repo* and must **reach out to the brain as a
preliminary step** to discover existing conventions / decisions / tribal knowledge
before designing. So the capability must be **global** (callable from any working
directory), not scoped to the brain repo. This rules out a brain-local project
skill as the primary mechanism (it only activates when cwd is inside the brain).

Two orthogonal needs: a **global query mechanism** and a **behavioral trigger** so
the consult is reflexive. **Mechanism decided: a user-level skill that shells out
to the brain's Python scripts — NOT MCP.** A skill is far lower standing token cost
(progressive disclosure: only its name+description preload; the body loads on
invoke) and, by shelling out via the already-present **Bash** tool, adds **zero new
tool schema** — whereas an MCP server loads every tool's JSON schema into context
each session. MCP is reserved for the one case a skill can't serve (below).
- [x] **Second-brain skill — PRIMARY mechanism.** Emitted `skill/second-brain/`
      (SKILL.md + query.py) — a **neutral dir, not under `.claude/`**, so it needs
      no `.claude` manifest split (emits as ordinary `verbatim`). `query.py`
      resolves the brain root relative to itself (`parents[2]`), so it works through
      the install symlink with no hardcoded path; it ensures the cache, forwards to
      `search_vault.py`, and prints **absolute** note paths (the agent is in another
      project's cwd). SKILL.md's `description` drives proactive "consult before
      designing" use. No new dependency, no server. Golden `c9b8838`; CI green
      (38 emitted). Verified real Ollama retrieval via `query.py` in the golden.
- [x] **Behavioral trigger — productized.** The skill `description` is sharp
      ("consult before designing / making convention decisions"); the reinforcement
      is now a formal, opt-in feature rather than a manual per-user edit.
      `install_skill.py --nudge` appends a marked, idempotent "consult the
      second-brain before designing" block to each tool's global memory
      (`~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`) — detect+instruct, `--apply`
      required, never silent. README documents it + a hand-install snippet. Golden
      `b73aaca`; emitted (install_skill.py verbatim, README cleaned), CI green.
- [x] **Installer/uninstaller (detect + instruct).** `scripts/install_skill.py`
      **symlinks** the skill into a chosen repo's `.claude/skills/` (`--project`, the
      default per-repo stance) or `~/.claude/skills` + `~/.gemini/skills` (`--global`),
      and (opt-in) installs the `--nudge` reflexive trigger. Dry-run unless `--apply`;
      skips a tool whose config dir is absent (instructs); never mutates global config
      silently. **`--uninstall`** reverses whichever parts you name — removes only this
      brain's symlinks and only the marked nudge block, leaving the rest of your config
      intact (so a user can cleanly drop the brain). Verified full install→idempotent→
      uninstall round-trip against a throwaway HOME (golden `b73aaca`).
- [x] **Gemini parity** — `install_skill.py --global` covers `~/.gemini/skills/`
      (same SKILL.md standard); `GEMINI.md` already symlinks `CLAUDE.md` for memory.
- [x] **MCP server — SECONDARY, Claude Desktop only. BUILT (v1).** For clients that
      **cannot shell out to local Python**. `scripts/mcp_server.py` (FastMCP, stdio)
      exposes read-only `search_second_brain(query, k)` + `get_note(source_file)` over
      the same Ollama+sqlite-vec index, as a thin wrapper over the brain's own
      `embedder`/`db`/`search_vault` — so there is exactly one retrieval impl. Scoped
      in [docs/mcp-server.md](docs/mcp-server.md); target **`stdio` + Claude Desktop**,
      **claude.ai web out of scope** (a browser can't reach a local `stdio` server, a
      remote one would break local-first). Refactored `search_vault.py` to expose a
      reusable `search()` the CLI + server share (no self-shelling); `get_note` is
      path-validated to `vault/`; hydrate-on-start redirects to stderr so stdout stays
      a clean JSON-RPC channel. MCP SDK is an **isolated optional dep**
      (`requirements-mcp.txt`, `mcp>=1.2`) — never in base `requirements.txt`/CI; the
      server is emitted **verbatim** (byte-diffed + forbidden-ref-scanned, never run in
      CI). OQ-5 layer 2 (in-place hydrate) landed first as its prereq. **Live-verified**
      against a real stdio MCP client AND end-to-end in **Claude Desktop** itself
      (2026-07-04): tools appear under Customize → Connectors and answer a real chat
      query. Golden `4867eec`; CI green (45 emitted). [OQ-6](open-questions.md#oq-6)
      settled. **Deferred to a follow-up:** auto-inserting the Claude Desktop config
      stanza (v1 is print-and-instruct in the README).
  - [x] **Claude Desktop compatibility — disable `outputSchema` (found live 2026-07-04).**
        FastMCP auto-advertises an `outputSchema` for typed-return tools (structured
        output, protocol `2025-11-25`); Claude Desktop's older MCP client silently
        **dropped** both tools → "no tools available." Fix: `@mcp.tool(structured_output=False)`
        on each tool (classic text-output; return still reaches the model as JSON text).
        Verified in Desktop after restart. Full write-up in
        [docs/mcp-server.md §11](docs/mcp-server.md); lesson also saved to `~/notes`.
  - [ ] **Write path for the glossary — `add_glossary_term` MCP tool (task #25).** The glossary is
        readable from Claude Desktop (`list_glossary_terms` / `lookup_glossary_term`, #20) but not
        **writable**: `add_note` is PARA-only by allowlist, and `glossary_new.py` is CLI-only. So an
        assistant can *use* the controlled vocabulary but never *extend* it — the same asymmetry
        #5 just closed for notes. Naming: **`add_glossary_term`**, not `insert_`, to match
        `add_note` (one verb for one concept).
        **The sweep — DECIDED 2026-07-14 (user): run it. Option (b).** `glossary_new.py` scaffolds
        the term note **and** sweeps the whole vault linking the term's first occurrence in every
        PARA note; the tool does both and commits everything it touched. The cascade **is the
        feature** — "the system does the work for me" — not a blast radius to be minimized. This
        deliberately relaxes `add_note`'s one-file-per-commit rule, and the relaxation is
        principled: `add_note` stages one file because it must never sweep up work the *user* was
        doing; the glossary sweep's multi-file edit is **its own intended output**, not somebody
        else's changes swept in by accident. Still required: only ever stage the files the sweep
        *itself* linked (never `git add -A`), so a user's unrelated in-progress edits still cannot
        ride along in an agent-authored commit. **#26 makes this cheap** — with a
        wikilink-invariant canonical view, a link-only edit does not re-embed at all.
        Also needed: an `aliases` param (lookup depends on frontmatter `aliases:`); refusal on a
        key **or alias** collision with an existing term (today it is first-writer-wins with a
        stderr warning — invisible over MCP); reuse `glossary_new.scaffold()` rather than
        duplicating the term shape (single source, per the 2026-07-12 decision); and a **"what
        earns a term"** bar in the tool description — a *controlled* vocabulary that an LLM can mint
        into freely stops being controlled, the same failure `get_note_template`'s gate prevents for
        notes. Cost to weigh: an **8th** tool schema, loaded into every Desktop session whether used
        or not. Tests extend the #5 write suite (create → commit → push → listable/lookup-able
        without restart; collision refusal; still **never embedded** — the glossary must stay out of
        the vector index, which is the whole reason it exists).
  - [x] **Wikilink-invariant canonical view — a link insertion must not re-embed (task #26).**
        DONE 2026-07-14 (golden `bb525e4`). `note_view.canonical_body` now strips wikilink markup
        (`[[term]]` → `term`, `[[slug|surface]]` → `surface`, `![[embed]]` too) before the body is
        hashed and embedded — so a **link-only edit is byte-identical in the canonical view**, the
        existing `content_hash` no-op gate fires, and the note is **not re-embedded at all**, while a
        genuine prose edit still changes the hash and still re-embeds. Verified end-to-end through
        the real commit hook: inserting a link prints `skip (substance unchanged)` and leaves the
        vector sidecar **byte-identical**; editing the prose re-embeds. The emitted `self_test.py`
        now asserts the invariant in **every brain** (and it is negative-tested — removing the strip
        turns CI red). **Migration was far cheaper than feared:** the committed `test` fixtures carry
        no wikilinks, so they reproduce byte-for-byte and needed **no** regeneration; only live
        vaults re-embed once (the real brain: 12 notes, done, doctor green).
        Enables #25's cascade, and closes a feedback loop the design already declared closed.
        **The mechanism, and why it is the right shape:** the embed input is a note's *canonical
        substance view* (`note_view.canonical_body` — body only, frontmatter stripped, whitespace
        pinned) and `embed_staged` **already** gates on its `content_hash`: an unchanged note does
        not re-embed. The gate works; the **view is too literal**. `canonical_body` does not strip
        wikilink markup, so `An ablation shows…` and `An [[ablation]] shows…` hash differently
        (verified: `b0e29cda3` vs `2ef73b957`) and the note re-embeds for a change that carries
        **no meaning**. Fix: normalize `[[slug|surface]]` → `surface` and `[[term]]` → `term`
        *before* hashing/embedding. Then a link-only edit leaves the embed input **byte-identical**,
        the existing hash gate fires, and the glossary cascade costs **zero** re-embeddings — while
        a genuine edit to the prose still changes the hash and still re-embeds. **The hash
        comparison over the markup-stripped view is precisely what distinguishes "the content
        changed" from "a link was inserted", which is the distinction the whole design needs.**
        **This is a correctness fix, not just an optimization.** `note_view.py`'s own stated
        invariant is that the embedding is computed over substance, *never* over metadata, so that
        **the system's own output cannot feed back into the vector**. A wikilink written by
        `glossary_scan` is exactly the system's own output — the loop was closed for frontmatter
        and left open through the body. And `[[ablation]]` vs `ablation` is pure markup noise
        perturbing a vector for no semantic reason.
        **Cost, honestly:** changing the view changes **every** note's `content_hash` → a one-time
        full re-embed of every vault, and the committed `test`-backend fixtures that `self_test.py`
        byte-diffs must be regenerated. A real migration, but a one-off. Tests: a link-only edit
        produces an identical hash and **skips** the embed; a prose edit still re-embeds; a piped
        `[[slug|surface]]` normalizes to its surface text; fixtures regenerate byte-stably.
        **The generalised lesson is written up in the real brain** (a project-independent note, this
        repo is only its evidence): *"Embed the substance, not the file"* —
        `vault/resources/embed-the-substance-not-the-file.md`.
  - [x] **BUG — `add_note` leaves a poisoned index when a hook edits the note (task #28).** FIXED
        2026-07-14 (golden `9a36850`); **full write-up → [docs/partial-commit-index-poisoning.md]
        (docs/partial-commit-index-poisoning.md)**. Found in the wild in the user's real brain:
        a commit adding a *new* note silently **reverted a `[[wikilink]]` in a different note it
        never touched**. Fix: re-sync the real index for the path immediately after the pathspec
        commit (`git add -- <rel>`); the pathspec stays — it is doing its job. Regression test runs
        the write suite with **`glossary_autolink = true`** (non-default), asserts `git diff
        --cached` is empty after the call, and carries an anti-vacuity check that the hook really
        did edit the note; negative-tested (removing the fix turns the tier red).
        - [ ] **@david — REVIEW this failure mode + the fix** (§6 of the doc). Four load-bearing
              judgements to confirm, not code: that the pathspec commit **stays** (the alternative —
              committing the whole index — has no such bug, but lets an agent's commit contain your
              unrelated staged work; the bug was worth having); that the fix is a post-commit index
              refresh; that the blast radius is bounded to file-modifying hooks under a non-default
              toggle; and whether to skim `git log -p vault/` for other reverted links (signature:
              a commit that removes `[[…]]` from a note it otherwise does not touch).
        **The original report, kept for the mechanism:**
        **Mechanism.** `add_note` commits with a **pathspec** (`git commit -- <file>`) so it can
        never sweep up the user's staged work — the safety property #5 was built around. But a
        pathspec commit is a **partial commit**: git builds a **temporary index** and hands *that*
        to the hooks. With `glossary_autolink = true`, the pre-commit hook edits the note (links a
        glossary term) and re-stages it — **into the temp index**. So `add_note`'s own commit is
        correct. But the **real index is never updated**: it keeps the pre-hook blob. That leaves a
        phantom staged change — a staged *revert* of the hook's edit — lying in wait. The next
        commit by anyone (a human, or Claude Code) silently includes it and **un-links the term**.
        Observed exactly this: an unrelated commit reverted `[[ablation]]` → `ablation` in a note it
        never touched.
        **Fix.** After the pathspec commit, re-sync the real index for that path (`git add -- <rel>`)
        so it matches the committed tree. Keep the pathspec — it is doing its job; the missing step
        is the index refresh. Any tool doing a partial commit alongside file-modifying hooks needs
        this.
        **Why CI missed it, which is the lesson.** `glossary_autolink` defaults to **false**, so the
        golden and the whole harness run with the hook that triggers it **switched off**. The write
        suite passed because it never exercised the configuration the user actually runs. *A test
        matrix that only covers the default config does not cover the product.* Test: run the
        `add_note` suite with `glossary_autolink = true` and assert **the index is clean after the
        call** (`git diff --cached` empty) — and negative-test it, since without the fix it must go
        red.
  - [x] **CI must exercise NON-DEFAULT config, not just the defaults (task #29).** DONE 2026-07-14 —
        **CI gate 10** (`tools/check_config_matrix.py`; CI is now **10** gates). Generalised straight
        from **#28**, which shipped, passed every gate, and then corrupted note content in a real
        brain — because the toggle that triggers it (`glossary_autolink`) **defaults to `false`**, so
        the golden, the template and every harness run executed with the only file-modifying hook
        **switched off**. The write suite that explicitly asserts "never touch the user's staged
        work" passed precisely because the triggering condition never occurred. *A test matrix that
        only exercises defaults does not test the product.*
        **Built:** every `features.toml` toggle is flipped **off its default** at least once —
        `hybrid_search` false (the vector-only baseline), `rrf_k` 10, `glossary_autolink` true (a
        pre-commit hook that *rewrites the file being committed*: it must link the term, embed the
        linked note, and leave a **clean index** — the #28 signature, now asserted in the plain-git
        flow too, not just over MCP). **n+1 runs, not 2^n** — deliberately.
        **The anti-recurrence mechanism is the real deliverable:** the gate **derives the toggle
        space from `config/features.toml` itself**, so shipping a new toggle without coverage — or
        letting a default drift out of step with the matrix — **fails the build**. Forgetting is now
        a build error, not a bug found in production. Negative-tested four ways: a new uncovered
        toggle, a drifted default, a broken hook path, and (the subtle one) **a toggle that is
        silently ignored**.
        **Names its gaps instead of implying coverage:** toggle *interactions* are untested (one
        flip at a time) and the `ollama` backend is not exercised (all gates run `test`; Ollama is
        opt-in via `check_semantic_retrieval.py`). Printed on every run — a silent gap reads as
        coverage.
  - [x] **Bounded, filterable list tools — and the missing tag vocabulary (task #27).** DONE
        2026-07-15 (golden `2646676`). `list_vault`/`list_glossary_terms` gained a `match` filter and
        a shared **honest cap** (`SECOND_BRAIN_LIST_CAP`, default 50) whose overflow appends a
        `{_truncated}` marker saying how many were omitted and how to narrow — a **silent cap fails
        the mcp tier** (negative-tested). New **`list_tags`** returns the frontmatter tag vocabulary
        as `{tag,count}` sorted by count (the only tool that exposes it, so a Desktop assistant stops
        inventing near-miss tags). Nine-tool surface. **Filter/rank, not pagination** — the model
        primitive. → [mcp-server.md §3.4](docs/mcp-server.md). ORIGINAL: The listing
        tools (`list_vault`, `list_glossary_terms`, and the `list_tags` this task adds) return
        *everything*. At a few hundred notes that is a wall of context; at a few thousand it is
        unusable. **Pagination is the wrong fix** — cursors/offsets are for a human scrolling a UI;
        an agent handed "page 1 of 12" either treats it as the whole truth or burns twelve
        round-trips. For a model-facing tool the primitives are **filter** and **rank**, not
        **page**.
        **The real hazard is silent truncation.** A capped list that doesn't say it was capped reads
        to the model as *"this is everything"* — it fails to find `ml`, invents `machine-learning`,
        and the vocabulary quietly forks. **Every bounded response must state what it omitted and
        how to narrow** ("showing 30 of 214; pass `match=`"). Same disease as a green test that
        can't go red: a silent cap reads as complete coverage.
        Per tool, because the purpose differs:
        - **`list_vault`** — keep it *structural* (counts per root; notes for one root, `match`
          filter, capped + self-describing). The reason a model calls it before writing is *"does
          something like this already exist?"* — that is a **semantic** question `search_second_brain`
          already answers better. Point the tool description at search; don't rebuild retrieval
          inside a lister.
        - **`list_glossary_terms`** — bounded *by design*: a **controlled** vocabulary that grows big
          enough to need paging is a **smell, not a requirement** (it means terms are being minted
          that shouldn't be — see #25). Return it whole, add a `prefix`/`match` filter, cap honestly.
          "Nearest similar" already exists on the lookup side (difflib near-miss).
        - **`list_tags` (NEW — a real gap).** The vault has an evolved tag vocabulary
          (`second-brain` ×9, `retrieval` ×9, `ml` ×7 …) and **no tool exposes it**: `list_vault`
          returns only title/path, `add_note` takes freeform `tags`. So an assistant in Claude
          Desktop is **blind to the vocabulary and invents near-misses** — every Desktop-written
          note is a coin-flip on tag drift. Return tags **sorted by count** with the total (frequency
          ordering is what makes truncation meaningful — the ones worth reusing are the common ones)
          plus a `match` filter. `note_view.frontmatter_tags` already exists to read them.
  - [x] **Stale vectors after an embed-view change — detect it, don't rely on memory (task #30).**
        DONE 2026-07-15 (golden `1a10689`). Both halves built: `doctor.py` recomputes each note's
        `content_hash`, compares it to the sidecar's stored hash, reports a mismatch as a **stale
        embedding**, and `--repair` re-embeds it (catches a prose edit not re-embedded AND the #26
        view-change case; a missing stored hash counts as stale so an old brain re-embeds).
        `update_brain.py` prints a **migration notice** when it changes a view-defining file
        (`note_view.py`/`embedder.py`) — "your vectors are now stale, run doctor --repair". New CI
        **gate 11** (`check_doctor_stale.py`, negative-tested — a neutered check goes red) proves a
        clean brain reports none, an edited-but-unembedded note is flagged + exits non-zero, repair
        clears it, and a stored-hash mismatch is caught. → [source-map](docs/source-map.md).
        ORIGINAL:
        The honest completion of **#26**. Changing `note_view.canonical_body` changes what every
        note *would* embed to — but `update_brain.py` ships the new code and **never re-embeds**
        (it deliberately never touches `vault/` or `data/`). So any brain upgraded to a version with
        a new canonical view is left holding vectors computed under the **old** view: not broken —
        search still works — but **silently stale**, and they thaw one note at a time, whenever each
        note happens to be committed next. The user's own brain is correct only because the
        migration was run **by hand**. *A migration that depends on someone remembering is not a
        migration.*
        **Build (either, or both):**
        - **`doctor.py` detects it.** It already walks vault ↔ sidecar ↔ cache for consistency; add
          the one check it is missing — recompute `content_hash(note)` and compare it to the hash
          **stored in the sidecar**. A mismatch means the sidecar's vector was produced by a
          *different view of the same unchanged text* — i.e. the embed input definition moved under
          it. Report it as stale-and-repairable, and let `--repair` run the `embed_vault` +
          `hydrate_cache` pass. This is the natural home: `doctor` is already the "is my brain
          ready?" preflight.
        - **`update_brain.py` warns.** When an upgrade rewrites a file that defines the embed input
          (`note_view.py`, `embedder.py`), print a **migration notice** — "your vectors were built
          with the previous view; run `embed_vault.py && hydrate_cache.py` once" — rather than
          leaving the brain quietly stale.
        **Test:** build a brain, embed, mutate the canonical view, and assert `doctor` reports stale
        (and `--repair` fixes it). Negative-test it — without the check, `doctor` must currently say
        *"healthy & consistent"* while holding vectors from a view that no longer exists, which is
        exactly the false-green this task exists to kill.
  - [x] **The search score is not a distance — label it (task #31).** DONE 2026-07-14 (golden
        `9f42626`); write-up → [docs/search-score-labeling.md](docs/search-score-labeling.md).
        **Surfaced by a false alarm it caused:** a reviewer read the brain's search output, saw every
        score at ~0.03, concluded it was running a **stub embedder**, and told the user their config
        was broken. It wasn't — the brain is on Ollama, 768-dim. The 0.03 is **RRF**: scores are
        computed from **ranks**, so a hit ranked #1 in both lists scores exactly `2/(60+1)` =
        **0.0328** and every score lands near `1/k` **by construction**. Clustered small scores are
        the algorithm working. **But the brain had told them to read it that way** — when #3 shipped
        hybrid search, the MCP tool's description was updated ("hybrid relevance `score`, larger =
        more relevant") and **the skill's was not**: it still said *"distance … lower = closer"*,
        false in both halves, on the interface every CLI agent actually uses. Fixed: the skill calls
        it a **score**, says **higher = better**, and explains that RRF scores are rank-derived and
        carry **no similarity magnitude** — so a small clustered score says nothing about embedding
        quality or which backend is live. `query.py` prints a legend instead of a bare number.
        `autolink.py` deliberately untouched (it reports *genuine* cosine distances).
        **The lesson:** *when a quantity's meaning changes, its label is part of the change.* #3
        reversed the polarity (lower-is-better → higher-is-better) and changed the units, and shipped
        the number under the old name. Nothing broke — which is why it survived. **A mislabelled
        value fails silently, and it fails in the *reader*, not the code**: it cost a competent
        reviewer a confident, wrong diagnosis. When changing a metric, grep for every place its
        *name or interpretation* is written down, not just every place it is computed.
  - [x] **MCP hardening — nothing may hang the server (task #24).** DONE 2026-07-15 (golden
        `e4cc545`; CI **gate 12** `check_hang_safety.py`, negative-tested). All four vectors closed:
        the embedder's `urlopen` is now timeout-bounded (a wedged Ollama raises a clear error
        instead of hanging — tested behaviorally against a local black-hole socket); `_git` spawns
        with `stdin=DEVNULL` (the stdio JSON-RPC channel is no longer reachable by a child), an ssh
        `BatchMode=yes` command (ssh can't prompt), the git prompt off, and a caught `TimeoutExpired`
        (a timeout is a clean failed-op, not a traceback). The gate bounds its own wait so it can't
        hang CI. → [docs/mcp-hardening.md](docs/mcp-hardening.md). ORIGINAL REPORT: surfaced 2026-07-14 from a
        Desktop bug report of `add_note` hanging (4-min timeout) on a `para_root` with a path
        separator. **The reported bug was not in the server, and needs no server change.**
        **Root cause: an unanswered tool-approval dialog in Claude Desktop — the server was never
        asked.** `add_note` is the only *write* tool; Desktop gates dispatch on approval, approval
        is sticky per tool, and nobody clicked the dialog, so the call was never dispatched. Desktop
        then told the model *"the local MCP server may be unresponsive, crashed, or not running"* —
        false in every clause (it was idle, healthy, and never asked), and that message is what sent
        an hour of debugging into the wrong subsystem. *Two lessons, both cheap:* (1) **a hang at
        the client is not evidence of a hang at the server** — `~/Library/Logs/Claude/mcp.log` pairs
        every request with its response and timing, so read it *first*; it exonerated the server in
        one look. (2) **That log does NOT record the tool name or params** — so two calls seen at
        04:01 were *assumed* to be `add_note` from their response shape alone, and weren't, which
        manufactured a phantom "the client auto-retried" clue. **Three parties in this investigation
        each asserted a mechanism from a symptom without checking the premise under it.** Before
        reasoning *from* a fact, ask whether it was recorded or merely inferred.
        **Scope of #24 is now exactly the four hang vectors the investigation surfaced** — none
        caused the symptom; each is a genuine way the server could hang or corrupt itself:
        - [ ] **`embedder.py` `urlopen()` has no timeout** → a stalled Ollama (typically a **cold
              model load**) blocks **forever**. Exposed: `search_second_brain` *and* `git commit`
              (the pre-commit hook embeds). The one genuinely unbounded hang in the system.
        - [ ] **`_git` inherits stdin — which IS the JSON-RPC channel.** `capture_output=True`
              redirects stdout/stderr but not stdin, so a git/ssh child could read Desktop's
              protocol bytes and corrupt the session. Needs `stdin=DEVNULL` everywhere.
        - [ ] **`GIT_TERMINAL_PROMPT=0` doesn't cover ssh** (passphrase/host-key) — and this
              brain's remote is SSH. Needs `GIT_SSH_COMMAND="ssh -o BatchMode=yes"`.
        - [ ] **`TimeoutExpired` uncaught** → traceback instead of a clean failed-push report.
        Tests: reject every non-PARA `para_root` (`resources/test`, `resources/`, `../escape`,
        absolute) **immediately and side-effect-free**; git steps non-interactive + timeout-bounded;
        a stalled embed errors rather than hangs. **Does not touch the indexer's walk** —
        exclusion-by-placement (glossary/templates are excluded purely by not being PARA roots)
        must hold. → [docs/mcp-hardening.md](docs/mcp-hardening.md)
  - [ ] **INVESTIGATE — ship the brain as a Claude Code *plugin* (task #23).** Today a brain's
        AI surface is installed by hand in two unrelated ways: `install_skill.py` copies the
        `second-brain` skill into `~/.claude/skills/`, and the MCP server is **print-and-instruct**
        (we print a config stanza and ask the user to paste it into Claude Desktop — the deferred
        auto-insert above). Claude Code's plugin system looks like the packaging format that
        collapses both into one installable unit, so this is worth a real look before we build more
        install plumbing (and before #5 `add_note` adds another thing to register).
        **What we believe (unverified — web research 2026-07-13, via a subagent, not run locally):**
        an official Anthropic plugin marketplace is registered automatically, plus a community one;
        users browse/install via the `/plugin` command (Discover tab) and add marketplaces with
        `/plugin marketplace add`; a plugin can bundle **skills/slash commands, subagents, hooks,
        MCP servers, LSP servers, `bin/` executables on PATH, and default settings**. If that holds,
        one plugin could carry the skill *and* the MCP server *and* the pre/post-commit hooks.
        **Investigate, in this order — each answer gates the next:**
        - [ ] **Verify the mechanics first-hand.** Read the current plugin docs and actually install
              a plugin; confirm the bundle list above (especially: can a plugin ship an MCP server
              that Claude *Desktop* picks up, or only Claude Code? Desktop is the whole reason the
              MCP server exists — if plugins are Code-only, this replaces the *skill* install, not
              the Desktop registration, which is a much smaller win).
        - [ ] **Settle the impedance mismatch.** A plugin is a *shared, static* artifact; a brain is
              *per-user data at an arbitrary path*. The skill/server must be pointed at **this
              user's brain** (`install_skill.py` bakes the path in today). Can a plugin be
              parameterized per-user, or would we ship a plugin that reads a config/env var naming
              the brain root? This is the crux — if it can't find the brain, it can't work.
        - [ ] **Decide distribution.** Publish to a marketplace (a *generator* shipping one plugin
              that works against any generated brain) vs. have `create_second_brain.py` emit a
              **local** plugin directory the user installs from disk. The generator stance so far is
              detect-and-instruct, never silent auto-install — a marketplace listing is a bigger
              commitment (public artifact, versioning, support) and should not be assumed.
        - [ ] **Then decide whether to build it at all.** Acceptable outcome: *"not worth it, the
              two-step install is fine"* — write that down with the reason. This task is an
              investigation, not a commitment to ship a plugin.
        Constraint that does not bend: whatever we emit stays **local-first** and must not smuggle a
        devkit-internal dependency into a brain (the forbidden-refs invariant).
  - [x] **Write path — add a note to the brain from Claude Desktop (`add_note`).** DONE
        (2026-07-13, task #5). The design tension dissolved once it was stated properly: the
        alternative to committing was *writing the file and embedding it inline*, and **that**
        would have been the real bypass — a second ingestion path forked from the hooks, to be
        kept in step with them forever. `add_note` instead **commits**, because in this brain the
        commit *is* the embed (pre-commit embeds, post-commit hydrates), so the note is searchable
        at once through the one path that already exists. It also **pushes**: a note that lives
        only on the laptop that wrote it is invisible to every other client of the brain, so
        "searchable" would be a lie everywhere else — decisive once the brain is shared or served
        ([big-brain.md](docs/big-brain.md)). Everything hard about it came from writing to a repo
        a **human also uses**: it stages only its own file and commits by pathspec (an agent must
        never author a commit containing the user's in-progress work); on a non-fast-forward
        rejection — *expected* in the multi-client story — it rebases and retries, refuses to
        rebase over a dirty tree, and on any push failure reports honestly rather than rolling
        back (**the note is committed and searchable locally regardless — a failed push is not a
        lost note**); it pushes non-interactively (`GIT_TERMINAL_PROMPT=0`, or a credential prompt
        would hang a headless server forever instead of failing); the filename comes from a strict
        allow-list slug so a traversal payload in the title cannot escape, backed by a
        resolve-guard. **Create-only** — editing/deleting a note stays a human job. Shipped with
        two supporting read tools: `list_vault(para_root)` (browse the PARA structure, so the
        model files a note where it belongs instead of guessing) and `get_note_template()` (the
        vault's live template, so notes follow the house style the *user* set). Seven-tool surface;
        `check_mcp_server.py` grew a write suite (commit + push to a bare remote, searchable at
        once, duplicate/non-PARA refusal, title-traversal, dirty-tree non-interference, and the
        multi-client rebase via a peer clone), each assertion negative-tested. Prototype-first in
        the golden → vendored → template; CI 8/8 + MCP tier green.
        [docs/mcp-server.md §3.1](docs/mcp-server.md).
  - [x] **Concurrency layer 2 — in-place hydrate ([OQ-5](open-questions.md#oq-5)).**
        The MCP server is a **long-lived reader** holding a connection open while
        post-commit rebuilds fire — this is what made `hydrate`'s `unlink()`+rebuild
        a real hazard. Fixed: `hydrate_cache.py` keeps the existing table and rebuilds
        inside one explicit `BEGIN`/`DELETE FROM notes`/re-INSERT/`COMMIT` transaction
        (explicit BEGIN/COMMIT because `apsw` autocommits per-statement otherwise), so
        a WAL reader sees the old rows until commit, then the new set atomically — no
        teardown window. On any error it `ROLLBACK`s, so the previous good rows survive
        (the old `unlink()` destroyed the DB *before* validating dims). `doctor --repair`
        inherits it (same rebuild path). Golden `5604fb4`; verbatim → propagated, CI
        green (inode unchanged across runs; search+doctor green; bad-dim sidecar rolls
        back leaving all rows).
  - [ ] **Concurrency layer 3 — `flock` writer lock ([OQ-5](open-questions.md#oq-5)).**
        Serialize the *writers* (repair/hydrate/update_cache) against each other for
        the multi-statement critical sections SQLite transactions can't span, while
        WAL handles reader-vs-writer. Only if overlapping writes prove real once the
        server lands.
  - [x] **Expose the glossary via dedicated MCP tools — exact-match, no embeddings (task #20). BUILT 2026-07-12.**
        `list_glossary_terms` + `lookup_glossary_term` added to the emitted `mcp_server.py` (both
        `structured_output=False`): a mtime-cached `glossary/*.md` index (normalized slug + frontmatter
        `aliases:`), lookup returns the whole note with a lead-in-strip miss-fallback + `difflib`
        near-miss; no embedding, never touches `data/brain.db`. `check_mcp_server.py` extended to the
        four-tool surface + all six acceptance checks (list/exact/alias/normalized/near-miss/
        search-excludes-glossary/hot-add); MCP tier green, CI 8/8. Negative/security depth (embedding-free
        without `brain.db`, substrate disjointness) is #21.
        The vault's `glossary/` (a non-PARA sibling; [docs/glossary.md](docs/glossary.md)) holds
        short definitions of terms that recur across the whole vault. They are **deliberately kept
        out of semantic search**: a definition sits adjacent to *every* note that mentions the term,
        so its vector becomes a **hub** — it out-ranks the notes that actually reason about the topic
        (retrieval pollution) and bridges unrelated clusters in the mutual-kNN graph (graph
        pollution; see [glossary §3](docs/glossary.md), `resources/mutual-knn.md`,
        [embedding-separation](docs/embedding-separation.md)) — for ~zero payoff, because **semantic
        search is for when you can't name the thing and glossary lookup is the opposite** (the key is
        known — a dictionary op, not nearest-neighbour). Today a glossary note is reachable only via
        `get_note` with a full absolute path — i.e. undiscoverable. Add **two read-only tools** to
        the emitted `mcp_server.py`, beside `search_second_brain`/`get_note`:
        - **`list_glossary_terms()`** — every defined term name **+ declared aliases**, no
          definitions; cheap. **Load-bearing, not a nicety:** an exact-match tool is useless if the
          caller must guess the key — without a listing an assistant blind-guesses a filename, misses,
          and wrongly concludes the term is undefined. Description: call it **first** whenever unsure
          a term exists or of its exact name.
        - **`lookup_glossary_term(term)`** — exact match on the term's slug **and** its frontmatter
          `aliases:`, then return the **whole** (short) note — no snippeting. **Normalize before
          matching**: lowercase, strip punctuation (so `what is ablation?` works), collapse
          spaces/underscores → hyphens (`Ablation Study` ≡ `ablation_study`). **Aliases live in
          frontmatter** (`aliases: [ablation study, ablations]`), *not* code stemming — explicit
          beats clever. **On a miss, return near-miss suggestions** (prefix/substring hits first, then
          `difflib` fuzzy), never a bare not-found — forgives typos without making the match itself
          fuzzy. Description: **explicit lookup intent only** (`what is X` / `define X` / `what does X
          mean`); must **not** be called to add background colour to a conceptual question — point
          those at `search_second_brain`.
        - **Both descriptions** must state the glossary is *intentionally absent from
          `search_second_brain`* and reachable only via these tools. **This is where hub-prevention
          actually happens:** moving the notes out of vector space is undone if a model looks up every
          concept it meets, so the scope guard lives in the tool text.
        **Index:** scan `glossary/*.md` at call time, cache keyed on the directory `mtime` (a new
        term appears without a server restart); a few dozen tiny files — don't over-engineer.
        Canonical key = normalized filename stem; display name = the `# ` H1 (fallback: stem). Alias
        collisions: first-writer-wins, but surface them (a real collision is a vault bug worth
        knowing). **Verified (this task's verify-first, 2026-07-11):** the indexer is **already
        PARA-scoped on both write paths** — `embed_vault.py` (bulk) and the pre-commit
        `embed_staged.py` share `PARA_ROOTS = (projects, areas, resources, archive)` (the hook gates
        `parts[1] in PARA_ROOTS`), so `glossary/` is **not embedded** and the separation is structural
        — **no exclusion step needed**. The server object is `mcp = FastMCP("second-brain")`; both new
        tools register `@mcp.tool(structured_output=False)` (the same Claude-Desktop `outputSchema`
        fix the existing two carry — [mcp-server.md §11](docs/mcp-server.md)). **Non-goals:** no
        embedding / vector / BM25 of glossary notes; no change to `search_second_brain` or the
        sqlite-vec index; no snippeting (verbatim). **Acceptance:** (1) `list_glossary_terms()`
        includes `ablation`; (2) `lookup_glossary_term("ablation")` returns `glossary/ablation.md`;
        (3) `"Ablation Study?"` resolves (normalize + alias) to the same note; (4) `"ablasion"`
        returns a near-miss suggestion, not a bare fail; (5) `search_second_brain("ablation")` still
        returns **no** glossary notes; (6) a newly-added `glossary/*.md` is listable without a
        restart. **Emitted** into every brain (touches `mcp_server.py` → golden/template/manifest;
        behavioral coverage extends `check_mcp_server.py`, `mcp`-gated). **Depends on #19** emitting
        the `vault/glossary/` namespace; build defensively (missing/empty glossary → empty list /
        near-miss). A **G6 MCP** read-tool sibling of the deferred #5 write path. **Its
        negative/security coverage — search-excludes-glossary, glossary-tool-is-embedding-free,
        substrate disjointness, and the four-tool `tools/list` update — lands in task #21** (MCP
        coverage, Layer 2b).
- **Usage note:** the brain's value as a conventions oracle grows as it is
  populated with decision/convention notes — today it holds only the 4 system seed
  notes.

## Retrieval quality (backlog, surfaced 2026-07-04)
Dense-only search has a lexical blind spot — real at **scale** and for **exact-match**
queries (error codes, identifiers, API/function names, config keys, rare acronyms),
not at today's 5-note corpus. **Trigger to build: real recall failures observed on a
populated brain**, not a single example. (The prompting example that raised this —
"magic number" — was a **false alarm**: the actual brain ranks `magic-number.md` #1 at
0.26; Claude Desktop's "not in top 5" analysis was hallucinated. Verify claims against
`search_vault.py` before acting.)
- [x] **Hybrid lexical + vector search (SQLite FTS5) — task #3. COMPLETE — increments 1, 2, 3 (2026-07-11/12).**
      A `notes_fts` **FTS5** virtual table now lives beside the vec0 `notes` table in the *same*
      `data/brain.db` (built-in to SQLite, no new dep, no separate index file), hydrated by the
      **same** flow — `hydrate_cache.py` rebuilds both in its one atomic transaction; the
      incremental `update_cache.py --upsert/--delete` maintains both; FTS text (body + folded
      `tags:`) is read from the vault note at hydrate/upsert time via `note_view.canonical_body` +
      the new `note_view.frontmatter_tags` (**sidecar schema unchanged** — it stays a pure
      derived-embedding artifact). `search_vault.search()` fuses the vector KNN and the BM25
      (`ORDER BY rank`) leg with **Reciprocal Rank Fusion** (`K_RRF=60`) and returns
      `(source_file, score)` (higher = better) — so the CLI, the skill (`query.py`, print-shape
      preserved), and the MCP server (`score` key) all get hybrid for free. The FTS query is
      sanitized (tokenize → quote → OR-join) and the lexical leg degrades gracefully to
      vector-only on a stale/absent `notes_fts`. **Verified** in the golden (real Ollama: paraphrase
      + exact-token both rank #1; incremental upsert/delete; graceful fallback); CI 8/8; opt-in
      semantic tier 5/5 (rank-based, incl. an exact-token case) + MCP tier green.
      **INCREMENT 2 BUILT 2026-07-12** — the deferred **#12 Half-B config surface**, now justified by
      a genuinely *situational* query-time toggle. New `config/features.toml` (`hybrid_search = true`,
      `rrf_k = 60`) read by new `scripts/features.py` with `embedder.py`'s precedence — env
      (`SECOND_BRAIN_HYBRID_SEARCH=1|0`, `SECOND_BRAIN_RRF_K=<int>`) > config > default, so a
      pre-config brain still searches (hybrid on, K=60). `search_vault.search()` now runs the vector
      leg always and adds the lexical leg only when `hybrid_search()` (vector-only still flows through
      RRF → same order, comparable score); `K_RRF` module constant removed in favour of `rrf_k()`.
      `doctor.py` surfaces the active mode + K. Emitted **verbatim** (default is identical for golden
      and brain — unlike `embedder.toml`) → manifest/vendor/template/CI. **Verified** live on real
      Ollama: default hybrid ranks `sqlite-vec.md` #1, `SECOND_BRAIN_HYBRID_SEARCH=0` reproduces the
      pre-hybrid blind spot (buries it at #2), `rrf_k` reshapes scores; features precedence unit-checked;
      CI 8/8, semantic tier 5/5, MCP tier green.
      **INCREMENT 3 BUILT 2026-07-12 — the payoff, and a situational finding.** `tools/ablation.py`
      §4 reproduces the shipped `search_vault.search()` path (vector leg + BM25 lexical leg over an
      in-memory `notes_fts` — same body+tags the brain indexes, reusing `_fts_match_query` — RRF-fused
      K=60, pool=20) and measures `hybrid_search` on/off on both corpora. **IT (hardened, adjacent):**
      hybrid lifts every metric — recall@1 0.675→0.725, recall@5 0.975→**1.0**, MRR/nDCG +0.04.
      **bench (far-apart):** hybrid slightly *hurts* (recall@1 0.90→0.83) — dense already wins, the
      lexical leg adds cross-domain noise. So hybrid is genuinely **situational** (net win for an
      IT-heavy brain, a drag on cleanly-separable domains) — the textbook justification for the #12
      Half-B **toggle** (default on) over hardcoding. Sanity: §4 vector-only reproduces §1/§2/§3's
      nomic baseline exactly. Recorded in [benchmark-corpus §6d](docs/benchmark-corpus.md) +
      quality-features §4/§5. Devkit-side only (ablation.py not emitted), Ollama-gated, out of the
      hermetic gate; CI 8/8 green, nothing emitted. Fold-`tags` done; **no** manual
      `keywords:` section (declined — real authoring cost, marginal gain). Highest-ROI lever for
      exact-token IT queries — see [docs/retrieval-quality.md §2](docs/retrieval-quality.md).
- [x] **Use nomic task prefixes — PREREQUISITE for #8, DONE 2026-07-08.** Threaded a
      `task` arg through `embed(text, task="document"|"query")`, mapped to
      `search_document:`/`search_query:` **only in the Ollama backend** (`test` backend
      ignores it → committed fixtures/CI byte-unaffected, no manifest change). Callers:
      `embed_staged`/`embed_vault` → document, `search_vault.search()` → query. Two
      comparison modes, and the prefix pair is **not** always query-vs-document:
      **asymmetric** query↔note (search — `search_vault`, skill, MCP); **symmetric**
      note↔note = `search_document:` on **both** sides (auto-linking KNN #8, clustering).
      Verified on real Ollama (document vs query vectors differ, bad task raises); golden
      `44ea6f6`, CI 6/6 green. **Real brain (`~/second-brain`) upgraded + re-embedded**
      (`update_brain` → `embed_vault` → `hydrate`): retrieval improved and *separation*
      widened — `"magic number"` top-1 0.238 → **0.124** with #2 at 0.49. That separation
      is exactly what #8's `t_max`/hysteresis calibrate on, so the distance scale is now
      final. Full design in [docs/retrieval-quality.md §1](docs/retrieval-quality.md);
      decision captured as a brain note (`resources/nomic-embedding-prefixes.md`).
- [ ] **Usage log + real-brain ground truth — task #43, backlog (surfaced 2026-08-20).** Nothing in a
      brain records that a note was ever *read*. Every date in the system is a **write** date from git,
      and neither `search_vault.py` nor `mcp_server.py` keeps a counter — so a brain cannot answer
      *"which notes does search never surface?"*, its own `resources/unfindable-is-not-nonexistent.md`
      failure, unmeasured. Proposal: an append-only `data/usage.jsonl` — derived and **git-ignored**
      (`data/*` already covers it), same posture as `brain.db`: safe to delete, loses only history —
      recording `search_second_brain` (timestamp, query, the `embedder.fingerprint()` already emitted,
      ranked result paths) and `get_note` as the "actually reading this" event, joined on time
      proximity for a weak conversion signal. **Never per-note frontmatter:** usage is a per-*machine*
      fact, so a second clone would legitimately disagree, and note content must stay
      machine-independent — the same rule that keeps derived data out of the artifact it describes.
      **The payoff is diagnostic, not a ranker input.** Two uses: (a) the **dead zone** — notes
      retrieved by zero queries, which says the note is phrased wrong or the ranker misses it, and
      which a boost would actively *hide*; (b) **real-brain ground truth** — `tools/ablation.py` today
      measures against the *synthetic* labeled `tests/bench-corpus/queries.jsonl`, so `rrf_k`,
      `hybrid_search` and #8's `t_max` are tuned on a corpus nobody actually searches. Logged
      `(query → note opened)` pairs are the missing real judgments, and replaying them catches the
      regression that matters most — an embed-model swap, after which every vector shifts and the
      results still look plausible.
      **Explicit non-goal: usage must never feed the score.** "Memories that are used become stronger"
      does not transfer — biological strengthening counters *decay*, and a vault does not decay
      (nothing is forgotten, storage is free, recall is exact). A hit counter measures what the ranker
      already surfaced, so boosting on it closes the loop this repo has already ruled against twice:
      `resources/embed-the-substance-not-the-file.md` ("the vectors just slowly become about
      themselves") and #8's mutual-KNN **hub suppression**, which exists precisely to remove this
      rich-get-richer pull. The entrenchment fails *invisibly* — the note never found stays unfindable
      because it was never found. If a use signal is ever wanted in ranking, the defensible form is
      **negative and advisory**: flag zero-retrieval notes for review, boost nothing (asymmetric on
      purpose — boosting fails invisibly, flagging fails cheaply).
      Known bias, stated rather than counted as covered: opened-note is **position-biased** (you open
      what ranked #1), so it is good for catching regressions on known-good pairs and useless for
      discovering what the ranker never showed. (a) and (b) are complementary; neither is sufficient
      alone.

## Spaced resurfacing (task #44, backlog, surfaced 2026-08-20)
Sibling of #43, and the honest answer to what *"memories that are used become stronger"* is actually
reaching for. The vault remembers perfectly; the copy that decays is the one in the **author's head** —
a brain of 30+ notes holds lessons its owner can no longer recall on demand. So the feature that
delivers the biological intuition is **review**, not a ranking multiplier, and unlike a usage boost it
has no feedback loop because it never touches retrieval.
- [ ] **Surface an old note for review on a cadence, chosen without a popularity signal.** Selection
      should be **anti**-popularity — prefer notes least recently *surfaced* (the #43 log is the
      natural input, and the two features share that one file), falling back to uniform-random when no
      log exists so this stands alone. Delivery is the open question: `scripts/resurface.py` is the
      cheap version; an MCP tool lets Claude Desktop open with *"here's a note you wrote in March —
      still true?"*, which is also the natural moment to catch a **stale** note.
      **The staleness question is why this can't lean on git.** `git log` gives the last *write*, and
      it over-reports freshness: the #8 autolink pass rewrote `related_auto:` frontmatter in **23 of
      33 notes** in the live brain on a single day, resetting every one of those file dates with zero
      substance change. A real "last meaningfully changed" derives from `note_view.canonical_body`'s
      content hash, which already distinguishes a substance edit from a tool edit — the same
      projection the sidecar re-embed gate uses.
      **Not a scheduler.** No cron, no daemon — the cadence is "when you ask", the same posture as
      `doctor.py`. Review state (last-shown per note) is derived and git-ignored like the log itself.

## Embed opt-out (task #45, BUILT 2026-08-30) → [docs/embed-opt-out.md](docs/embed-opt-out.md)
- [x] **`embed: false` frontmatter key, so non-note Markdown can live inside a PARA root.**
      Today whether a file is embedded is decided **solely by location** — the four `PARA_ROOTS`
      in `embed_vault.py` and `embed_staged.py`. There is no way to keep a Markdown file inside a
      root without it becoming a note, which blocks a reasonable organizing pattern: a project's
      material in `projects/<project>/` so the whole thing archives or deletes as one unit.
      Non-Markdown already colocates safely (the walkers glob `*.md`), so the gap is narrow but
      real — a project README, meeting scratch, or a draft silently becomes a searchable note and
      dilutes retrieval.
      **Opt-out, not opt-in — the polarity is the whole design decision.** Embedding stays the
      default. Under opt-in, a note you forget to tag is **silently unsearchable**, discovered only
      the day you search for it and get nothing; under opt-out, an untagged file shows up in
      results where it is immediately visible and trivially fixed. Noisy failures beat silent ones,
      and this repo already errs the wrong way once — a note in a non-PARA folder disappears with
      no warning. Do not add a second way to do that.
      **Scope:** honored in `embed_staged.py` (pre-commit) and `embed_vault.py` (bulk); a missing
      or malformed key means embed (never fail closed); no sidecar written for a skipped file and
      an existing stale sidecar removed; `hydrate_cache.py` / `update_cache.py` must not resurrect
      a skipped file into the cache; `doctor.py` reports the **skipped count**, so exclusion is
      visible rather than assumed.
      **Ship a non-embedded template variant.** The emitted templates should include a version
      whose frontmatter carries `embed: false`, so the excluded case has a starting point rather
      than being hand-rolled — the same reason `new-note.md` exists for the embedded case. Note
      `vault/templates/` is already outside the PARA roots, so this variant is for material that
      lives **inside** a root (project scratch, colocated README).
      Document in both disjoint pipes the note gate already spans: the template `CLAUDE.md` block
      and `vault/templates/new-note.md` (`tools/check_note_gate.py` keeps them from drifting).
      **Open:** does `archive/` behave differently, or is that orthogonal? Does `encrypt_vault.py`
      need to know about skipped files, or is it location-based only? Is a folder-level convention
      (leading underscore) worth having alongside, or does one mechanism suffice?
      Surfaced in the live brain while working out how to record CSET algebra subtests — the
      project note and its paperwork trail wanted to live together.
      **BUILT 2026-08-30.** `note_view.embed_excluded` (fails open) honored by `embed_staged`,
      `embed_vault`, `update_cache` and `doctor`; `vault/templates/not-a-note.md` seeded into
      every brain and added to `update_brain.VAULT_OWNED` so an upgraded brain receives it;
      MCP `get_note_template(variant)` / `add_note(folder, embed)` / `add_pdf(folder)` plus
      `add_pdf.py --folder`; CI **gate 20** (`tools/check_embed_opt_out.py`) drives the whole
      chain through real commits and real hooks, with the fail-open cases asserted directly.
      **The three open questions, answered.** `archive/` is *not* special — it is a PARA root
      like any other, and the opt-out is orthogonal to which root a file sits in.
      `encrypt_vault.py` stays **location-based** and encrypts an excluded file like any other:
      the file is still the user's content and still committed, so leaving it in the clear would
      be the bug. A leading-underscore folder convention was **declined** — one mechanism
      suffices, and a second, *invisible* one (a rule you cannot see in the file itself) is the
      opposite of what the polarity argument asks for.
      **Two boundaries left standing on purpose**, documented in the feature page: `tag_hygiene`
      still reads an excluded file's tags (the shipped template has no `tags:` key, so nothing
      leaks in practice) and `glossary_autolink_staged` will still rewrite one (off by default).
      The coherent position is that note tooling should not touch a file that is not a note;
      neither is a silent failure, so neither blocked the ship.
- [x] **Subtask: the MCP surface — three tools, one of which fails silently.**
      `get_note` (path-based), `search_second_brain` and `list_vault` (both `rglob`) already work
      with subfolders unchanged; nothing to do there.
      **`get_note_template` is the priority.** It returns only `new-note.md`, so once the
      `embed: false` variant ships an MCP client has no way to reach it and **every note an
      assistant creates embeds** — the client is locked out of the opt-out entirely. This fails
      *silently* (a plausible embedded file appears), unlike the folder gap below, which fails
      loudly by refusing. Serve the variant, e.g. `get_note_template(variant="")`.
      **`add_note` refuses subfolders** — it hardcodes `VAULT/para_root/<slug>.md` and asserts
      `path.parent == VAULT/para_root`. Add a `folder` argument and an `embed: bool = True` that
      writes the opt-out key, rather than a separate `add_project` tool: a second tool would
      duplicate the whole write path (slugify, refuse-overwrite, encrypt, commit, push) to save
      one argument. Its one real advantage — *enforcing* folder-name == entry-note-name — belongs
      with the deferred pre-commit checks, not in a parallel writer.
      **`add_pdf` hardcodes `dest_dir = VAULT_DIR / para_root`**, so a PDF cannot be colocated in
      a project folder — the exact case colocation exists for. Same `folder` argument.
- [x] **Subtask: `docs/embed-opt-out.md`** — the feature page, per the one-doc-per-feature
      convention (`embed-excluded-block.md`, `tag-hygiene.md`, `auto-linking.md`). Covers the key,
      the opt-out polarity and *why* (silent vs. noisy failure), the template variant, and the
      colocation pattern the whole thing exists to enable.
- [x] **Subtask: document the recommended `projects/` layout — one subfolder per project.**
      **Recommended, never enforced.** A project is goal-bound and ends, so its note and its
      material should archive or delete as one unit; a flat `projects/` scatters that across the
      root and leaves nothing to move. The convention: `projects/<project>/` holds the project
      note plus its colocated material, and `projects/` itself holds folders rather than loose
      notes. No script checks this — `doctor.py` should not grow a rule for it, because a
      one-note project with nothing to colocate is a legitimate exception and a warning would
      train people to ignore warnings.
      **DECIDED 2026-08-30 — the repeated-name form.** The entry note is
      `projects/<project>/<project>.md`, e.g. `projects/algebra/algebra.md`. It looks redundant
      and it is the only form that works: Obsidian's `[[wikilinks]]` resolve by **name**, so
      `[[algebra]]` keeps working across the move to `archive/`, and every note title stays
      unique. A per-folder `index.md` or `README.md` would put many identically-named notes in
      one vault, breaking wikilink resolution and making search results unreadable.
      **Naming rule for everything else in the folder:** `{folder}--{descriptor}.md` —
      `algebra--progress.md`, `algebra--test-1.md`. Folder names carry **no `project-` prefix**:
      the folder moves to `archive/` and a prefix naming its old status would go stale there.
      **Durable concept notes do not live in the project folder.** They go in `resources/`, flat.
      A project folder holds what dies with the project; a lesson that outlives it is a resource,
      and burying it in a folder headed for `archive/` is how it becomes unfindable.
      **DECIDED 2026-08-30 — the entry-note rule RECURSES.** Nesting two levels
      (`projects/algebra/chapter1/`) means `chapter1/` carries its own `chapter1.md`, on the same
      reasoning as the first level: every folder that holds material has an entry note named
      after it. **This raises the stakes on filename uniqueness rather than settling them** — a
      folder called `chapter1` is far more collidable than one called `algebra`, and two projects
      with a `chapter1/` each would produce two `chapter1.md`, which is precisely what breaks
      `[[wikilink]]` resolution. Recursing the convention therefore *depends on* a uniqueness
      mechanism existing, and there is none today.
      **Structure rule:** subfolders belong in `projects/`, with `archive/` as their destination
      when the project ends. Not `resources/` or `areas/` — a resource is filed by topic and an
      area does not end, so neither has the "archive as one unit" motive that justifies nesting.
      Recommended, not enforced, in both cases.

## PARA roots recurse (task #46, DONE 2026-08-30)
- [x] **Document that PARA roots are walked recursively — a capability that already works and is
      written down nowhere.** Every walker uses `rglob`: `embed_vault.py`, `embed_staged.py`,
      `note_selection.py`, `doctor.py`, `tag_hygiene.py`, `glossary_scan.py`, `encrypt_vault.py`.
      So `projects/<project>/note.md` is embedded, searchable, tag-linted and encrypted exactly
      like a note at the root. A grep of `docs/`, `SPEC.md` and the whole `template/` tree for
      "subfolder" / "nested" returns **nothing** — a user has no way to learn this except by
      reading the source or asking.
      Two lines in the emitted `CLAUDE.md`, next to the existing "file it under the right PARA
      root" instruction. **Split from #45 deliberately:** this is true of the shipped system
      today, so it should not wait on a feature. #45's colocation pattern *depends* on it, which
      is why the gap surfaced there.
      **DONE 2026-08-30.** Stated in the emitted `CLAUDE.md` on the existing
      file-it-under-a-PARA-root bullet, and pinned in `SPEC.md` as a contract rather than an
      accident ("**under** means *at any depth*"). #45 had already put it in the emitted README
      twice (the "Everyday use" colocation paragraph and the Layout tree); `CLAUDE.md` was the
      copy that mattered, being the always-loaded one an in-repo agent reads.
      **Re-verified before documenting**, rather than trusting the survey: every walker over a
      PARA root really does use `rglob` (`embed_vault`, `note_selection`, `doctor`,
      `tag_hygiene`, `glossary_scan`, `encrypt_vault`, and the MCP list/search tools).
      **The asymmetry is worth the extra clause**, and both copies now carry it:
      `vault/glossary/` is scanned with a flat `glob`, so a term filed in a subfolder there is
      invisible to the glossary tools. A reader who learns "roots recurse" would otherwise
      generalise it to the whole vault and be wrong exactly once.
      **No gate.** CI gate 20 already fails if a colocated note stops embedding, which is the
      load-bearing half; asserting the other walkers' `rglob` would test the implementation
      rather than a behaviour.

## Moving a note breaks its index entry (task #47, FIXED 2026-08-30) → [docs/note-moves.md](docs/note-moves.md)
- [x] **A renamed or moved note is never re-embedded, and the post-commit cache update then dies
      on the missing sidecar.** Three pieces interact, none wrong alone:
      `note_selection.staged_notes` filters `--diff-filter=ACM` — **`R` is excluded**, so a pure
      `git mv` with no content edit is invisible to the pre-commit hook and nothing re-embeds.
      Sidecars are git-ignored and live beside the note, so `git mv` moves the tracked `.md` and
      **leaves `.<name>.embed.json` behind** as an orphan at the old path.
      `update_cache.py --from-commit` *does* understand renames (delete old row, upsert new), but
      `upsert()` then hits `raise SystemExit("no sidecar … embed it first")` because the new path
      has none.
      Net: the commit lands, the **post-commit hook fails after the fact**, and the cache is left
      mid-update — old row deleted, new row never inserted. `doctor.py --repair` reconciles it
      (drops the orphan, re-embeds the missing sidecar), so this is loud rather than silent, and
      recoverable. But it does not survive unattended use.
      **Not subfolder-specific** — renaming any note at a PARA root hits it today. It surfaced via
      #45 because "archive the whole project folder as one unit" is a *move*, which makes the
      archive half of that workflow the first case that depends on moves working.
      Likely fix: include `R` in the selector and treat a rename as a re-embed at the new path,
      leaving `update_cache` to drop the old row. Check `encrypt_vault.py` too — the same move
      question exists for a blob whose path is inside its envelope.
      **FIXED 2026-08-30.** `--diff-filter=ACM` → `ACMR`, exactly as sketched; `update_cache`
      already handled renames and needed no change. CI **gate 21**
      (`tools/check_note_move.py`) plus five selector tests, three of which go red on `ACM`.
      **One correction to the diagnosis above:** there is no orphan sidecar on a *plaintext*
      brain — `update_cache.delete()` unlinks it as part of dropping the old row, so the end
      state is a note with no sidecar anywhere, not an orphan. The orphan is real on an
      **encrypted** brain, where that delete never runs, and `hydrate_cache` (which rebuilds
      *from sidecars*) then inserts a row for a file that no longer exists. Fixed with
      `embed_staged.prune_orphan_sidecars()`.
      **The encryption check the entry asked for, answered:** the blob half was already
      correct (`orphan_blobs` explicitly covers "the old half of a rename"), and selection was
      immune to the `R` bug because #42 made it read the working tree. Also worth knowing:
      **`git mv` cannot be used at all** on an encrypted brain — the vault is git-ignored, so
      the source is "not under version control".
      **A third defect, found by reproducing rather than reading:** the post-commit failure
      message told the user to run `hydrate_cache.py`, which rebuilds *from sidecars* and so
      cannot fix a missing one — it prints "hydrated N note(s)" and leaves the note just as
      unsearchable. Now names `doctor.py --repair`. Recovery advice that reports success
      without fixing anything is worse than none, because the user stops looking.
      **Not fixed here, filed as #48:** an encrypted brain never updates its cache on commit
      at all.

## Encrypted brains never update the cache on commit (task #48, FIXED 2026-08-30) → [docs/encrypted-commit-indexing.md](docs/encrypted-commit-indexing.md)
- [x] **On an encrypted brain a committed note is embedded but not searchable, contradicting
      the promise the README and `CLAUDE.md` both make.** `update_cache.py --from-commit HEAD`
      asks `git diff-tree` what the commit touched. With encryption on that is
      `enc/<opaque>.md.enc` — not a PARA note — so `is_para_note` rejects it, the tool prints
      "no PARA-note changes in HEAD", and **exits 0**. Nothing is wrong-looking anywhere: the
      pre-commit hook really did embed the note and write its sidecar, the commit really did
      land, and the post-commit hook really did succeed. The note simply is not in the cache
      until someone runs `hydrate_cache.py` by hand.
      **Same class as #42's four blinded selectors and as #47** — a component asking git a
      question a git-ignored vault cannot answer, and getting a plausible empty answer rather
      than an error. That this keeps recurring is the actual lesson: **every `git diff`-shaped
      question in this repo is a candidate**, and the fix each time is to stop asking git.
      Two candidate fixes, and picking between them is the work: teach `update_cache` to map a
      blob name back to its path (the name is a keyed HMAC, so it is computable from the live
      note set, the same trick `orphan_blobs` uses), or have `--from-commit` fall back to the
      working-tree comparison `note_selection.unencrypted_notes` already implements. The second
      reuses an existing answer; the first keeps the incremental "only the changed rows"
      property that stops a big vault rehydrating on every commit.
      Surfaced while building gate 21 for #47 — the gate's encrypted scenario could not assert
      the cache, which is how the gap became visible.
      **FIXED 2026-08-30, resolving it forwards.** Took the first candidate: compute every
      *live* note's blob name (a pure function of the path) and intersect with the blobs the
      commit touched — no decryption, no reverse mapping, and the incremental "only changed
      rows" property survives. The second candidate was not needed. Deletions took neither
      route: a deleted note's name cannot be computed, so the delete half asks a cheaper
      question with a better answer — **which cache rows name a file that is not on disk?** —
      which needs no keys, works in both modes, and also catches a note removed outside a
      commit.
      **Blind is now loud.** With the keys underivable it raises rather than returning `[]`
      and exits non-zero naming `doctor.py --repair`; an empty list there would be
      indistinguishable from "nothing changed", which is the bug itself.
      **CI gate 22** (`tools/check_commit_indexes.py`) runs create/edit/move/delete in *both*
      modes and asserts the user-visible promise — search returns the note — rather than that
      a row exists. Two things learned writing it: search always returns the top **k** (a KNN
      ranks every row regardless of the query), so "absent from results" is only meaningful
      for a row that is genuinely gone — proving an *edit* landed has to read the FTS row
      directly, and the first version of that assertion failed against correct code.
      **The audit this closes.** Every `git diff`-shaped call in the emitted scripts was
      grepped: this was the last blind one. `encrypt_vault`'s `ls-files`/`diff --cached` and
      `doctor`'s `ls-files vault` legitimately ask about **blobs**, which are tracked. The
      recurring shape across #42 (four selectors), #47 and #48 is now enumerated rather than
      open-ended: **a git-ignored vault answers "what changed?" with an empty list, not an
      error, so the failure is silent by construction.**

## Colocate assets with notes (task #50, BUILT 2026-08-30) → [docs/asset-colocation.md](docs/asset-colocation.md)
- [x] **Write a note AND its material into a nested project folder.** `projects/algebra/chapter-1/`
      now holds `chapter-1.md` and `tile-pattern-cpm-source.svg`, and archives as one unit.
      **Two tools, never one `add(filetype=...)`.** An asset is a *sub-feature* of a note, not a
      peer: it needs the note to be meaningful and an orphan of it is unreachable, which fails
      the orthogonality test outright. A merged tool would branch on `filetype` for frontmatter,
      the H1, kebab renaming, the note gate and whether to embed — five behaviours on one
      parameter. `encoding` *inside* `add_asset` is fine; that is one level down.
      **`subpath` (renamed from `folder`), restricted to `projects/` and `archive/`.** Only
      goal-bound work has the archive-as-one-unit motive that justifies nesting; a resource is
      filed by topic and an area never ends, so both refuse loudly. `add_pdf` took the same
      rename — in that module `folder` already meant a PDF *source* folder outside the vault,
      and one word for two locations is how a wrong path gets written.
      **The slug rule bites the entry-note convention.** `add_note(title="Chapter 1")` produces
      `chapter-1.md`, so the folder must be `chapter-1/`, not `chapter1/` as first sketched.
      Name folders as the title slugifies. `add_note` emits an advisory `FOLDER HINT` when it
      writes into a folder with no matching entry note — never a refusal (a one-note folder is a
      legitimate exception), but never silent either.
      **Filename uniqueness is now enforced** (`scripts/check_unique_names.py`, pre-commit).
      Option (a) of the two, because (b) — Obsidian's absolute-path link setting — governs only
      links Obsidian itself creates, and `add_note`, `add_asset` and Claude Code all bypass it.
      It **blocks** rather than warns, unlike the neighbouring line-count guard: a long note is
      visible when you open it, a misrouted link is invisible for months and gets blamed on
      Obsidian. Vault was clean at the time (52 notes, 0 duplicates), so no migration cost.
      **Assets never embed, twice over.** The *file* was already structural — every walker globs
      `*.md`, which is why the `embed: false` frontmatter opt-out was never the mechanism here
      (SVG has no frontmatter to put a flag in). The *reference* was leaking:
      `![alt](tile.svg)` put the filename in the note's vector, so notes displaying diagrams
      resembled each other by how their files were named. `strip_asset_links` removes the target
      and keeps the alt text — a human wrote it to describe the picture, and it is often the only
      description the embedder ever sees. **Consequence to expect on upgrade:** the canonical
      view of any note referencing an asset changes, so `doctor` reports those stale and
      `--repair` re-embeds them. Correct, but not a no-op.
      **Recommended image syntax: `![alt](file.svg)`, not `![[file.svg]]`.** Both render in
      Obsidian; the relative form also renders on GitHub and resolves by *path*, so it does not
      spend the vault's one basename namespace, which the entry-note convention already claims.
      CI **gate 23** (`tools/check_asset_colocation.py`), plus 13 unit tests.
      **Blocked half, deferred to #49:** `add_asset` **refuses** on an encrypted brain, because
      the vault is git-ignored and only `*.md` is encrypted, so the file would reach no commit in
      any form. Refusing beats a success that pushes nothing.

## The MCP interface must correct a stale client (task #51, BUILT 2026-08-31)
- [x] **A capability a client cannot recall is more likely NEW than absent — and nothing said
      so.** Feedback from a live client, after #50 shipped: the tools existed and were correct,
      and it still did not find them. Three separate channels were leaking, and none of them
      failed loudly.
      **The first docstring line is all a collapsed tool index shows.** `add_note` opened with
      "Create a NEW note in the brain, then commit and push it" — `subpath` and `embed` were not
      mentioned until paragraph six, so a caller scanning an index sees a tool it already
      believes it understands and never opens it. Every write tool's first line now names its
      capability surface, and gate 23 asserts it: a capability described only in the body is,
      in practice, undiscoverable.
      **Nothing told the client the schema outranks its memory.** `get_note_template` already
      said it ("the authority on shape — not any convention you might assume"); `add_note` did
      not. That sentence is now on both write tools, and gated.
      **New tool `second_brain_overview`** — read-only, one call, the whole contract: what
      changed recently, every tool that exists *right now*, and the filing/naming/image
      conventions. **Generated from the live tool registry**, so it cannot describe a server it
      is not running in.
      **The dated change list leads, and that ordering is the design.** Every other section
      describes the interface as it *is* — which a confident, stale caller reads straight past,
      because it already "knows" that. Only a dated list of what MOVED can contradict a memory.
      It is a corrective, not a changelog: short entries in the caller's own vocabulary (tool
      and parameter names), pruned after a few releases.
      **What the negative controls taught, twice.** The "every tool appears in the overview"
      assertion was tautological as first written — the overview is generated, so a new tool
      appears automatically. Rewritten, it guards the real regression: someone replacing the
      generation with a hand-kept list. Even then it passed, because it searched the whole
      document and several tool names also occur in the conventions prose; scoping it to the
      tool-list section is what made it able to fail. **An assertion that cannot fail is worth
      less than no assertion, because it also reports success.**
      Also caught here: `check_mcp_server`'s #45 assertions still passed `folder=` after the
      rename to `subpath`, so the live MCP tier had been red since #50 — CI never runs it (the
      `mcp` SDK is an optional dep), which is precisely why it drifted.

## Filename is composed server-side; `title` is the H1 (tasks #52 + #53, BUILT 2026-08-31)
- [x] **`{folder}--{descriptor}.md` was documented in three places and impossible to produce.**
      Two reports, one root cause. A client first noticed that the entry-note example
      (`projects/algebra/chapter-1/chapter-1.md`) demonstrated exactly the name the uniqueness
      rule below it rejects. Checking the proposed fix found the real problem underneath:
      `_slugify` collapses every run of non-alphanumerics to **one** hyphen, so **no title can
      ever produce a double dash** — the convention had never been reachable through `add_note`
      at all, in any form.
      **The first fix was wrong and is superseded.** It changed the convention to a single dash
      (`{parent}-{descriptor}`) to make it reachable without new parameters. That worked, but
      solved the wrong problem: it removed the separator instead of removing the reason it was
      unreachable, and left `title` doing two jobs.
      **The root cause is the coupling.** `title` was the H1 *and* the filename, through a lossy
      transform. But `--` is not prose — it encodes *structure* ("this file is scoped to its
      folder"). Making a caller smuggle structure through a display string is what created the
      bug, and no amount of slugifier tuning removes it: a double space collapses identically,
      and even if it did not it would be invisible in a diff, trimmed by editors, and
      undictatable. **Pass structure as structure.**
      **Built:** `add_note` gains `entry=True` (filename := the last `subpath` segment) and
      `descriptor=...` (filename := `{leaf}--{descriptor}`), mutually exclusive, both requiring
      `subpath`, with the `--` join inserted **after** slugification. With neither, behaviour is
      byte-identical to before — the regression guard for every flat note in every existing
      vault. `title` is now the H1 alone, which also fixes a second problem nobody had named: a
      file that must be called `algebra-1--chapter-1.md` no longer has to be *titled* that.
      **Guardrail, because there is no undo.** With `subpath` set, the composed name must be the
      last segment or start with it plus `--`, checked **before** anything is written. `add_note`
      commits and pushes and this interface has no rename or delete, so post-hoc detection is
      worthless.
      **Compose forward, never invert.** The `FOLDER HINT` used to guess a title by mapping
      hyphens back to spaces, and so advised a call that could not work — for a `--` folder it
      suggested a double-*space* title. It now runs the real composition function and prints the
      arguments that produced the answer, the same principle that makes `second_brain_overview`
      trustworthy (generated from the live registry, so it cannot describe what is not there).
      A gate executes the hint's own suggestion and compares.
      **What the negative controls taught, and it is the durable part.** Four mutations; two
      initially passed. The "every tool appears in the overview" assertion searched the whole
      document, and tool names also occur in the prose — scoping it to the tool-list section is
      what made it able to fail. The "entry+descriptor is refused" assertion matched *any*
      `ValueError`, so it passed on "note already exists" while the rule under test was gutted;
      it now pins the expected reason. **An assertion that cannot fail is worse than none,
      because it also reports success.** Separately, three checks crashed with a traceback
      instead of failing, hiding every later result — each check now runs under a wrapper that
      turns an exception into a named failure.
      Also fixed: `check_mcp_server`'s #45 assertions, which CI never runs (the `mcp` SDK is
      optional) and which had drifted twice — once on the `folder`->`subpath` rename, once here.

## A graph view that stays put between sessions (task #54, backlog, surfaced 2026-09-01)
- [ ] **Obsidian's graph re-runs its force simulation on every open, so the same vault draws a
      different picture each time — evaluate what a brain can ship to make the view stable.**
      **Verified, not assumed:** the live brain's `vault/.obsidian/graph.json` stores forces and
      filters (`centerStrength`, `repelStrength`, `linkStrength`, `linkDistance`, `scale`,
      `search`, `showTags`, …) and **no node coordinates at all**. There is nowhere for a
      position to persist, so this is not a setting anyone has failed to find — core Obsidian
      does not model it. Dragging a node pins it *within the open session* (d3-force fixes a
      dragged node) and that is lost on close.
      **This is a devkit task, not advice**, so the deliverable is whatever a *generated brain*
      should ship. Four candidates, none chosen:
      - **(a) Track `graph.json`, narrowly.** `/vault/.obsidian/` is gitignored on purpose — it
        is per-machine UI state and one `git add -A` otherwise sweeps `workspace.json` into the
        brain. A single negation (`!/vault/.obsidian/graph.json`) would make tuned forces and
        filters travel to a new clone. Cheap and real, but it does **not** stabilise layout —
        it only stops you re-tuning on every machine. Note this is the *same* pattern as the
        `!/vault/templates/new-note.md` exception, and #49 is open precisely because that
        exception list silently drops anything not named in it: adding a second entry should be
        weighed against fixing the classification instead.
      - **(b) Ship a Canvas.** First-party, positions persist in a `.canvas` file, and unlike
        graph settings it is **vault content** — committed, synced, diffable, and it survives a
        clone by construction. This is the honest answer to "I want a consistent view", because
        what people usually want is a *curated map*, not a stable force layout. Open: does the
        devkit seed a starter canvas, or just document the pattern? A seeded canvas that nobody
        maintains is worse than none. Check first whether `.canvas` needs a `.gitignore` change
        and whether `check_content_classification` (gate 18, which walks `*.md` only) has an
        opinion — an unclassified new file type under `vault/` is exactly the #49 shape.
      - **(c) Tune the shipped defaults.** The live brain currently runs `repelStrength: 10`
        (max) with `linkDistance: 250`, which produces a wide, sparse, wobbly layout — about
        the least repeatable configuration available. A tighter default (lower repel, shorter
        links, higher centre) settles into a *similar* shape run to run. Does not fix it;
        materially reduces it, and costs nothing.
      - **(d) A community plugin.** Alternative graph engines exist with layout persistence and
        node pinning — **Juggl** is the one to look at first. **Unverified: check the current
        community plugin list rather than trusting this entry**, which was written from
        recollection and may name a plugin that is abandoned, renamed, or superseded. A brain
        should almost certainly not *depend* on one either way (local-first, minimal deps), so
        the most this can be is a documented pointer.
      **One churn source is ours, not Obsidian's.** `autolink.py` rewrites `related_auto:`
      frontmatter, and every edge it adds or removes changes the graph's topology — so the
      layout moves for a real reason, not just simulation noise. #8's own record notes a single
      pass rewriting 23 of 33 notes in one day. Worth measuring how much of the perceived
      instability is edge churn before tuning forces to hide it.
      Surfaced while using the live brain, not by a failure.

## Fence a region out of the VECTOR but keep it lexically searchable (task #55, BUILT 2026-09-01) → [docs/lexical-fence.md](docs/lexical-fence.md)
- [x] **One marker controlled two exclusions; they are now separable.**
      `update_cache.index_fts` indexes `canonical_body(text)` — the *same* projection the
      embedder uses — so a `no-embed` block is cut from the vector, the content hash **and** the
      FTS5 lexical row. That was deliberate in #39 and is right for what #39 was about
      (decorative ASCII art: if it carries no meaning it should not be retrievable either).
      It is **wrong for reference data.** IDs, phone numbers, account names and dates are
      exactly what BM25 is good at and embeddings are bad at — an identifier is a token, not a
      meaning. Sending them to the lexical half *only* plays to both halves' strengths.
      Surfaced on the live brain: `substitute-permit.md` was at **1722 of 1800** embed tokens
      (96% — one paragraph from failing to embed at all). Fencing its four operational sections
      brought it to 857, and made checkbox edits free (the block leaves the content hash, so no
      re-embed). But it also took `TRDS92FI`, `408-453-6767`, `Ridder Park` and the CTC username
      out of keyword search, which is a real loss and the reason this task exists.
      **Why the timing works, which is what makes this viable:** `index_fts` runs on *every*
      upsert, independent of the embed hash gate in `write_sidecar`. So a lexical-only region
      can be re-indexed on every commit while the vector never moves. No re-embedding, still
      findable by name.
      **PROPOSED DESIGN — pending review, do not build yet:**
      - A second marker pair. Working name `second-brain:lexical-only:begin/end`, chosen over
        `no-vector` because it names the *outcome* ("findable by exact words, not by meaning")
        rather than the mechanism — and because `no-embed` / `no-vector` sound like the same
        thing and would be mixed up.
      - Two projections. `canonical_body()` (vector + content hash) strips **both** markers;
        a new `lexical_body()` (FTS only) strips `no-embed` **and keeps** `lexical-only`.
      - **The main design risk, named:** #39's lesson was that one choke point is what keeps
        the embedding, the hash and the lexical index agreeing. This deliberately introduces a
        second projection, so the two must share the `no-embed` strip and differ *only* on the
        new marker. Anything else and they desynchronise the way excluding at the embed call
        would have.
      - Unpaired-marker detection (`has_unpaired_no_embed`) must cover the new pair too — an
        unclosed `lexical-only` would silently embed the region it was meant to keep out.
      **Three cases this has to serve**, and the middle one is the new one:
      1. *decorative* (ASCII art, diagrams) — out of vector AND lexical. `no-embed`, unchanged.
      2. *reference data* (IDs, numbers, contacts) — out of vector, IN lexical. The new marker.
      3. *volatile status* (checkboxes, progress tables) — out of vector because they churn and
         carry no semantic change; lexical is free (FTS re-indexes anyway) and "TB test" is a
         phrase worth finding. Also the new marker.
      Note cases 2 and 3 want the *same* treatment, so this is **one** new marker, not two.
      **Migration:** once it lands, all four fenced sections of `substitute-permit.md` should
      move from `no-embed` to the new marker — none of them are art. That is the test case.
      **BUILT 2026-09-01, design reviewed first.** `lexical-only` shipped as proposed. The
      open wikilink question turned out to be a non-question: `strip_wikilinks` already removes
      the *brackets* and keeps the *text*, and both projections call it — so a linked term was
      always searchable in both halves. The docstring claiming a difference there was simply
      wrong and was corrected before the code was written.
      **Two refinements from review.** No nesting, one layer only, of either kind — which is
      what makes validity a single pass over the markers in document order and also catches
      *interleaving* (balanced by count, still meaningless). And a shared validator,
      `note_view.fence_errors()`, behind both `scripts/check_fences.py` and the pre-commit
      hook: the scanner and the hook disagreeing about what "valid" means would be this
      feature's own central risk one level down.
      **The #39 risk was overstated in the proposal above and is recorded here corrected.** The
      nasty failure in #39 was the *vector* and the *content hash* reading different views —
      which makes editing an excluded region re-embed the note AND report it stale forever.
      Both still come from `canonical_body`, so that coupling is preserved by construction. The
      lexical index diverging is a milder bug (art becomes keyword-searchable). The narrowness
      rule still holds and gate 24 asserts it — a note with no `lexical-only` region must
      project byte-identically through both — but it guards a smaller thing than claimed.
      **A broken fence blocks the commit**, unlike the neighbouring line-count guard: a fence
      that never closes excludes *nothing*, and the note commits and renders correctly either
      way, so nothing else would ever mention it.
      **Both FTS writers** (`update_cache.index_fts` and `hydrate_cache`) share the new
      projection; those two disagreeing would make a row's contents depend on which path last
      touched it.
      CI **gate 24** (`tools/check_lexical_fence.py`) plus 15 unit tests; four negative controls
      all go red. Migration of `substitute-permit.md` from `no-embed` to the new fence is the
      real-world test case.

## The brain cannot report its own state (task #56, BUILT 2026-09-22) → [docs/dashboard-index.md](docs/dashboard-index.md)
- [x] **Four ways to relate notes, none to report state.** A folder says what archives
      together, a tag says what a note is about, an embedding says what is similar, a wikilink
      says what is related. None of them knows a checkbox is unticked or that a project has
      been waiting three weeks on someone else. **Similarity is not state**, so "where am I?"
      meant opening notes one at a time — the work a second brain exists to remove. Surfaced on
      the live brain, which had 26 open checkboxes across two notes and no way to see that
      without knowing to look in those two files.
- [x] **`vault/dashboard-index.md`, at the vault ROOT — outside every PARA root.** The indexer
      walks `vault/{projects,areas,resources,archive}`, so a file at the root is never embedded
      **by construction**. Deliberately not an `embed: false` opt-out (#45): a flag can be
      forgotten or mistyped and the parser fails open, so a mistake silently joins the status
      table to the corpus. Placement cannot be mistyped. It should not be searchable anyway —
      you never need to *search* for a file whose path is a constant, and a churning table of
      project names is a bad vector that would compete against the notes holding the knowledge.
- [x] **The contract is point, don't copy.** One row per active effort: next action,
      blocked-on, last touched, linking to the note that owns each task. A mirrored checklist
      has two homes and starts **lying** the first time the wrong one is ticked. What earns a
      row is what exists nowhere else — the judgment about what comes next, and the blocked-on,
      which is invisible inside the notes.
- [x] **`VAULT_SEEDED`: a third `update_brain` behaviour — create if absent, never overwrite.**
      `VAULT_OWNED` would clobber the user's live status on every upgrade (maintenance becomes
      data loss); `PRESERVE` would mean an existing brain never receives it, defeating the point
      of shipping it from the devkit. The accepted cost, named in the doc rather than
      discovered: **a seeded file never receives an improvement** — which is right, because the
      contract worth keeping current lives in the managed `CLAUDE.md` block that every brain
      does get. `_is_preserved()` still answers True: it declares *ownership*, and the file is
      the user's the moment it lands.
- [x] **Encryption refuses it, and gate 18 is what found that.** Encryption covers the *whole*
      vault, so it owns this file — correctly, since a list of your projects and who you are
      waiting on is what encryption is for. But an encrypted brain git-ignores `vault/` and
      commits ciphertext, so a plaintext file written there is neither encrypted nor committed:
      **present on disk and silently unbacked-up**. Unforeseen; `check_content_classification.py`
      caught it on the first run after `_is_preserved` was loosened. Encrypted brains now SKIP
      with a reason. Third time a gate has caught a new write path breaking an old invariant.
- [x] **Gated both directions** (`check_claude_block.py`), because each failure hides in the
      other: a dashboard that never arrives looks like a brain that has none, and one that gets
      overwritten looks like a successful update until you open it. Mutation-tested.

## Nothing watched the embed ceiling across the vault (task #57, BUILT 2026-09-22) → [docs/embed-budget-audit.md](docs/embed-budget-audit.md)
- [x] **A note over the budget does not degrade — it fails to embed**, and so is absent from
      semantic search entirely. `embed_staged.py` has warned since #39, but only about the note
      in front of it, so a vault nears the ceiling one untouched file at a time and the first
      news is a commit that will not embed. Measured on the live brain: **six notes above 85% of
      budget**, the largest ~87 words from the hard limit, none of it visible anywhere.
- [x] **The ceiling is 2048, measured not read.** `ollama show` reports architecture context
      2048 *and* a Modelfile `num_ctx` of 8192; binary search settles it — 2031 words embed,
      2046 fail, so the embeddings endpoint honours the architecture. The shipped
      `EMBED_TOKEN_BUDGET = 1800` was already the right margin and is unchanged. It **fails
      loudly** (`the input length exceeds the context length`) rather than truncating, which is
      the good outcome: a silent truncation would leave a note findable by its opening and
      invisible by its end.
- [x] **Most of this already existed** — budget, `estimate_tokens`, fence-aware
      `canonical_body`, the per-note warning. The gaps were narrow: no standing audit, and the
      300-line nudge firing on `embed: false` files where splitting serves nothing.
- [x] **doctor now names notes at ≥85% of budget**, worst first, counted over `canonical_body`
      so fenced regions and opted-out files correctly cost nothing.
- [x] **`Report.needs_edit` keeps the closing hint true.** Every prior problem was
      machine-fixable so the summary could always promise `--repair`; an over-budget note is the
      first that cannot be. Telling someone to run a flag that reports the identical problem
      again is how a hint stops being believed, so the tail now says *these need a note edited*.
- [x] **Gated both sides and mutation-tested.** Gate 11 asserts the note is named, `--repair` is
      not offered, and fencing the bulk clears it; gate 20 asserts the nudge skips an opted-out
      file **and still fires on a real note of the same length** — without that half, deleting
      the check entirely would also pass.

## The front door does not know what shipped (tasks #58 + #59, BUILT 2026-09-24)
- [x] **#58 — a doc-coverage gate, so a feature cannot ship while the README does not know it.**
      Reviewing the top-level docs found `README.md` describing roughly the mid-2026 product.
      Missing entirely: encryption at rest (#42, 3 gates), the `embed: false` opt-out (#45),
      asset colocation and `add_asset` (#50), the filename-uniqueness hook, the `lexical-only`
      fence (#55), tag hygiene (#32), the desktop e2e suite (#33-36), the dashboard index.
      **The cause is structural, not carelessness.** Every feature since #45 shipped with a gate
      that touches the *emitted* docs, so `template/README.md` and `template/CLAUDE.md` stayed
      current. Nothing forces the devkit's own README, so it drifted for four months with no
      signal. The emitted docs are honest because something checks them.
      **A gate, not a generator.** Generating a feature list from `docs/` would make the README
      machine-written, and its job is to *explain* — which needs judgment about what matters. The
      failure was forgetting, not bad writing. So the check asserts consistency between artifacts
      that already exist and leaves the prose alone, the same shape as gate 9 (note-gate drift)
      and gate 23 (a capability missing from a tool description).
      **The objection that shapes the design: a gate needs a source, and a hand-kept source can
      omit a topic too — the gate then stays green and catches nothing.** So chain only to
      sources that are themselves hard to forget, and cross-check them:
      - `emit-manifest.toml` — **cannot** be incomplete: gate 1 walks the golden and fails on any
        unclassified file. Hole: it lists *files*, and a file is not a feature.
      - `tools/ci.py` STEPS — load-bearing, since a gate not listed does not run. Hole: a feature
        that ships with **no gate**.
      - `docs/*.md` — written when a feature ships. Hole: a feature with **no doc**.
      Assert every `ci.py` gate has a `docs/` page and every `docs/` page is named in the README.
      Forgetting then has to happen twice in one commit rather than once.
      **State the residual hole rather than implying it is closed.** A feature shipped with no
      doc, no gate and no README line is invisible to every check. That is not hypothetical — the
      dashboard index did exactly this, and sat ungated until someone asked. Mechanism cannot fix
      it; the repo's own rule that features ship with gates can, and this gate is what turns that
      rule from habit into something enforced.
      **BUILT 2026-09-24.** CI **gate 26** (`tools/check_doc_coverage.py`). The partition is the
      load-bearing part and it works: adding an unclassified page to `docs/` fails the gate, so
      the classification cannot quietly omit a topic the way a hand-kept list would. 32 pages —
      13 product capabilities that must be reachable from the README, 19 internal pages each
      exempted with a written reason, the discipline `EXPECTED_UNENCRYPTED` already uses.
      It found 9 shipped capabilities the README never mentioned, which #59 then wrote up.
- [x] **#59 — refresh README.md and SPEC.md, and give them a current diagram.**
      Do this **after** #58, which produces the list rather than requiring it be reconstructed by
      hand. The README's one diagram is `Obsidian → SQLite vec0 → AI`: no FTS5/RRF, no MCP, no
      sidecars, no encryption. It predates most of the system.
      **Diagram coverage is inverted** — the deepest doc has the best pictures and the entry
      points have almost none. `SPEC.md` has three good ones (the note→sidecar→cache→search chain,
      the Mode A/Mode B generator split); `README.md` has one stale one; `template/CLAUDE.md` has
      none; **21 of 32 `docs/` pages have none**, including those where flow *is* the concept —
      `lexical-fence.md` ("one text, two projections, two indexes" is a picture, and 107 lines of
      prose does it badly), `embed-opt-out.md`, `note-moves.md`, `encrypted-notes.md`.
      **SPEC's gaps are legitimate and a different problem.** §6 delegates per-brain contracts to
      `../second-brain-test/SPEC.md`, so the *product* is specified only in the golden — which is
      scheduled for mothball (G4). There is no single document describing what a generated brain
      does. Either promote the product spec now or add a `docs/` index; OQ-4 ties promotion to
      mothball, but the review suggests the need arrives first.
      **PARTLY DONE 2026-09-24.** README gained a "What a generated brain can do" section
      covering all 13 product capabilities, grouped by what they are *for* rather than by ship
      date — capture/retrieval, the three embedding-exclusion mechanisms, organising a growing
      vault, and where a brain lives. Gate 26 keeps it honest from here.
      **Remaining scope, DECIDED 2026-09-24 — three items, not the whole sweep.**
      1. **Replace the README architecture diagram.** The current one (`Obsidian → SQLite vec0
         → AI`) predates FTS5/RRF, MCP, sidecars, the hooks and encryption, and muddles its own
         axes — "Human Interface" and "Machine Interface" as parallel arrows is not a real
         distinction. Replace with the shape prose does badly: the **write path**
         (`note.md → pre-commit → sidecar → post-commit → cache`), the **read path**
         (`query → FTS5/BM25 + vector KNN → RRF`), the two client surfaces (CLI/skill and MCP),
         and encryption sitting at the *git* layer rather than the note layer.
      2. **Three `docs/` diagrams, not twenty-one.** The test is not "does this page lack one"
         but **"is flow the concept here?"** Most pages without a diagram are bug write-ups, and
         a box-and-arrow picture of a fixed bug is decoration. Earning one:
         `lexical-fence.md` (one text → two projections → two indexes is inherently a picture,
         and 107 lines of prose does it badly), `encrypted-notes.md` (plaintext working tree vs
         encrypted committed form is two worlds), `embed-opt-out.md` (the retraction path).
         **The argument against the other eighteen is maintenance:** every diagram is content
         that must be kept true, and a wrong diagram is worse than none. Put them in `no-embed`
         fences — the mechanism this repo built for exactly this.
      3. **Not gated.** Coverage is gateable (#58 does it); *accuracy* of a diagram is not, and
         a check that asserted which words appear in a picture would fight every future redesign.
      **Split out:** the SPEC-pointer problem turned out to be a different defect — see #60.
      **DONE 2026-09-24.** The README diagram now shows the write path (note → pre-commit →
      sidecar → post-commit → cache), the read path (FTS5 + vec0 → RRF), encryption branching at
      the *git* layer, and both client surfaces sharing one retrieval. Three `docs/` diagrams
      added and no more: `lexical-fence.md` (one note → two projections → two indexes, with the
      content-hash gate shown, since "one difference not two" is the safety argument and prose
      was carrying it badly), `encrypted-notes.md` (plaintext working tree vs opaque committed
      form side by side), `embed-opt-out.md` (the two retraction paths, which are not
      interchangeable). All three sit in `no-embed` fences — a diagram is exactly the decorative,
      token-dense content that mechanism exists for, and it would otherwise dilute the doc.

## The devkit's spec references leave the repo (task #60, FIXED 2026-09-24)
- [x] **Five references point at `../second-brain-test/SPEC.md`, a path outside this repo.**
      Found while asking whether the product spec needs promoting into the devkit (OQ-4). It
      does not — **the content is already here.** `vendor_golden.py` copies every tracked golden
      file, so `tests/golden/SPEC.md` is a 310-line vendored copy sitting in this repo today.
      The defect is narrower and more concrete than "the spec lives elsewhere": the *pointers*
      leave. `SPEC.md` (×4), `README.md` and `CLAUDE.md` all reference `../second-brain-test/`,
      a sibling path that **is not there** for anyone who clones only the devkit — which
      includes **CI**, deliberately self-contained since OQ-1 Option A. A reader following the
      link gets nothing, and the link dies outright at G4 mothball.
      **Fix: repoint the reading references at `tests/golden/SPEC.md`**, noting it is a snapshot
      — while the live golden exists it stays the editable surface, and `vendor_golden.py`
      refreshes the copy. Then add "promote `tests/golden/SPEC.md` to a canonical product spec"
      to G4's mothball checklist, where OQ-4 already says it belongs.
      **Why this is not OQ-4.** OQ-4 asks *when ownership transfers*; that answer is unchanged
      and still "at mothball". This asks why a self-contained repo has links that only resolve
      on the machine that happens to have a sibling checkout. The two were conflated because the
      same file is involved.
      Small — roughly twenty minutes — but it is the kind of thing that only ever gets found by
      someone reading the docs from a fresh clone, which nobody does.
      **FIXED 2026-09-24.** All reading references now point at the vendored copies
      (`tests/golden/SPEC.md`, `tests/golden/CLAUDE.md`), with a caveat in SPEC §6 saying the
      snapshot is the readable copy while the live golden stays the editable one.
      **The distinction that mattered, and it is worth keeping:** a *workflow* reference to
      `../second-brain-test/` — "prototype the feature by hand there" — is **correct** and was
      left alone. It names a working directory, not a document. Only *reading* references
      ("the contract lives here") had to resolve from a clone. Sweeping all of them would have
      broken the build loop's own instructions.

## The PDF source folder is named like a general inbox (task #61, DONE 2026-10-14) → [docs/pdf-ingestion.md §3.2](docs/pdf-ingestion.md)
- [x] **Rename `vault/inbox` to `vault/pdf-inbox`.** Raised from a real brain: the owner wanted an
      inbox for leaving messages to the repo and found the name already taken by PDF ingestion,
      while the task system's `inbox/` means a third thing. Prototyped in the live golden, vendored,
      template rebuilt. Code identifiers (`inbox_dirs`, `list_inbox_pdfs`) deliberately unchanged.
      Existing brains keep `vault/inbox` until their owner edits one config line — `config/` is
      preserved by `update_brain.py`, and that is correct, not a gap.

## A forgotten fence lets a checklist push a note over the embed budget (task #65, backlog, surfaced 2026-10-14)
- [ ] **Drop checkbox lines from the embed input automatically, no fence needed.** Found in a real
      brain: two `- [ ]` items added to a project note, unfenced, took it from under the 1800-token
      budget to over it, and the commit failed to embed. `CLAUDE.md` already says to put volatile
      checklists in a `lexical-only` fence, but a rule that depends on remembering to fence fails
      the first time someone forgets. Make `canonical_body` drop `- [ ]` / `- [x]` lines and their
      indented continuation lines, the way the `lexical-only` fence does: out of the vector and
      the content hash, still in keyword search (`lexical_body`). Then ticking a box never
      re-embeds, and a checklist can never exceed the budget.
      **Prototype it in `../second-brain-test/` first**, per the Development Workflow: change
      `note_view.py`, add tests next to `test_lexical_fence.py`, confirm `doctor.py` and the
      pre-commit budget warning, then vendor, rebuild the template and extend gate 24 (or add a
      gate). Watch for: the view changes the content hash of every note with checkboxes, so every
      upgraded brain will report those notes as stale embeddings once (`doctor.py --repair` fixes
      it). Say so in the upgrade note. Update the `CLAUDE.md` fence guidance so it no longer tells
      people to fence checklists.

## Markdown notes cannot become documents to send (task #66, backlog, surfaced 2026-10-22)
- [ ] **A generic md2pdf tool.** Found in a real brain: a resume and a letter of introduction
      live as vault notes, and each PDF sent to an employer was rendered by hand (an HTML copy
      plus a headless-Chrome command written into the note). Build one tool that renders a note,
      or the part of a note below a `---` rule, to PDF, and document it in a `tools.md`. The
      detailed build prompt is held outside this plan. **Prototype it in `../second-brain-test/`
      first**, per the Development Workflow.

## A brain has no place to leave it a message (task #64, BUILT 2026-10-14) → [docs/inbox.md](docs/inbox.md)
- [x] **Seed `vault/inbox.md` at the vault root; every session reads it first.** Asked for by
      a real brain's owner, who found the word `inbox` taken by the PDF folder (#61) and the
      task system. One line per message, under `## Messages`. The agent does each message or
      converts it, then deletes the line in the same commit (a queue, not a log). `VAULT_SEEDED`
      like the dashboard; `doctor.py` counts what is waiting. Brain README gained a section on
      the dashboard (it had none), its drift audit (#63) and the inbox. Gate 28,
      mutation-tested. Not built: an MCP `add_inbox_message` tool for Desktop.

## Nothing keeps the dashboard honest (task #63, BUILT 2026-10-14) → [docs/dashboard-index.md](docs/dashboard-index.md)
- [x] **Report a stale row, a missing row and a finished row.** Found in a real brain: no row
      updated in three weeks of work, and a new project with thirty open items and no row at
      all. The dashboard is curated by design, so the fix is to make drift visible, not to
      generate the file. `scripts/dashboard_audit.py` is run by `doctor.py` (as needing an edit)
      and by the post-commit hook (only the projects that commit touched, never blocking).
      Emitted `CLAUDE.md` now says to update the row in the same commit as the work. Prototyped
      in the live golden; gate 25 extended to exercise it in a generated brain; mutation-tested.
      Against the brain it came from, it reported exactly the one missing project.

## Upgrading an encrypted brain un-ignores its plaintext vault (task #62, FIXED 2026-10-14) → [docs/encrypted-notes.md](docs/encrypted-notes.md)
- [x] **`update_brain.py` overwrites `.gitignore` from the template and drops the
      `# second-brain:encryption:begin/end` block** that `encrypt_vault.py` wrote, so every
      plaintext note in an encrypted brain becomes one `git add -A` away from the remote. Found
      while rolling #61 out to `second-brain-encrypt`; caught before anything was staged, and the
      block restored by hand there. No gate upgrades an *encrypted* brain and then checks its
      ignore rules — gates 17/19 only cover a brain encrypted at the current version.
      Fix shape: treat the encryption block like the README/CLAUDE.md managed blocks (splice, keep
      what is outside), and add a gate that upgrades an encrypted brain and asserts the vault is
      still ignored.
- [x] **Same rollout, smaller facet: `vault/templates/not-a-note.md` is VAULT_OWNED but not in
      `encrypt_vault.MACHINERY` or the ignore block's allow-list**, so an upgraded encrypted brain
      commits it and `doctor.py` then reports it as a PLAINTEXT note. It is a devkit template, not
      user content, so nothing leaks — but a false alarm in the one check that must never cry wolf.
      **FIXED 2026-10-14.** `update_brain.py` re-splices the block into the re-emitted
      `.gitignore` whenever the brain is encrypted or already has one, with the **current**
      `IGNORE_BODY` so older brains receive new allow-list lines. `encrypt_vault.MACHINERY` now
      names both templates and the allow-list is generated from it (prototyped in the golden).
      **Gate 27** (`tools/check_encrypted_upgrade.py`) ages an encrypted brain, upgrades it and
      asserts the vault stays ignored, only MACHINERY is tracked and doctor finds no PLAINTEXT;
      it also pins MACHINERY == VAULT_OWNED and that a plaintext brain grows no block. Verified to
      fail 3 assertions against the pre-fix `update_brain.py`.

## An MCP client can create a note but not change one (task #67, BUILT 2026-10-27) → [docs/mcp-server.md](docs/mcp-server.md) §3.6
- [x] **Add `replace_note`, so Claude Desktop can edit an existing note.** Today the server only
      creates: `add_note` refuses to overwrite and nothing else writes. Design agreed in a
      second-brain session 2026-10-27.
      **The hash must be a WHOLE-FILE digest, not `content_hash`.** This is the one design point
      that changed on inspection. `content_hash` runs over `canonical_body`, which strips fenced
      regions — so it is blind by design to an edit inside a `no-embed` or `lexical-only` fence.
      Measured: after ticking a checkbox inside a `lexical-only` fence the content hash is
      **equal** and a whole-file sha256 differs. Using it would let Desktop write over a
      checkbox someone ticked in Obsidian and report success, which is precisely the failure the
      hash exists to prevent. Use sha256 of the working-tree bytes, frontmatter included.
      **`get_note` shape — least breaking.** Keep the default return byte-identical and add
      `with_hash: bool = False`; when true, return a JSON object as *text*
      (`source_file`/`hash`/`content`), so the declared return type stays `str` and no current
      caller changes. Two alternatives rejected: appending the hash to the Markdown pollutes the
      text the client then writes back, and a separate `get_note_hash` tool **races** — the file
      can change between the two calls, yielding a hash for content nobody read.
      **Order of operations in `replace_note`**, and the order is the design: check the target is
      allowed → refuse a missing file (never create; that stays `add_note`) → hash on disk and
      refuse a mismatch → run `fence_errors` on the **new** body *before writing*, so a
      malformed fence never reaches disk → write → reuse `add_note`'s tail (encrypt when on,
      pathspec add/commit, re-add after hooks, push). **On commit failure, restore the previous
      bytes** — `add_note` unlinks on failure, but an edit has something to put back.
      **Targets:** `.md` under the four PARA roots, plus `vault/dashboard-index.md` and
      `vault/inbox.md`. Refused: the glossary (it has `add_glossary_term`, which link-cascades —
      a raw edit would bypass that), `templates/`, non-`.md` assets, sidecars, anything outside
      `vault/`.
      **The dashboard stays need-to-know.** It is in the allowlist and **not** named in the
      docstring or `second_brain_overview`; a client reaches it with
      `get_note("vault/dashboard-index.md")`. Refusal messages name what was refused, never the
      whole allowlist, because a docstring that lists allowed targets advertises it.
      **Encryption:** `get_note` reads the working tree, which is plaintext even on an encrypted
      brain, so the hash and the write agree by construction. Tested explicitly rather than
      asserted.
      **Where the logic lives, and why it is not in `mcp_server.py`.** `check_mcp_server.py` is
      **not in `ci.py`** — the `mcp` SDK is an optional dependency — and it has drifted twice in
      one session for exactly that reason. So the allowlist, the hash and the pre-write check go
      in a new emitted module (`scripts/note_edit.py`) that imports nothing optional, gated
      hermetically; the MCP-level assertions go in the manual tier on top.
      **BUILT 2026-10-27.** CI **gate 29** (`tools/check_note_edit.py`) plus 18 unit tests and
      `replace_note` assertions in the manual MCP tier. Three negative controls go red: making
      the token `content_hash`, making the glossary editable, turning the allow-list into a
      deny-list.
      **Verified live in the golden** before productizing — a real edit, a real commit, the hook
      re-embedding, and the same token refused on a second attempt.
      **Two things the work itself taught.**
      1. **Proving the write path end to end pushes.** `replace_note` pushes by design, exactly
         as `add_note` does, so the probe edit reached the golden's remote before I had thought
         about it. The probe was reverted, but the lesson generalises: *testing a push-on-write
         tool in a repo with a remote is a push*, and the only safe rehearsal surface is a brain
         with no remote or a bare one.
      2. **Gate 23 caught a regression I introduced while documenting this one.** Adding "use
         `replace_note`" to `add_note`'s first description line pushed `embed=False` out of it,
         and that line is all a collapsed tool index shows. The gate failed, which is precisely
         the job it was built for in #51.

## CI has not run gates 11–29 since 2026-07-14 (task #68, FIXED 2026-11-17)
- [x] **Make CI run every gate, with the optional dependencies installed.** The question was
      whether gates 19, 23 and 27 skip in CI because `cryptography` is absent. The answer is
      worse: **CI never reaches them.** The workflow installs no packages, so `scripts/db.py`
      fails on `import sqlite_vec` and gate 10 goes red. Every push since 2026-07-14 failed
      there — 63 runs, last green run `29362278031` on `698d412`. The local gate was green on a
      dev machine with the packages installed, so "local ≡ CI" held for the commands and not
      for the environment. Evidence, from run `43359055774` (`f06c5c8`, 2026-11-13):

      ```
      === 10/29 config matrix (every toggle exercised off its default) ===
        FAIL  hybrid_search: default true -> exercised at '0'
        FAIL  rrf_k: default 60 -> exercised at '10'
          (skipped: optional 'cryptography' not installed)
        FAIL  hybrid_search=0: hydrate_cache failed
        FAIL  rrf_k=10: hydrate_cache failed
      ✗ CI FAILED at step: 10/29 config matrix (every toggle exercised off its default)
      ```

      Reproduced locally in a bare venv: `hydrate_cache.py` → `ModuleNotFoundError: No module
      named 'sqlite_vec'`. `tools/check_mcp_server.py` is not in `tools/ci.py` at all.
      **Fix (small).** The workflow installs the brain's own `template/requirements*.txt` (base,
      crypt, mcp, pdf) at setup, and `tools/ci.py` gains the MCP tier as gate 30. CI's
      principle still holds: no network at test time, no Ollama, no external repo — a PyPI
      install happens at setup, not in a gate.
      **Second finding — needs a decision.** With the dependencies installed as a user would
      install them, `mcp>=1.2` resolves to **mcp 2.3.0**, which renamed `FastMCP`. The emitted
      `scripts/mcp_server.py` then fails to import, so gate 23 and gate 30 go red. A brain
      created today and set up from its README gets a Claude Desktop server that cannot start.
      With `mcp<2` installed, all 29 gates and the MCP tier are green locally. Options: pin
      `mcp>=1.2,<2` in `requirements-mcp.txt` (prototyped in the golden, then vendored), or
      port `mcp_server.py` to the 2.x API. Until one lands, CI fails at gate 23 — truthfully.
      - [x] Workflow installs the four requirement files; MCP tier is gate 30. Local, with the
            deps installed and `mcp<2`: **30/30 green**, no dependency skips. Mutation-tested,
            each through its own gate: a pass-through cipher turns gate 19 red (canaries
            readable in the clone); dropping the `.gitignore` encryption block on upgrade (#62)
            turns gate 27 red; removing `get_note`'s path guard turns gate 30 red.
      - [x] Decided 2026-11-17: **pin now, port later.** The pin is golden `81e77a3`, vendored
            into the devkit; the port is task #69.
      - [x] **A skip fails in CI** (decided 2026-11-17). With `CI=true`, `tools/ci.py` runs a
            step 0 that requires every package in `template/requirements*.txt` and imports every
            module the gates probe; `_run` fails any gate whose output reports a dependency skip.
            Both are needed: gate 14 discards its PDF suites' output, so a `pypdf` skip there is
            never printed. Locally a skip stays a skip. Proven: pinned clean venv 30/30 local and
            31/31 with `CI=true`; with `cryptography` removed the `CI=true` run fails at step 0,
            gate 19 alone fails under `CI=true` and passes locally; gate 30 fails under `CI=true`
            with `mcp` removed.
      - [x] Pushed 2026-11-17. First CI run (`44249257681`): steps 0–18 green, **gate 19 red** —
            run for the first time since July. The test created its bare remote with git's
            default branch and pushed `HEAD:main`; the runner's git defaults to `master`, so the
            clone checked out nothing. Local Apple git defaults to `main`, which hid it. Fixed by
            `--initial-branch=main`. Gates 7 and 30 also use bare remotes but push `HEAD` into a
            default-branch bare repo, so both sides follow one default; no other gate names a
            branch. The empty clone also exposed two vacuous assertions — "no notes in the clone"
            and "nothing readable" both passed on nothing, and the canary loop printed `ok` after
            a leak. Gate 19 now requires the expected blobs and a checked-out commit first, and
            treats a `git grep` that cannot search as a failure. Mutation-tested: removing the pin
            (empty clone) turns it red before either assertion runs; a pass-through cipher fails
            on the canaries with no false `ok`. Full `tools/ci.py` with `CI=true` and
            `init.defaultBranch=master` forced: 31/31.
      - [x] Second CI run (`44250521785`): steps 0–22 green, **gate 23 red**. Several of its
            checks import `mcp_server` into the gate's own process, and `add_note`'s commit hook
            ran with that process's environment, which lacked `SECOND_BRAIN_EMBEDDER=test`. So
            the hook embedded through a real Ollama — present on the dev machine, absent in CI.
            These checks had never run in CI, because `mcp` was not installed. Fixed by
            applying the gate's env to `os.environ` around the in-process calls. **Guard:**
            `tools/ci.py` now points `OLLAMA_HOST` (the only embedder endpoint a brain reads) at
            an unreachable address for every run, so a gate that reaches a real Ollama fails on
            a dev machine too. Proven with Ollama running: the unfixed gate passes run directly
            and fails under the guard with CI's exact three failures. Full `tools/ci.py` with
            `CI=true` and `master` forced: 31/31.
      - [x] First fully green CI run: `44251479842` on `c24e5c5`, 31/31 (step 0 + 30 gates) —
            the first green run since 2026-07-14. Closed 2026-11-17, owner confirmed.

## The MCP server only runs on mcp 1.x (task #69, backlog, surfaced 2026-11-17)
- [ ] **Port `scripts/mcp_server.py` to the mcp 2.x API, then lift the `<2` pin.** mcp 2.x renamed
      `FastMCP` to `MCPServer` (`from mcp.server.mcpserver import MCPServer`) and changed other
      APIs; see the SDK's v2 migration guide. #68 pinned `mcp>=1.2,<2` in `requirements-mcp.txt`
      so a fresh install works today, but a pin only delays the break: mcp 1.x stops getting
      fixes, and a user who already has 2.x installed for another tool hits a conflict.
      **Prototype it in `../second-brain-test/` first**, per the Development Workflow, then
      vendor. Check every 2.x change against the contracts the MCP tier pins: no tool advertises
      an `outputSchema` (older Desktop clients drop such tools), tool descriptions reach the
      client unchanged (gate 23), and elicitation still works for `add_pdf_guided`. Gates 23 and
      30 must pass against 2.x with the pin removed; run them with 1.x too if the pin keeps a
      lower bound.

## On an encrypted brain, an MCP write is committed but never embedded (task #70, backlog, surfaced 2026-11-17)
- [ ] **`add_note` and `replace_note` commit a note on an encrypted brain without embedding it,
      and both report the wrong thing.** Found rolling #67 out to `~/second-brain-encrypt`.
      **Evidence (reported, 2026-11-17).** In a no-remote clone of the encrypted brain, with the
      hooks active, neither tool produced an embedding file (`.<name>.embed.json`) for the note.
      - `add_note` warned that the git hooks are not active. They were. The warning infers its
        cause from a missing embedding file alone (`mcp_server.py`, the `sidecar.exists()`
        branch), so any other cause is misreported as this one.
      - `replace_note` always ends with "re-embedded by the pre-commit hook, so the new text is
        searchable now". It checks nothing before saying so, so here the claim was false.
      **Suspected cause — unproven, but the code supports it.** On an encrypted brain the
      pre-commit hook asks `note_selection.notes_for_commit()`, which returns the notes "whose
      plaintext differs from the blob committed for them" (`unencrypted_notes` →
      `encrypt_vault.needs_encrypting`). Both tools call `_encrypt_for_commit` **before**
      `git commit`, so the blob already matches the plaintext when the hook asks, the selector
      returns nothing, and nothing is embedded. Same family as #42, #47 and #48: on an encrypted
      brain "what changed?" quietly answers "nothing". A manual edit plus `git commit` does not
      hit this, because there the hook does the encrypting.
      **Not covered by any gate.** #42 already named this gap: "the MCP `add_note` write path
      under encryption has no automated test". Gate 22 commits with plain `git commit`, gate 27
      tests the upgrade, and gate 29 tests the edit token, not the embedding.
      - [ ] Reproduce on a generated encrypted brain with no remote (a push-on-write tool in a
            repo with a remote pushes — see #67).
      - [ ] Add a test that fails first: after an encrypted `add_note` and an encrypted
            `replace_note`, the note's embedding file exists and the note is found by search.
            Extend gate 27 or add a gate. Mutation-test it.
      - [ ] Fix the selection, either by encrypting after the hook embeds or by having the
            selector see notes the commit stages. Prototype in the golden first.
      - [ ] Make both messages tell the truth: `add_note` names the hooks only when they are
            really inactive, and `replace_note` checks the embedding file before claiming a
            re-embed.
      Related: #49 (encryption drops non-`.md` vault files).

## Claude Desktop never learns about the inbox or the dashboard (task #71, BUILT 2026-11-25, rollout pending)
- [~] **Name `vault/inbox.md` and `vault/dashboard-index.md` in the MCP interface.** An agent in
      the repo learns both files from `CLAUDE.md`. An MCP client never sees `CLAUDE.md`, and the
      server names neither file, not even in `second_brain_overview`. `get_note` already reads
      both; the gap is discovery, not access. Two silent failures follow: a Desktop client
      answers "what should I work on?" from similarity-ranked search, and a message the owner
      left in the inbox waits until a repo session opens.
      **This reverses one #67 decision on purpose.** #67 kept the dashboard need-to-know: in
      `replace_note`'s allow-list but named nowhere. The owner's spec (2026-11-25) asks for both
      files to be named, because need-to-know turned out to mean never-known.
      **Scope (devkit only).** Rolling the change out to the two real brains is a separate step,
      run later with `update_brain.py`.
      1. `second_brain_overview` gains a *Status files* section above the conventions, with one
         instruction per file: read the inbox at session start and delete each handled line
         with `replace_note`; read the dashboard for status questions and update a row after a
         write changes its project.
      2. One dated `INTERFACE_CHANGES` entry naming both files.
      3. `get_note`'s docstring names both root status files.
      4. A missing file is reported as absent in the overview. The overview does not fail and
         does not point at it.
      **Drift: a CI check, not runtime generation.** The rule text of each section in
      `CLAUDE.md` ("The dashboard", "The inbox") sits between markers. The server holds the
      same text, and a new gate fails when the two copies differ, like gate 9 for the note
      gate. The server adds only MCP-specific lines (which tool to call). Runtime generation
      was rejected: the `CLAUDE.md` sections name in-repo commands (`doctor.py`, the post-commit
      audit) that a Desktop client cannot run.
      **Decision on starter files: no change to `update_brain.py`.** It already seeds both files
      create-if-absent and never overwrites (`VAULT_SEEDED`, #56/#64). It skips an encrypted
      brain on purpose, and that is the one real case (`~/second-brain-encrypt`). Changing the
      encrypted path belongs with #70/#49, which own that write path. On such a brain the
      overview now says the file is absent, which is the required behaviour.
      Not changed: neither file is embedded or searchable; the overview still writes nothing;
      no new tool.
      - [x] Built in the vendored golden (`tests/golden/`) and `template/` rebuilt. **The live
            golden (`../second-brain-test/`) is NOT updated.** This session was not allowed to
            change other repos, so the change was prototyped there, saved as a patch, and the
            golden restored to clean. **Apply the patch to the live golden before the next
            `vendor_golden.py`**, or vendoring reverts the feature (gates 30 and 31 would then
            fail, so the loss cannot be silent). The patch is in the git-ignored
            `sandbox/task71-live-golden.patch`; `git diff` of `tests/golden/` in this task's
            commit carries the same change.
      - [x] Gate 31, `tools/check_status_files.py`: compares each `CLAUDE.md` `status-file`
            block with its server copy (read by `ast`, no `mcp` import). It runs its own
            negative control (a one-sided `CLAUDE.md` edit must fail). Mutation-tested by hand:
            a server-only edit and a missing marker both fail.
      - [x] MCP tier (gate 30) gained: the overview names both files with their own
            instruction and changes neither tree nor HEAD; `get_note` returns both byte for
            byte; `replace_note` deletes exactly one inbox line and refuses after an owner edit
            between read and write; with either file moved away the overview says `ABSENT` and
            keeps the other instruction. Mutation-tested: forcing "present" fails 2 assertions,
            dropping the section fails 6.
      - [x] Full `tools/ci.py` green: **31/31**, no dependency skips (local, mcp 1.x). The first
            run failed gate 23: it reads every `.md` path in any tool description as an
            `add_note` filename example, and the new `get_note` sentence names two vault-root
            files. The gate now skips a file directly under `vault/`, which `add_note` can never
            create.
      - [ ] Roll out to the two real brains with `update_brain.py` (owner/leader, after push).

## The real brains moved into the brain-workspace (task #72, DONE 2026-11-27)
- [x] **Make `CLAUDE.md` say where the real brains live now.** Both real brains are now checkouts
      inside the `brain-workspace` git-workspace, next to this repo: `second-brain/` and
      `second-brain-encrypt/`. `~/second-brain` and `~/second-brain-encrypt` are symlinks to
      them, so every client that uses the home path (Claude Desktop, `~/.claude.json`, the
      `second-brain` skill, Obsidian) still works. The brains moved because they are in active
      development, and they can move back out later. The `CLAUDE.md` section "The user's real
      brain is unmanaged on purpose" said the opposite and told agents not to move it.
      Docs only: the many `~/second-brain` mentions elsewhere stay true through the symlink, so
      they are not changed.
      - [x] Rewrite the `CLAUDE.md` section for the new location.
      - [x] Close the task (owner approved 2026-11-27).

## `replace_note` claims a re-embed for a file it never embeds (task #73, backlog, surfaced 2026-11-27)
- [ ] **Make `replace_note` report the embedding truthfully for a file outside the PARA roots.**
      `replace_note` ends every reply with fixed text: "re-embedded by the pre-commit hook, so
      the new text is searchable now" (`scripts/mcp_server.py`, around line 1026). The text is
      false for a file outside the PARA roots, because the hook embeds only PARA notes.
      **Why it matters now.** Since #71, Claude Desktop edits `vault/inbox.md` and
      `vault/dashboard-index.md` with `replace_note`. Both files are outside the PARA roots, so
      the false line now appears on every inbox cleanup and every dashboard update. One Desktop
      client already warned the owner that the hook "may be indexing more than intended".
      **Requirement.**
      - [ ] For a PARA note, report "re-embedded".
      - [ ] For any other file, report "not embedded, outside the PARA roots, by design".
      - [ ] Add a test for each case. Prototype in the golden first.
      **Open question — not decided.** `replace_note` and `add_note` push to the remote at once
      (`_push`). Repo sessions leave pushing to the owner. Should MCP writes keep pushing?
      **Source.** The owner's proposal on MCP status files (2026-11-27): requirement 6 and
      findings 3 and 4. The proposal file is not kept; this task holds its facts.
      Related: #70 (on an encrypted brain the same "re-embedded" line is false for a PARA note
      too, so the two fixes touch the same message).

## A brain has no PDF inbox until its owner creates one (task #74, DONE 2026-11-30) → [docs/pdf-ingestion.md §3.3](docs/pdf-ingestion.md)
- [x] **Make sure every brain has its configured PDF inbox, with no manual `mkdir`.**
      `vault/pdf-inbox` is the configured PDF source folder (`[pdf] inbox_dirs`), but the live
      brain (`brain-workspace/second-brain`) does not have it. On 2026-11-30 MCP
      `list_inbox_pdfs` returned `{"folder": ".../second-brain/vault/pdf-inbox", "exists": false,
      "readable": false}`, so the owner must create it by hand before `add_pdf` can work.
      **Three cases must hold:** a new brain, a brain after `update_brain.py`, and a fresh clone.
      Git does not track an empty folder, and the PDFs in it are git-ignored, so a clone never
      carries the folder.
      **Approach: a tracked placeholder, `vault/pdf-inbox/.gitkeep`, delivered as `VAULT_SEEDED`.**
      The generator emits it (`seeds/pdf-inbox/.gitkeep`, copied by `seed_vault.py`), and
      `update_brain.py` creates it on an existing brain if absent and never overwrites it. Being
      tracked, it reaches every clone. `.gitignore` is unchanged: `/vault/**/*.pdf` still ignores
      every PDF in the folder and does not match `.gitkeep`.
      **Why.** Owner decision (2026-11-30): creating folders is the job of the generator and
      `update_brain.py`, not the MCP server, `doctor.py` or `add_pdf.py`. `VAULT_SEEDED` is the
      precedent for this exact need (#56 dashboard, #64 message inbox): create if absent, the
      user's forever after. `doctor.py` keeps its read-only "PDF source folder absent" report.
      **Withdrawn first build (c2d2cc1).** It created the folder at runtime
      (`ensure_brain_inboxes()`, called from the MCP server, `add_pdf.py list` and `doctor.py`).
      The follow-up commit removes it and its tests.
      **Limitation: encrypted brains are out of scope** (owner decision). `update_brain.py` skips
      every `VAULT_SEEDED` file on an encrypted brain, and that vault never reaches git as plain
      files (#49), so `second-brain-encrypt` and its clones still need a manual
      `mkdir vault/pdf-inbox`. The encrypted path is unchanged.
      - [x] Built in the vendored golden (`tests/golden/`): `seeds/pdf-inbox/.gitkeep`,
            `vault/pdf-inbox/.gitkeep`, README note. `emit-manifest.toml` and
            `update_brain.VAULT_SEEDED` gained the entry; `template/` rebuilt.
      - [x] Gate 32, `tools/check_pdf_inbox.py`: a generated brain commits the placeholder and
            ignores a PDF beside it; a clone has the folder; `update_brain.py` delivers and
            commits it to a brain that lacks it, and plans nothing once it exists; `doctor.py`
            reports a missing inbox and does not create it. Mutation-tested: dropping the
            `VAULT_SEEDED` entry fails 2 assertions; a gitignore rule swallowing the folder
            fails 3. `test_pdf_gitignore.py` gained a placeholder case, and its missing
            `__main__` block was added: gate 14 runs suites as scripts, so the file had run
            zero tests since #39.
      - [x] Full `tools/ci.py` green: **32/32**.
      - [x] **Rollout** (done 2026-11-30):
            1. Live golden `../second-brain-test`: the patch is committed as 8a630aa and pushed.
            2. Devkit: 56e36f3 is pushed.
            3. `second-brain`: `update_brain.py --apply` created and committed
               `vault/pdf-inbox/.gitkeep` (3b87d9d, pushed).
            4. `second-brain-encrypt`: skipped by owner decision. `update_brain.py` skips the
               placeholder there. The folder exists, made by hand, but a new clone of that brain
               still needs a manual `mkdir vault/pdf-inbox`. The encrypted-brain limitation
               above stays in force.
            Neither real brain ever received the withdrawn runtime code (checked 2026-11-30;
            3470613 is in the live golden only), so no MCP restart was needed to undo it.
      - [x] Close the task (owner approved 2026-11-30).

## Every commit deletes every PDF sidecar (task #75, DONE 2026-11-30)
- [x] **Make the pre-commit prune keep a PDF sidecar while its PDF exists.**
      `prune_orphan_sidecars()` in `scripts/embed_staged.py` maps every `.X.embed.json` to a
      note `X.md`. A PDF sidecar is named for the full filename, `.X.pdf.embed.json`, so the
      prune looked for a note `X.pdf.md`, found none, and deleted the sidecar. It runs on every
      commit, so every commit deleted every PDF sidecar.
      **Why it stayed hidden.** The search cache keeps the PDF rows, so search still works.
      A cache rebuild from sidecars (`hydrate_cache.py`, also run by `doctor --repair`) then
      drops every PDF.
      **Found in the live brain** (`second-brain`, 2026-11-30, its task 29edc5): commit a28ba38
      deleted the sidecar of
      `vault/projects/stats-161-prep/stats-161-prep--res-6-012-textbook-summary.pdf`. That
      sidecar was rebuilt by hand afterwards.
      **Fix.** A sidecar whose note is missing is read once. If it is a chunked (PDF) sidecar
      (a `chunks` list, the same test `doctor` and `hydrate_cache` use), it is an orphan only
      if its PDF is gone. Note-sidecar pruning is unchanged. An unreadable sidecar counts as a
      note sidecar, as in `doctor`.
      **Other code that maps a sidecar to its source, checked:** `doctor.py` and
      `hydrate_cache.py` already split by the `chunks` key. `update_cache.delete()` and
      `mcp_server.py` map a note to its sidecar, not a sidecar to a source, so a PDF sidecar
      never matches. `seed_vault.py --wipe` removes all sidecars by design.
      **Encrypted brains.** The prune is shared code and runs on both kinds of brain, so the
      fix applies to both. No encrypted-only code changed. Gate 21 tests both.
      - [x] Fixed in the vendored golden (`tests/golden/scripts/embed_staged.py`); `template/`
            rebuilt.
      - [x] Gate 21 (`tools/check_note_move.py`) gained `scenario_pdf_sidecar`, plaintext and
            encrypted: a commit keeps the PDF sidecar, `hydrate_cache` restores the PDF's
            passages, and a commit after the PDF is deleted prunes the sidecar. It failed on
            the old code (2 assertions) and passes on the fix.
      - [x] Full `tools/ci.py` green: **32/32**.
      - [x] **Rollout** (done 2026-11-30):
            1. Live golden `../second-brain-test`: the patch is committed as 476c55a and pushed.
            2. Devkit: 2c3c985 is pushed.
            3. `second-brain`: `update_brain.py --apply` brought it to 2c3c985 (5194a07, pushed).
            4. `second-brain`: a one-off command re-embedded every vault PDF with no sidecar.
               All three PDFs are now searchable: Agent Quality (23 passages), The New SDLC
               Vibe Coding (22), and the stats-161-prep textbook summary (30). A later note
               commit (8a41282) kept all three sidecars, so the fix works in the live brain.
            5. `second-brain-encrypt`: skipped by owner decision. It holds no PDFs today.
      - [x] **Gap, not fixed here — moved to #76.** No shipped command re-embeds a
            PDF that is already in the vault, and `doctor` does not report a vault PDF with no
            sidecar (it walks sidecars only). `add_pdf` refuses an existing destination, and
            `doctor --repair` re-embeds only PDFs that still have a sidecar. On 2026-11-30 the
            live brain has two such PDFs, in neither the sidecars nor the cache:
            `vault/resources/Agent Quality.pdf` and
            `vault/resources/The New SDLC Vibe Coding.pdf`. **Filed as #76** (owner decision
            2026-11-30): `doctor` reports "PDF not embedded (no sidecar)" and `--repair`
            rebuilds it in place.
            The rollout rebuilt both PDFs with a one-off command (step 4 above).
      - [x] Close the task (owner approved 2026-11-30).

## `doctor` cannot see or repair a vault PDF with no search data (task #76, backlog, surfaced 2026-11-30)
- [ ] **Make `doctor` report a vault PDF with no sidecar, and make `doctor --repair` rebuild it
      in place.**
      **Facts.** On 2026-11-30 two PDFs in the live brain had no sidecar and no cache rows, so
      search could not find them: `vault/resources/Agent Quality.pdf` and
      `vault/resources/The New SDLC Vibe Coding.pdf`. `doctor` checks only PDFs that have a
      sidecar, so it reported them as fine. `add_pdf` refuses a PDF already in the vault, so no
      shipped command could rebuild them. A one-off command rebuilt them (see #75, rollout
      step 4).
      **Cause unknown.** The owner is not sure whether `add_pdf` was used for these two PDFs. If
      it was, the #75 prune bug is the likely cause. If not, the PDFs were copied into the vault
      by hand and never embedded. The fix must cover both cases.
      **Goal (owner decision, 2026-11-30).**
      - [ ] `doctor` reports "PDF not embedded (no sidecar)" for every PDF in the vault that has
            no sidecar. Today it reports the same shape for a note: "note not embedded (no
            sidecar)".
      - [ ] `doctor --repair` rebuilds that PDF's sidecar and cache rows in place. It does not
            move, copy or rename the PDF.
      - [ ] Gate test: a brain with a vault PDF and no sidecar. `doctor` fails and names the
            PDF; `doctor --repair` writes the sidecar and cache rows; search then finds a
            passage from the PDF; a second `doctor` run is green. Mutation-test it.
      - [ ] Prototype in the golden first, then vendor, rebuild `template/`, full `tools/ci.py`.
      **Open points for the build.** Which PDFs count: every `*.pdf` under the PARA roots, or
      only folders in `[pdf]` config. Whether the repair needs `pypdf` (an optional dependency)
      and what `doctor` says when it is absent. Encrypted brains: PDFs are git-ignored there
      too, so check the same walk works.
      Related: #75 (the prune bug that can cause this state), #7 (PDF ingestion).

## `doctor` cannot see a stale dashboard row until after the commit (task #77, backlog, surfaced 2026-12-06)
- [ ] **Make `doctor`'s dashboard check count uncommitted note changes, so it flags a stale row
      before the commit.**
      **Problem.** `dashboard_audit.audit()` marks a row stale when
      `last_commit_date(root, target) > row.touched`. `last_commit_date` reads `git log`, so it
      sees only committed changes. `doctor.py`'s `check_dashboard` calls the same `audit()`. A
      session runs `doctor` **before** it commits, when the note edit is not yet in git history.
      So `doctor` reports the dashboard rows as current. The post-commit audit then flags the
      row as stale, after the commit is made. The check that should stop a stale row never stops
      it.
      **Evidence.** Live brain, 2026-12-06: commit `a49569e` changed `math-credentials` and did
      not update its row (dated 2026-12-04). `doctor` passed before the commit; the post-commit
      audit warned after it. The same pattern occurred on 2026-12-04 for `stats-161-prep`.
      **Requirement.**
      - [ ] Treat a note (or its scope, when `scope(note)` is a project folder) that has staged
            or unstaged changes in `git status` as changed today. `doctor` then flags the stale
            row before the commit.
      - [ ] Keep the post-commit audit as it is.
      - [ ] Test: an uncommitted edit to a note whose row is older → one `stale` finding; the
            same edit with a row dated today → no finding.
      - [ ] Template code, so it applies to every generated brain: prototype in the golden,
            vendor, rebuild `template/`, full `tools/ci.py`. It rolls out with
            `update_brain.py`.
      **Open point for the build.** On an encrypted brain the vault is git-ignored, so
      `git status` reports no note changes (the #48 shape: an empty list, not an error). Decide
      how the check sees an uncommitted edit there.
      Related: #63 (the dashboard audit), #56 (the dashboard).

## Encrypted brains silently drop every non-`.md` vault file (task #49, backlog, surfaced 2026-08-30)
- [ ] **Turn encryption on and any vault file that is not a Markdown note stops being committed
      at all — not encrypted, not in the clear, just gone from the repo.** Two instances, one
      root cause, and the first is **live in a shipped brain today**.
      **Root cause.** Two mechanisms both enumerate what counts, and neither has a default for
      anything new. `encrypt_vault.IGNORE_BODY` denies `/vault/**` and then re-includes exactly
      one path by name (`!/vault/templates/new-note.md`); `encrypt_vault.content_notes()` globs
      `*.md`. So a file that is neither the named exception nor Markdown is ignored by git *and*
      invisible to the encryptor. It never reaches a commit in any form. The comment above the
      block says "default-deny, so a new file type cannot leak" — which is true, and is only half
      the question. It is airtight about **leaking** and silent about **losing**.
      **Instance A — live now, a regression from #45.** `vault/templates/not-a-note.md` shipped
      2026-08-30 and was never added to the re-include list. On an encrypted brain it is
      git-ignored and absent from `HEAD`. Verified by cloning: the clone's `vault/templates/`
      holds `new-note.md` only. Consequence: an encrypted brain's clone has no `not-a-note`
      template, so the MCP tool `get_note_template("not-a-note")` returns its **fallback string**
      instead of the template — the feature present in the code and absent from the brain. This
      is a one-line fix (`!/vault/templates/not-a-note.md`) and should probably not wait for the
      rest of this task.
      **Instance B — blocks the planned `add_asset` tool.** An `.svg` (or any attachment) beside
      its note under a PARA root behaves the same way: git-ignored by `/vault/**`, skipped by
      `content_notes()`, absent from the clone. A tool that writes the file, commits and pushes
      would report success and push **nothing**. Confirmed by clone: `tile.svg` is not there.
      **Reproduce:** generate a brain, commit an `.svg` under `vault/projects/x/`, run
      `encrypt_vault.py --enable`, commit, then `git clone` it. `git ls-tree -r HEAD -- vault/`
      returns `vault/templates/new-note.md` and nothing else.
      **Why no gate caught it.** Gate 18 (content classification) asks whether every Markdown
      file is either preserved-by-`update_brain` or encrypted. It only walks `*.md`, so an
      attachment is outside its question entirely; and `not-a-note.md` slips through because it
      is `VAULT_OWNED`, hence *not* preserved, hence not in the leaked set. Gate 19 (encrypted
      round-trip) counts blobs against notes and now excludes all of `vault/templates/`, so it
      cannot see a template going missing either. **Both gates are about leaking. Neither asks
      whether anything was lost** — which is the same asymmetry as the comment in the source.
      **Fix directions, not yet chosen.** (a) Extend the re-include list and teach
      `content_notes()` to cover attachments — encrypt an `.svg` like a note, since it is equally
      the user's content and equally revealing (a filename is a tell, which is why blob names are
      HMACs). Keeps the privacy property; needs the round-trip to restore non-`.md` bytes, which
      it already can — the envelope carries the path and the bytes, and neither is
      Markdown-specific. (b) Invert the classification: define **machinery** explicitly and treat
      everything else in the vault as content, so a new file type is encrypted by default rather
      than dropped by default. (b) is the shape that stops this recurring; (a) is smaller.
      **The gate this needs either way:** an assertion that every file under `vault/` is
      accounted for — encrypted, or a named machinery exception — with the same
      "every entry needs a reason" discipline `EXPECTED_UNENCRYPTED` already uses. Today the
      question is only ever asked about `*.md`.
      Surfaced while scoping `add_asset` (write a note plus a sibling `.svg` into
      `projects/algebra/chapter1/`), not by a failure — nothing failed.

## Test corpus (task #16, BUILT 2026-07-09): seed + tear down a large multi-topic note set
- [x] **A devkit testing utility: populate a target brain with a large, realistic note corpus,
      and cleanly remove it (notes + every derived remnant). (task #16; BUILT 2026-07-09.)** For exercising a brain
      at realistic scale — auto-link thresholds, retrieval quality, benchmarking, CI, dogfooding
      — without hand-authoring notes each time. **Separate from #15** (the ablation-benchmark
      corpus); #15 may reuse this corpus if the topic spread suits. Everything here is
      **devkit-side** — the corpus and scripts live in the devkit and are **never emitted** into
      a generated brain.
      - **Source corpus — authored, tracked, NOT emitted.** ~100 realistic Markdown notes under a
        **new non-emitted** dir `tests/seed-corpus/{topic}/` — **10 IT topics × 10 notes** — named
        `seed_{topic}_{short-description}.md` so every test artifact is identifiable by the `seed_`
        prefix. Deliberately **outside** the emitted `seeds/` tree (which `seed_vault` copies into
        every real brain) so it can never pollute a generated brain; add the dir to
        `emit-manifest.toml`'s exclude set and keep the partition + structural-diff green.
        **Topics — 10 deliberately distinct clusters (ones the user has shown interest in):**
        AI / LLMs (condensed: embeddings, semantic search, RAG, prompting) · AI agent harnesses
        (agent orchestration, tool-use loops, subagents, MCP) · Go (golang) · Rust · TypeScript ·
        SQLite / embedded & vector databases · knowledge-management (PARA/Obsidian) · git
        automation & commit telemetry · CI & testing · web-app architecture. Chosen for **topical
        distance** (three separate languages + an AI-vs-agent split + distinct infra topics) so the
        corpus forms real, separable clusters — the earlier draft was too AI-adjacent and would
        collapse into one blob. **Real substance** per note (a few coherent paragraphs) so
        embeddings cluster genuinely.
      - **Install script (`tools/`, copy → commit).** Copies the corpus into a **target brain's**
        `vault/resources/` — the target is a **path argument**, so one tool serves CI, the internal
        `sandbox/`, or an external/real brain — then commits the added notes (the brain's hooks
        embed + hydrate them). Idempotent.
      - **`create_second_brain.py --seed-test-corpus` switch.** Generating a brain with this flag
        *also* copies the 100 notes into the new brain's `vault/resources/` at creation — a one-shot
        "give me a populated test brain."
      - **Teardown script (`tools/`, remove → commit, no remnants).** Removes **all** corpus
        artifacts from a target brain: the `vault/resources/seed_*.md` notes (committed removal),
        their derived `.embed.json` sidecars, and their `data/brain.db` cache rows (`update_cache
        --delete` or re-hydrate) — then commits the removal, leaving the brain byte-clean of the
        corpus. Identify artifacts by the `seed_` prefix (no manifest needed). Idempotent.
      **Built:** corpus committed (`tests/seed-corpus/`, 100 notes, `119f7d6`); `tools/test_corpus.py`
      (install/remove, target-path driven) + `create_second_brain --seed-test-corpus` (`9de9a8c`).
      Verified end-to-end on a throwaway `test`-backend brain: create+seed embeds 100 notes and
      searches; remove leaves **zero remnants** (notes, sidecars, cache rows) and is idempotent; CI
      7/7 green (default `create_second_brain` unchanged). **Cluster check (real Ollama):** real but
      *moderate* topic structure — 69% nearest-neighbour topic purity, intra 0.329 < inter 0.382;
      distinct topics (CI/git/KM/web) cohere strongly, adjacent ones blend (rust↔golang, the two AI
      topics) — a realistic "everything's somewhat related" corpus, good for stressing the auto-link
      thresholds. Crisper separation would need less-adjacent topics or longer/more-anchored notes.

## Test-corpus clustering — improve separation (task #17, DONE 2026-07-09)
- [x] **Regenerated the #16 corpus with longer, more topic-anchored notes to raise topic
      separation, then re-measured.** (task #17) The #16 corpus formed only *moderate* clusters
      (69% nearest-neighbour purity; rust↔golang + the two AI topics blended). Applied **lever #1**:
      rewrote all 100 notes ~3× longer (45→148 words avg), packed with topic-specific vocabulary and
      steered away from generic cross-topic terms (the two adjacent pairs got explicit
      "stay-in-your-own-jargon" guidance). Same 10 topics + `seed_{topic}_{desc}.md` names + the
      install/remove tooling — **only the note bodies changed** (titles + frontmatter byte-untouched;
      `git diff` shows zero changes to `# ` / `tags:` lines). Re-ran the Ollama cohesion check:
      **purity@1 69%→79%, purity@5 55%→75%, separation +0.053→+0.072** (`search_document:`); with
      **lever #2** (nomic's `clustering:` prefix, for the analysis only — the brain keeps
      `search_document:`) **84% / +0.086**. rust jumped 4/10→8–9/10 and the two AI topics 6→8–9.
      The lone laggard (golang, 5/10) is **concept-name collision** across sibling topics
      (`generics`→`typescript_generics`, `interfaces`→`typescript_interfaces`, etc.), semantically
      correct and a floor set by topic design — the ground-truth-label reframe absorbs it. Full
      before/after table + interpretation in [docs/test-corpus-clustering.md](docs/test-corpus-clustering.md).
      Raises the corpus's value for #15/#12/#13. **These are devkit-side seed files, not emitted —
      CI unaffected.**

## Review test-corpus clustering (task #18, DECIDED 2026-07-10)
- [x] **Reviewed the post-#17 cohesion and chose the separation strategy.** (task #18) **Decision:
      grade the corpus *supervised* — the 10 topic folders are ground-truth labels, so #12/#13
      measure how well retrieval/auto-linking recovers the *known* topics; do NOT chase higher
      purity.** Levers #3/#4 (more notes per topic, merging adjacent rust↔golang / AI topics) were
      rejected: they game the purity metric and make the corpus *less* realistic, and the residual
      blend is semantically-correct concept-name collision (a floor set by topic design), not a
      note-quality defect. The moderate, everything-adjacent separation is the honest stress test
      for the auto-linker's `t_max` + mutual-KNN. **Division of labor with #15:** the #16/#17 IT
      corpus carries the *supervised* benchmark + the *adversarial* (everything-adjacent) stress
      test; the #15 topically-diverse corpus (far-apart domains) carries the *unsupervised*
      topic-count / plateau analysis where clean self-sorting matters. Unsupervised separation of the
      *IT* topics (levers #3/#4) is deferred to only-if-a-plateau-demo-on-IT-topics is specifically
      needed. No code — see [docs/test-corpus-clustering.md](docs/test-corpus-clustering.md).

## Benchmarking & feature toggles (backlog): quantify each quality enhancement
Goal: measure the **relative** retrieval/graph-quality payoff of each enhancement by
turning it on/off and benchmarking — an ablation study — so we know which features
actually earn their keep. Both tasks below are exploratory (**may not become a shipped
requirement**); they also produce the material for a future GitHub tutorial.

- [x] **Build a large, topically-diverse benchmark corpus — the unsupervised / calibration
      dataset.** (task #15; the shared dataset prerequisite for the ablation + calibration work.)
      **BUILT 2026-07-10:** 200 notes (10 domains × 20, `tests/bench-corpus/`), a 30-query labeled
      eval set (`tests/bench-corpus/queries.jsonl`, all 10 domains, every reference resolves), and
      corpus-driven `test_corpus.py` (`--corpus bench`) + `create_second_brain --seed-bench-corpus`
      (verified end-to-end on a `test`-backend brain: 200 install → clean remove; default seed corpus
      still installs 100; CI 8/8). **ACCEPTANCE PASSED (real Ollama, 2026-07-10):** purity@1 **98%**
      / @5 96%, separation **+0.136** (intra 0.267 vs inter 0.403 — the confident `t_max ≈ 0.30` the
      IT corpus lacked); every domain 18–20/20 incl. the acting/dancing/music-theory trio (18/19/20);
      retrieval **top-1 27/30, top-5 30/30** (misses are same-domain siblings); `autolink.py` writes
      clean within-cluster graphs at `t_max≈0.30`. Full results in
      [docs/benchmark-corpus.md §5](docs/benchmark-corpus.md). Unblocks #12/#13 and the real-brain
      auto-link `--apply` calibration (below).
      Per the [[task #18]] decision, this is the **complement** to the #16/#17 IT corpus: where the
      IT corpus is deliberately *everything-adjacent* (the supervised + adversarial stress test),
      #15 is deliberately **far-apart domains** so the embedding space has clean, separable
      **cluster structure** — the *unsupervised* topic-count / `t_max`-plateau case, and the first
      corpus on which auto-link `--apply` is actually illuminating. Devkit-side and **never emitted**
      (like #16). Design / subtasks (**decisions locked 2026-07-10**: size 10×20, query set authored
      in #15, generalize `test_corpus.py`):
      - **Topics & size.** ~**10 deliberately distant domains**: cooking, personal finance,
        distributed systems, history, biology, music theory, astronomy, **acting — framed as *how to
        teach acting***, law, **dancing — framed as *how to teach dancing***. Minimal shared
        vocabulary across domains, unlike the IT corpus. **Heads-up:** music-theory / acting /
        dancing are all performing-arts-adjacent — steer each with its own pedagogy/jargon (the #17
        lesson) and watch that group in the cluster check, like rust↔golang in #16. ~**20
        notes/topic (~200 total)**: denser clusters than #16's 10/topic (clustering-doc lever #3) so
        a single-linkage sweep shows a **clear plateau** at the intended topic count.
      - **Note bodies.** Apply the #17 lesson — ~120–150 words each, packed with topic-specific
        vocabulary, steered off generic cross-topic terms. **Committed static files** (not a random
        generator) so embeddings + measurements are byte-repeatable. **Authoring rule (from the
        template review, 2026-07-10):** when a performing-arts note must touch music, describe the
        *performer's physical reaction* — weight, suspension, rebound, attack, syncopation of steps —
        **not** music-theory vocabulary (`metronome`, `staccato`, `legato`, `downbeat`, `phrase`),
        which pulls the dancing cluster toward music-theory. (Caught + fixed in the dancing
        `musicality` template note.)
      - **Layout & tooling (reuse #16).** A new non-emitted dir `tests/bench-corpus/{domain}/` with
        `bench_{domain}_{desc}.md` names (a distinct `bench_` prefix so teardown targets it
        independently of #16's `seed_`). **Generalize `tools/test_corpus.py`** to be corpus-dir +
        prefix driven so one tool installs/removes either corpus into a target brain's
        `vault/resources/` (idempotent, commit-through-hooks). **No manifest change needed** —
        confirmed like `tests/seed-corpus`, the partition check only walks `tests/golden/`, so
        `tests/bench-corpus/` is invisible to CI; committing the notes keeps every gate green.
      - **Labeled query set (the benchmark ground truth).** Author a small committed
        `tests/bench-corpus/queries.jsonl` (or similar) mapping each query → its expected note(s),
        alongside the folder/topic labels ([[ground-truth-labels]]). This is the piece #12 consumes:
        the topic folders give the supervised labels, the query set gives retrieval relevance.
        **(Decided 2026-07-10 — authored here in #15, since #15 *is* the dataset; #12 consumes it.)**
      - **`create_second_brain` flag.** Generalize `--seed-test-corpus` (or add `--seed-bench-corpus`)
        so a brain can be born pre-seeded with this corpus.
      - **Acceptance (real Ollama, opt-in, out of the hermetic CI gate).** (1) Embeds; the §2.3
        single-linkage / union-find sweep shows a **clear plateau** at ~10 topics (the separability
        the IT corpus lacks). (2) `autolink.py --calibrate` reports a **confident global `t_max`** (a
        real distance gap / high separation score) — vs the IT corpus's no-clean-cut. (3) Each
        labeled query ranks its expected note(s) in top-k under threshold. (4) `autolink.py --apply`
        on a seeded brain draws an **illuminating** graph (distinct clusters, sparse cross-topic
        edges) — the first meaningful run of the deferred #8 write path.
      - **Docs.** Author `docs/benchmark-corpus.md` at build time (design + calibration results),
        cross-linked from [docs/auto-linking.md §2.2/§2.3](docs/auto-linking.md) and the
        [test-corpus clustering doc](docs/test-corpus-clustering.md).
      **Unblocks:** #12/#13 (the ablation dataset), #8 final `t_max`/hysteresis calibration **and the
      deferred `autolink.py --apply`** (below), #14 tutorial screenshots. Not started.
  - **Reminder — run the deferred auto-link `--apply` here.** #8's write path is built and
    dry-run-verified, but **deliberately not applied** to any brain: on the ~7 homogeneous real-brain
    notes it draws a near-complete graph (nothing to discriminate) and churns every committed note.
    This diverse corpus is the first place `t_max` calibration (§2.2) then `autolink.py --apply`
    produces an illuminating, sparse cross-topic graph worth committing / viewing in Obsidian's
    graph view.
- [x] **Catalog every second-brain quality-enhancement feature.** (task #13; DONE 2026-07-10.)
      Produced [docs/quality-features.md](docs/quality-features.md): 10 features, each with
      what/why, mechanism, **cost class** (index-time = re-embed on flip vs query-time = free),
      intended `config/features.toml` toggle key, status, and a tutorial-ready before/after —
      grounded in the real code (`note_view.canonical_body`/`content_hash`, `embedder.py` task
      prefixes, `autolink.select_links` top-N∩mutual∩`t_max`). Built: canonical view, task
      prefixes, `content_hash` gate, embedder backend; in progress: auto-linking; planned: hybrid
      FTS5 (#3), chunking (#7); candidates: vector whitening, clustering-embedding, line-count
      guard. Feeds the #12 ablation (the toggles) and the #14 tutorial (the worked examples).
      Original starting set (the catalog completed / corrected it):
      - **Canonical substance view** — embed the body, not metadata; index-time. *(built, #8)*
      - **Nomic task prefixes** — `search_document:`/`search_query:`, asymmetric for search
        & symmetric for linking; index-time (re-embed on flip). *(built, #3)*
      - **Hybrid lexical+vector search** — FTS5/BM25 + Reciprocal Rank Fusion; query-time.
        *(planned, #3)*
      - **Auto-linking `related_auto:`** — vector-KNN graph edges; offline pass, graph
        quality (not retrieval). *(in progress, #8)*
      - **`content_hash` no-op gate** — skip re-embed of unchanged substance; index-time
        efficiency. *(planned, #8)*
      - **Candidates:** long-note / PDF chunking + multi-vector (#7); note-hygiene
        line-count guard. Each entry should be tutorial-ready (a made-up before/after
        example illustrating the enhancement). Local-first, docs-only task.
- [~] **Global feature toggles + ablation benchmark harness.** (task #12)
      **INCREMENT 2 BUILT 2026-07-11 — the index-time ablations + a model-parametrized, memoized
      embedder.** `tools/ablation.py` now runs three sections on the #15 corpus: §1 task prefix
      (query-time, increment 1), §2 canonical view ON/OFF, §3 embedder model swap
      (`nomic-embed-text` vs `mxbai-embed-large`, each with its native retrieval scheme). Each
      index-time config re-embeds; a process-wide `(model, text)` memo dedupes shared passes.
      **Results ([benchmark-corpus §6](docs/benchmark-corpus.md)):** canonical view is
      retrieval-**flat** (Δ negligible — its payoff is graph legibility, not search); the model
      swap is a **wash** on far-apart domains (recall@1 tie; on the IT corpus it *looked* like a win
      but **#22 later showed that ranking flips with query phrasing — no robust winner**); the symmetric
      prefix measurably hurts (recall@1 0.867). **Meta-finding:** #15
      *saturates* the metrics (recall@5 ≈ 1.0) — feature-separation ablations want the adversarial
      IT corpus (#16/#17) or the real brain, so a follow-on is to author a `queries.jsonl` for the
      IT corpus and re-run. **DECISION — Half B deferred:** no built index-time feature is
      *situational* (all are always-on wins or immeasurable here), so a per-brain
      `config/features.toml` toggle for them would be **dead config**; the config surface waits for
      the first genuinely optional feature — #3 hybrid FTS5 (`hybrid_search` on/off) or #7 chunking.
      Devkit-side only (Ollama-gated, out of the hermetic gate); `sys.dont_write_bytecode` keeps the
      harness from dropping a `__pycache__` into the tracked `template/` tree; CI 8/8 green.
      **INCREMENT 1 (2026-07-10) — the harness + metrics engine (`tools/ablation.py`).** Runs the
      #15 corpus + `queries.jsonl` through real Ollama and reports **recall@1/@5, MRR, nDCG@5, mean
      top-1 distance, mean rank-1 margin** per feature config; Ollama-gated (SKIP + exit 0 when
      absent, out of the hermetic CI gate, like `check_semantic_retrieval`). First ablation — the
      **nomic task prefix** (query side, no note re-embed): on this cleanly-separable corpus the
      prefix barely moves *ranking* (both correct schemes recall@1 0.90) but the **symmetric scheme
      measurably hurts** (recall@1 0.867) and the correct `search_query:` gives **tighter distances**
      (0.238 vs 0.263) — separation, not recall, is where prefixes pay, matching the real-brain
      finding. **Follow-ons (rest of #12):** a per-brain `config/features.toml` wiring the toggles
      into the emitted scripts, and the **index-time** ablations that force a re-embed (canonical
      view, embedder/model swap — the [embedding-separation §6](docs/embedding-separation.md)
      comparison, chunking) — matrixed/cached because each re-embeds the corpus. Original spec:
      Make each feature
      in the #13 catalog a **global feature toggle** (config-driven, following
      `embedder.py`'s env-override > `config/…` > default pattern — e.g. a `[features]`
      block or `config/features.toml`), then build an **ablation harness** that runs a
      **labeled eval set** (queries → expected relevant notes) against the brain under each
      toggle configuration and reports IR metrics (recall@k, MRR, nDCG, top-1 distance +
      **margin/separation**) so each feature's contribution is quantified. **Also the vehicle
      for comparing embedding models** (swap the `embedder.py` backend, re-score on the #15
      corpus, pick the winner) — the practical way to pull closely-related IT topics apart, see
      [docs/embedding-separation.md §6](docs/embedding-separation.md).
      **Key design nuance — two toggle classes:** **index-time** toggles (prefixes,
      canonical view, chunking, `content_hash`) change the *stored* vectors, so flipping one
      forces a **full re-embed** of the corpus (expensive — matrix/cache the runs);
      **query-time** toggles (RRF fusion, `k`, link thresholds) flip for free per query. The
      harness must re-embed per index-time config but sweep query-time configs cheaply.
      **Hard dependency — a real dataset.** Meaningful ablation needs a **large, well-designed
      note corpus** + a labeled query set; today's ~7 notes make every metric noise (the same
      "thresholds are meaningless at this scale" caveat as #8). So this task **includes
      authoring a substantial made-but-realistic evaluation corpus** across the PARA roots —
      which **doubles as the GitHub-tutorial material** (each enhancement illustrated with a
      worked example). Opt-in / local-first (needs Ollama + the corpus), **not** in the
      hermetic CI gate; emits nothing that perturbs the byte-exact `test`-backend diff.
      Depends on #13 (the catalog) and benefits from #3/#8 being built so there are real
      toggles to compare.
- [x] **IT-corpus query set + `--corpus` flag — the hard-topic ablation bed (task #22; DONE +
      hardened 2026-07-11).** Built `tests/seed-corpus/queries.jsonl` + a `--corpus {bench,it}` flag
      on `tools/ablation.py`, then hardened the query set to 40 lay-phrased queries (4/topic, each a
      single defensible expected note; per-query diagnosis confirms the misses land on *designed*
      adjacencies — KM/git/sqlite intra-clusters + golang↔rust cross-topic bleeds — not mislabels).
      **The hardening exposed a methodology finding that corrects the first read:** across three
      wordings of the *same* corpus the nomic-vs-mxbai ranking **flips** — mxbai won the concept-named
      set (recall@1 0.833→0.967, +13pp), nomic won a hyper-detailed set (0.975 vs 0.900), and the
      shipped lay-phrased set (recall@1 **0.675**, recall@5 0.975 — real headroom) is a **tie**. So
      the embedder delta is **within query-phrasing variance** at this scale — the earlier "mxbai is
      the biggest separation lever" was a phrasing artifact, **not** a robust win; ranking embedders
      would need a larger/held-out set or the real brain. Stable across all three sets: **symmetric
      prefix hurts, canonical view flat.** Full write-up [benchmark-corpus §6b/§6c](docs/benchmark-corpus.md).
      Devkit-side only, nothing emitted, CI 8/8 green. Completes the #12 follow-on; the hardened set
      is the honest bed for **#3 hybrid FTS5** (these lay/exact-token queries are dense search's blind
      spot).

## Outreach (backlog): a Medium post on creating a second-brain
- [ ] **Write a Medium post: "How to create your own second-brain."** (task #14) A public,
      end-to-end walkthrough of standing up a working brain with the devkit for a general
      developer audience: `create_second_brain.py <path>` → the README install checklist
      (`pip install`, Ollama + `ollama pull nomic-embed-text`, `self_test.py` /
      `doctor.py`) → everyday loop (write a note under a PARA root → commit → the hook
      embeds + hydrates → semantic search) → reaching it from any project via the
      `second-brain` skill (and the Claude Desktop MCP option) → optionally the
      `--remote` git-backed variant. **Respect the hard invariant:** describe the product
      and the public generator only — **zero devkit-internal references** (no
      `ai-project-status`, etc.). Distinct from the GitHub *tutorial* in #12/#13 (which
      illustrates individual quality enhancements with worked examples); the Medium post is
      the "get started from scratch" narrative and can reuse that made-up corpus for
      screenshots. Not a code task — a writing deliverable. Not started.

## Ingestion (backlog): PDF segmentation + embedding
- [ ] **Segment & embed a PDF into the brain.** (task #7) Support ingesting a PDF as a
      searchable source, not just Markdown notes. The hard part: a PDF is long, so it must
      be **segmented into passages** (chunks) and **each chunk embedded** — this breaks the
      brain's core **"one note = one vector"** assumption and forces real design work:
      - **Chunking strategy** — by page / paragraph / fixed token-window with overlap;
        chunk size vs. retrieval quality; keep page/offset for locating the passage.
      - **Multi-vector-per-source schema change** — the cache keys rows on `source_file`
        (PRIMARY KEY, one row/note); PDF chunks need many rows per file, e.g.
        `(source_file, chunk_id)` + the chunk's text/page span. Touches `hydrate_cache.py`,
        `update_cache.py`, `search_vault.py`, and the sidecar format (one `.embed.json`
        holding many chunk vectors). Reconcile with hybrid FTS5 (task #3).
      - **Text extraction dependency** — a PDF parser (`pypdf` / PyMuPDF / `pdfplumber`)
        kept an **isolated optional dependency** (like `requirements-mcp.txt`) so core +
        CI stay lean/stdlib-only.
      - **Storage** — PDFs are binary and can be large: commit the PDF (git, maybe LFS) or
        keep it out and index only? Store extracted text/Markdown alongside? Sidecar holds
        vectors + spans + page refs.
      - **Search UX** — a hit points to the PDF **+ page/offset (+ chunk text)** so the
        user/AI can open the passage; a `get_note`-equivalent for a PDF chunk (MCP/skill).
      - **Document it in the emitted (brain) `README.md`** — a "Add a PDF" section: how to
        ingest a PDF, the optional parser install, where PDFs live, and how chunk hits read
        in search. Ships into every generated brain (the golden README → cleaned template).
      Chunking also helps **long Markdown notes** (the same one-note-one-vector weakness the
      line-count guard hints at), so design it source-type-agnostic. Substantial — will
      likely want its own `docs/` design doc when picked up. Not started.

## Marked-block helper: one splice utility — do BEFORE #8/#9
- [x] **Extract a single reusable "splice a marked block" helper, then reuse it.**
      (task #10; BUILT 2026-07-08) New emitted brain script `scripts/marked_block.py`
      exposes `has_block` / `splice_block` / `remove_block` with **markers passed in as
      arguments** (shares code, not tags). `splice_block` replaces the body in place
      (append if absent) and is **idempotent** — re-splicing an unchanged body returns
      byte-identical text; a lone marker raises `MarkedBlockError` (refuse a malformed
      doc, per the plan). **Proved by refactoring `install_skill.py --nudge` onto it with
      no behavior change:** the install→idempotent→uninstall round-trip was verified
      byte-for-byte against a throwaway HOME, and `splice_block`'s append output
      byte-matches the old inline logic. **Home decided:** an emitted `scripts/` module
      the brain scripts (`install_skill.py`, and #8's auto-linker) import via the
      established `sys.path.insert(parent)` + `from marked_block import …` convention;
      #9's devkit-tool `update_brain.py` will reuse it from `template/scripts/`. Manifest
      `verbatim` 34→35, re-vendored golden (55 files), rebuilt `template/` (40 files),
      **CI green (6/6; structural diff 46/46, 16 emitted scripts compile)**. Unblocks #8 and #9.

## Auto-linking (in progress): vector-derived Obsidian note links
- [~] **Materialize vector neighborhoods as Obsidian-visible links.** (task #8)
      **Foundation landed 2026-07-08 — embed substance, not metadata (§1/§4.1).** New
      emitted verbatim script `scripts/note_view.py` exposes `canonical_body(text)`: body
      only (leading YAML frontmatter stripped), `\n`-normalized, blank lines around the
      fences dropped, one trailing `\n` pinned → byte-identical across machines.
      `embed_staged.sidecar_bytes` now embeds `canonical_body(text)`, so the pre-commit hook
      **and** `embed_vault` (which reuses it) are substance-only — verified a frontmatter
      change no longer moves the vector, so writing `related_auto:` later can't feed back
      into the embedding (the rich-get-richer loop is broken at the source). Committed test
      fixtures regenerated; manifest verbatim 35→36, golden re-vendored (56), template
      rebuilt (41), **CI 6/6 green (structural diff 47/47)**.
      **KNN calibration tool landed 2026-07-08** — `scripts/autolink.py` (emitted verbatim,
      read-only) computes each note's neighbourhood from the vectors in `data/brain.db` (no
      re-embed) reusing the vec0 cosine KNN, with `--k` / `--threshold` preview + a distance
      summary. First run on `~/second-brain` (7 notes) showed the vectors behave well but the
      corpus is **one topical cluster** with no clean gap for a global `t_max` — confirming a
      distance cut alone is insufficient at small scale (top-N + mutual-KNN carry it) and that
      a meaningful threshold needs the larger, diverse corpus from #12/#13. Full findings +
      provisional defaults (`t_max≈0.45`, top-N 3–5, mutual-KNN) in
      [docs/auto-linking.md §2.1](docs/auto-linking.md).
      **Write path landed 2026-07-08** — `autolink.py` gains `select_links` (top-N ∩
      mutual-KNN ∩ `t_max`) and `apply_links` (frontmatter-aware `related_auto:` block via the
      [[marked-block splice helper]]; idempotent; removes its block when empty; never touches
      a hand-set `related:`/inline link — §3 namespace partition), plus a **dry-run diff**
      default and `--apply`. Built + dry-run-verified on `~/second-brain` (mutual-KNN pruned
      `magic-number` from 4 candidates to 1 reciprocal link) but **deliberately not applied**
      — see the [[task #15]] reminder (a near-complete graph on the homogeneous corpus).
      **Obsidian-format acceptance check landed 2026-07-08 (§5)** — `tools/check_autolink_format.py`
      (ci.py gate 4/7): asserts `related_auto:` emits **quoted** wikilinks in a YAML list (the
      only form Obsidian graphs), independently + negative self-test, hermetic (lazy `db`
      import → no sqlite-vec); verified it catches a bare-wikilink regression.
      **`content_hash` no-op gate landed 2026-07-08** — `note_view.content_hash` (SHA-256 of
      the canonical body) is stored in each `.embed.json` **sidecar** and `write_sidecar`
      skips the re-embed when substance + backend are unchanged (`force` bypass for `doctor
      --repair`); so unchanged notes never re-embed and a frontmatter-only `related_auto:`
      edit no longer churns the index. Stored in the sidecar (local gate) not frontmatter —
      frontmatter placement (cross-machine, big-brain A) deferred to dodge the §7 pre-commit
      write-back tension; recorded in [docs/auto-linking.md §4](docs/auto-linking.md). CI 7/7.
      **Remaining work — split into two logically-separate subtasks:**
      - **#8a (Track A) — turn it on.** The engine is built and CI-guarded; the only step left
        is to run `autolink.py --apply` on a real brain and commit the `related_auto:` graph
        edges. **Ready now** — the §2.1 finding is that mutual-KNN carries link quality at small
        scale, so it does *not* wait on the diverse corpus; it delivers the end-user value (a
        self-organising Obsidian graph). Dry-run re-verified 2026-07-20 on `~/second-brain`
        (13 notes → 12 `related_auto:` blocks; `magic-number` correctly pruned to none).
      - **#8b (Track B) — CLOSED 2026-08-03, premise refuted. Will not be built.** It was parked
        behind the #12/#13/#15 diverse corpus on the theory that a distributional `t_max` just
        needed better data. The corpus has existed since 2026-07-10; running it settles the
        question the other way. On 200 notes across 10 domains, embedded on real Ollama, the
        **largest neighbour distance is 0.3848** — under the 0.45 default — so `t_max` never
        binds, and tightening it to 0.20 destroys **60% of the links**, leaves 94 notes isolated,
        and *raises* the cross-domain rate (1.6% → 2.4%). **There is nothing for a deriver to
        derive**, so the deriver half is closed rather than built. The 1.6% cross-domain links
        were also inspected and are all *correct* (acting↔dancing on teaching improvisation;
        law↔personal-finance on property law ↔ estate planning) — the domain label is a corpus
        artifact, not ground truth. **`top-N` is the real lever**: 3→12 moves links 348→1802,
        isolation 25→0, and max node degree with it. The hysteresis half survives but was aimed
        at the wrong quantity — #8a's dissolving edge was a **top-N membership** change, not a
        distance crossing a band, so a band on a non-binding threshold damps nothing. **Closed rather than
        rescoped:** the surviving idea — membership hysteresis on top-N — is a *speculative* fix
        for churn nobody has complained about, on a feature switched on six days ago. Reopen it
        if link churn is actually reported after a few real refresh cycles; that evidence does
        not exist yet, and building against a hypothesis is what put this task in limbo the
        first time. Full sweep tables + caveats in
        [docs/auto-linking.md §2.1b](docs/auto-linking.md).
      Design detail:
- [ ] **(design, unchanged below)** A pass
      computes each note's nearest neighbors (KNN over the vectors already in
      `data/brain.db` — no re-embed to link) and writes them into a **managed frontmatter
      block** `related_auto:` as **quoted wikilinks** (`- "[[note-a]]"`), which Obsidian's
      link-type properties render as real **graph edges** (a **hard requirement** — add a
      build-time check, don't trust the client version; the `outputSchema`/Desktop lesson).
      Two features: (a) auto-linking, (b) **manual-link preservation** — a hand-set link
      (`related:` / inline `[[…]]`) is **never** touched; the auto-pass reads/writes *only*
      its own `related_auto:` block (namespace partition, like `--nudge`'s marked region).
      **Core invariant — embed *substance*, not *metadata about* the content** (author-
      agnostic: AI writes substance too; the discriminator is content vs. bookkeeping, and
      `related_auto:` is metadata *derived from the embedding*). Today `embed_staged.py`
      embeds the **whole file**, so a naive auto-linker would form a **rich-get-richer
      feedback loop** (links → vector drift → stronger links). Fix: embed a **canonical
      substance view** (body only, frontmatter stripped). **`content_hash` no-op gate:** a
      **byte-consistent** crypto hash (SHA-256 — a *change* detector, cross-machine stable,
      the deliberate inverse of the non-reproducible neural vector) of the canonical body,
      stored in frontmatter (committed → travels for [big-brain A](docs/big-brain.md));
      unchanged hash → **skip re-embed**, which kills both the loop and the OQ-3 neural-noise
      churn. Stability rules (threshold + top-N + deterministic order + hysteresis) keep
      committed-note churn down. Composes with #3 (FTS5 lexical neighbors) and #7 (multi-
      vector sources need a neighbor-aggregation rule). Full design in
      [docs/auto-linking.md](docs/auto-linking.md). **Before** Postgres/big-brain Approach B
      (local-first, no new service).

## Glossary (task #19, backlog): a controlled-vocabulary term layer for the brain
- [~] **Give every generated brain a controlled-vocabulary glossary — one atomic note per
      pre-identified term, linked from wherever the term is used.** (task #19) **INCREMENT 1 BUILT
      2026-07-12** — namespace + convention + `glossary_new.py` + docs + SPEC + harness emit into
      every brain (see the Namespace/Embedding-exclusion/New-term/Docs/Contract/Harness subtasks
      below, all done); embedding-exclusion verified free in the golden (embed_vault/hydrate/search
      ignore `glossary/`, zero sidecars, no `doctor` drift); CI 8/8. **Unblocks #20/#21.**
      **INCREMENT 2 BUILT 2026-07-12** — `scripts/glossary_scan.py`, the on-demand body-linker: report
      by default / `--apply` inserts `[[term]]` at the first unlinked occurrence per note, idempotent
      (skips already-linked terms + text inside existing wikilinks), dumb exact-phrase match
      (stemming/aliases/code-fence-skip deferred per §4); verified report→apply→no-op in the golden,
      CI 8/8.
      **INCREMENT 3 BUILT 2026-07-12 — auto-linking (shared engine, three triggers).** Extracted the
      link engine (`link_body`/`link_note_file`) from `glossary_scan.py` so three paths share it:
      (1) `glossary_scan.py --apply` whole-vault on-demand; (2) `glossary_new.py` sweeps *just the new
      term* across the vault after scaffolding it (`--no-relink` to skip) — the automatic path for
      adding a term, synchronous+visible (a commit hook is wrong here: a glossary note is non-PARA so
      its commit skips the embed hook, and a hook editing *other* notes would leave them unstaged);
      (3) opt-in per-commit — new `config/features.toml` `glossary_autolink` (default false, via
      `features.py`) drives `glossary_autolink_staged.py` in the pre-commit hook (before
      `embed_staged.py`), linking known terms in **staged** notes only + re-staging them, so a note
      embeds with its links. Contained (staged-only) is what makes the hook safe where the whole-vault
      sweep stayed on-demand. Verified in the golden (new-term sweep links first occurrence; --no-relink
      skips; hook no-op when off, links+re-stages when on) and no-op in a fresh brain; CI 8/8. Remaining:
      the flashcard/graph tail (mostly free). A curated
      **symbolic-layer** feature (distinct from the vector/semantic layer): the vault's ad-hoc
      concept notes become first-class. A term earns a `vault/glossary/{term}.md` note only when
      **pre-identified** as glossary-worthy (reused / non-obvious); a periodic **scan** links every
      body occurrence of the term to its definition. Definitions are **simple sub-notes** whose
      meaning is carried by *how they are referenced*, not by an embedding — so they are **excluded
      from the vector index**. A **devkit feature** (ships into every brain), built prototype-first
      in the golden. Full design + rationale in [docs/glossary.md](docs/glossary.md). Subtasks:
      - **Namespace — `vault/glossary/` (typed, non-PARA sibling).** A top-level folder beside
        `templates/` (already a non-PARA sibling — the precedent), one note per term, plus a
        `type: glossary` frontmatter marker as the tool-facing key. Advertised as **PARA(G)**. Keeps
        the ~10:1 tiny definition notes out of `resources/` and out of search. Generated brains ship
        the **empty** folder + a `glossary/README.md` explaining the convention — **not** pre-filled
        terms (the vocabulary is the user's to curate).
      - **Embedding-exclusion — the core decision (near-free, verified 2026-07-10).** Glossary notes
        must never enter `data/brain.db` (a keyword-dense definition would otherwise rank too high for
        its own term — stub-pollution). **This falls out for free:** every embed/cache path already
        scopes to `PARA_ROOTS`, and `glossary/` is a non-PARA sibling (like `templates/`) — proven by
        committing seven glossary notes to `~/second-brain` (`update_cache: no PARA-note changes`,
        zero sidecars/vectors). `doctor.py` is also `PARA_ROOTS`-scoped, so it ignores them (the
        feared missing-sidecar false-drift does not happen). Subtask is thus **confirm + document +
        keep `glossary/` out of `PARA_ROOTS`**, not new code. Distinct from
        emission-exclusion (glossary notes *are* emitted into a brain; the term-scan links they
        write into other notes' **bodies** *are* embedded — genuine substance, the deliberate
        opposite of `related_auto:` metadata).
      - **Scan tool — `scripts/glossary_scan.py` (emitted, stdlib).** Report unlinked term
        occurrences by default; `--apply` inserts `[[term]]` inline. On-demand (not a hook — the
        body edit re-embeds the touched note), `--apply`-gated + idempotent (the `install_skill` /
        `doctor` / `autolink` stance). Start dumb (exact-term match); stemming/aliases/code-fence
        skipping are follow-ons only if the dumb pass is noisy.
      - **New-term helper + template — `scripts/glossary_new.py <term>` (emitted, stdlib).**
        Slugify the term → `vault/glossary/<slug>.md`; **dedup-check** the folder and refuse
        (print the existing path) if it already exists; else **scaffold from the flashcard
        template** — frontmatter (`type: glossary` + tags placeholder), `# Title`, the
        `Term ? <definition — fill in>` card, and the `#flashcards/…` deck-tag placeholder — so
        every new card is valid for the *Spaced Repetition* plugin by construction. Print the
        path; never open or overwrite (detect-and-instruct). Ship the shared **term template**
        (embedded or `glossary/_TEMPLATE.md`) so humans and the script scaffold identically. The
        value is for a **human** hand-adding terms (consistency + dedup + plugin-valid structure);
        an AI just follows the template.
      - **Docs — DUAL README subtask (explicit), and PARA → PARA(G).** Document the glossary in
        **both** READMEs, and in both switch **PARA → PARA(G)**: spell out the letters
        (**P**rojects, **A**reas, **R**esources, **A**rchive, **G**lossary) and state that the **G**
        is a *slight modification* of the standard PARA method — an orthogonal note-*type* sibling
        (the `templates/` precedent), **not** a fifth actionability bucket. (1) The **devkit
        `README.md`** — the feature for a devkit developer (where it lives, the embed-exclusion, the
        build loop). (2) The **generated brain `README.md`** (via the golden → cleaned template, per
        the managed-block flow) — the convention for a brain *user*: how to add a glossary term, the
        `glossary_scan.py` command, and that glossary notes are not semantically searchable by
        design. Wherever either README lists the PARA roots today, update the wording to PARA(G) with
        the G defined. (No devkit `CLAUDE.md` pointer — devkit development does not need the glossary
        spec location; this task carries the reference, keeping the always-loaded index lean.)
      - **Contract in the product spec.** Specify `type: glossary`, the folder, embed-exclusion, and
        scan behavior in `../second-brain-test/SPEC.md` (per the no-duplicate-product-contracts rule)
        — prototype-first in the golden.
      - **Harness / plumbing.** Add the new emitted files (`glossary/README.md`, `glossary_scan.py`)
        to `emit-manifest.toml`, re-vendor `tests/golden/`, rebuild `template/`, keep the structural
        diff + partition green; the emitted-scripts-compile gate covers the scanner. Optional opt-in
        semantic check that a glossary note is absent from the index (out of the hermetic gate, like
        the Ollama checks).
      - **Downstream (the remaining tail — docs-only, no code).** Both features already *work*; the
        consistent term-title/definition-body shape is what buys them. All that is missing is telling
        the user they exist, in `glossary/README.md`. **Each must be manually exercised in real
        Obsidian before it is written up — neither is reachable from `tools/ci.py`, so a hand-test is
        the only evidence there is. Do not document either as working on inspection alone.**
        - [ ] **Flashcards.** Document that the term shape (`Term ? <definition>` + a
              `#flashcards/…` deck tag) is drop-in for the community *Spaced Repetition* plugin.
              - [ ] **Manual test (acceptance):** in a real vault, install the *Spaced Repetition*
                    plugin, point it at the deck tag, and confirm a real glossary term **renders as a
                    card and can be reviewed** (front = term, back = definition). Record the plugin
                    version tested and any setting the user must change from the default. If the shape
                    needs a tweak to be picked up, that tweak is part of this subtask — fix the term
                    scaffold in `glossary_new.py`, don't paper over it in the README.
        - [ ] **Graph colour.** Document the native Obsidian graph-view colour group that makes
              glossary terms visually distinct from PARA notes (no plugin needed).
              - [x] **Query settled 2026-07-20 — `tag:#glossary`, decided from the repo.** The docs
                    disagreed (`path:glossary/` vs `tag:#glossary`) and this was filed as needing a
                    human at a graph view, but only half of it did. The folder query is wrong on two
                    counts, both checkable without Obsidian: it also matches
                    `vault/glossary/README.md` (documentation, not a term — violating the "*only*
                    glossary notes" bar), and `path:` is relative to the vault root, so it breaks
                    depending on where the user opens the vault. Every term carries
                    `tags: [glossary]` from `glossary_new.py`. The folder alternative is no longer
                    mentioned in any doc.
              - [ ] **Manual test (acceptance):** add the colour group in Obsidian's graph view and
                    confirm glossary notes — and *only* glossary notes — pick up the colour. Now a
                    yes/no confirmation that Obsidian's colour group accepts `tag:#glossary`, not a
                    comparison of two candidates.
        A per-term-colouring plugin is last, if ever. Sequence: convention → embed-exclusion →
        scanner → flashcards → graph colour. Not started.

## README managed block (task #9, BUILT 2026-07-09): a devkit-owned region in a user-editable README
- [x] **Made the brain `README.md` a hybrid — devkit-owned block + user-owned space.**
      (task #9) Before, the brain README was **fully devkit-owned**: `update_brain.py` re-emitted
      it from `template/` **wholesale**, so any user edit was **silently clobbered** on upgrade —
      and the front-page doc of a repo the user owns had **no place for them at all** (surfaced
      2026-07-07 dogfooding). **Built:** the golden/template README now wraps its body in inert
      HTML-comment markers (`<!-- BEGIN generated by second-brain-devkit: … -->` / `END`), ASCII so
      the `update_brain` constants match byte-for-byte; the user writes **above/below**, the devkit
      owns **between**. **Create and update unify** — the template ships the markers with empty user
      regions (create is a plain copy); `update_brain` now **splices** the fresh devkit body between
      the *existing* file's markers via the [[task #10]] `marked_block` helper (imported from
      `template/scripts`, `sys.dont_write_bytecode` so no `__pycache__` leaks into the tracked
      tree), preserving the user's preamble/appendix byte-for-byte and reporting the README
      NEW/CHANGED/SKIP in the dry-run. **Opt-out / safety:** no markers → SKIP (full user
      ownership); one marker only or duplicate markers → SKIP + warn (never guess a boundary).
      Markers are inert comments (invisible in Markdown/Obsidian); the blockquote-swap `clean_readme`
      transform, structural-diff, and self-test are all unaffected (markers sit outside the swapped
      text). **Hermetic CI gate 8/8** (`tools/check_readme_block.py`): create → user preamble/appendix
      + stale body → `update_brain --apply` → assert user space preserved, block regenerated to match
      `template/README.md`, idempotent, and the no-marker/half-marker SKIP cases — git + stdlib, no
      Ollama/mcp. Same **managed-block** primitive as `--nudge`, the `ai-project-status` block, and
      the auto-link `related_auto:` block (task #8). Full design in
      [docs/readme-managed-block.md](docs/readme-managed-block.md). Local-first; **before**
      Postgres/Approach B. Closes the #10→#8→#9 thread.

## Project rename (backlog): second-brain-devkit → create-second-brain
- [ ] **Rename the project `second-brain-devkit/` → `create-second-brain/`.** (task #11)
      Aligns the repo name with its primary end-user entry point (`create_second_brain.py`) —
      what a user actually runs to make a brain. Touches **four layers**, in order:
      - **Emitted provenance (the risky part — do prototype-first).** `template/README.md`,
        `template/CLAUDE.md`, and `template/tests/README.md` embed a devkit back-reference
        that ships into **every generated brain** and links to the GitHub URL
        (`github.com/cornjacket/second-brain-devkit`). A stale name/URL here breaks the
        provenance link in every brain. Change it through the normal loop — prototype in the
        golden (`../second-brain-test`), `vendor_golden.py`, rebuild `template/`, `ci.py`
        green — **not** by hand-editing `template/`. Re-vendor updates `tests/golden/` too.
      - **GitHub repo + remote.** Rename the repo on GitHub, update `origin`
        (`git remote set-url origin …`). GitHub auto-redirects the old URL, but update the
        emitted links so new brains point at the canonical name. (Keep the SSH-push note in
        mind — see [[push-workflow-files-over-ssh]] — for any `.github/workflows/` edits.)
      - **Devkit-internal references (~17 files).** PLAN.md, SPEC.md, open-questions.md,
        docs/, and `tools/` (`build_template.py`, `check_remote_sync.py`, `ci.py`,
        `create_second_brain.py`, `update_brain.py`) mention the name in prose/paths.
      - **Local dir + ai-project-status tracking.** Rename the working directory; update the
        meta-repo's tracked-repo config so `summary.md`/`daily-plan-summary.md` keep
        aggregating this repo under the new name (this repo is *tracked by* ai-project-status,
        but that must never leak into a brain — the forbidden-ref invariant still holds).
      Best done as an isolated, mechanical commit (no behavior change); low risk but wide
      blast radius, so gate on `ci.py` green + a grep for the old name afterward. Not started.

## Milestone G4 — Lifecycle
- [x] **`tools/update_brain.py` — non-destructive upgrade of an existing populated
      brain (surfaced 2026-07-03; BUILT 2026-07-06).** The devkit can only *generate* —
      `create_second_brain.py` refuses a non-empty target — so before this, every devkit
      improvement (WAL, `doctor.py`, `--nudge`, the **MCP server**) reached an existing
      brain only via delete + regenerate. `update_brain.py`:
      - re-emits **tooling** from the tracked `template/` tree (`scripts/`, `skill/`,
        `.githooks/`, `requirements*.txt`, `tests/`, `seeds/`, `README.md`) — walks
        the template so new files (`mcp_server.py`, `requirements-mcp.txt`) are picked
        up automatically, no per-feature edits;
      - **never touches** user territory — `vault/`, `data/`, `config/`, `CLAUDE.md`,
        `GEMINI.md` (a PRESERVE list) — nor git history;
      - **dry-run by default** (reports NEW / CHANGED / preserved); `--apply` writes
        the files and records **one revertable commit** (`--no-verify`, stamped with
        the devkit SHA), refusing a dirty tree so the update lands isolated;
      - guards: refuses a non-brain target and the devkit itself.
      Verified end-to-end: on a simulated outdated+personalized brain it added the MCP
      files (NEW), restored a tampered `db.py` (CHANGED), and **preserved** the vault
      note, customized `config/embedder.toml`, and personal `CLAUDE.md`; plus the
      already-up-to-date, dirty-tree, and non-brain guard paths. **MVP limits:** additive
      (won't delete a file the devkit dropped) and can't distinguish a user-edited
      tooling file from an old version (both are git-revertable; dirty-tree guard +
      dry-run preview cover it).
      Interim until it exists: if the brain is disposable, delete + regenerate (done
      for `~/second-brain` on 2026-07-04 to pick up the MCP server + layer-2 hydrate);
      a *populated* brain still has no safe path.
- [ ] Promote the canonical product spec into the devkit (`SPEC.md` §4 lifecycle).
      The golden keeps its `SPEC.md` as the build-time reference until then
      ([OQ-4](open-questions.md#oq-4)); this promotion happens at mothball, when the
      golden's `SPEC.md` is removed and the devkit becomes its sole home.
- [ ] Mothball `second-brain-test` once generation + harness are trustworthy
- [x] Resolve OQ-1 long-term (golden storage → Option A, tracked files in devkit)
      — **done** via the CI milestone: the golden is vendored at `tests/golden/`
      and the harness reads it there. `open-questions.md`

## Roadmap: big-brain — a shared brain (two approaches)
A **shared** brain (many people/clients), not a replacement for the local-first single
-user brain — details to be hashed out. Full design in [docs/big-brain.md](docs/big-brain.md).
Surfaced a real gap in the **current** design: the brain has **no sync layer at all**
(`create_second_brain.py` inits a local repo with no remote; hooks never pull/push) — fine for one
machine, but multi-machine/multi-user would silently drift.
- [ ] **Approach A — shared git remote (distributed, keeps local-first) — start here.**
      Vault in a shared git remote; every user runs the same local-first brain and syncs
      by git: *pull → post-pull reaction* before reading, *commit → pull --rebase → push*
      after writing; the derived cache stays per-user/git-ignored. **Post-pull reaction
      (essential):** any pulled/changed note must (re-)embed + hydrate — natural home is a
      `post-merge` hook mirroring `post-commit`, or new notes stay unsearchable.
      **Merge conflicts need a human/AI in the loop** (two users, same note) — the `sync`
      helper must surface, not auto-resolve. **Don't commit embeddings** — they're not
      byte-reproducible across machines (the reason sidecars are git-ignored + CI uses
      `test`), so committing → merge churn; each peer re-embeds changed notes locally then
      hydrates ([OQ-3](open-questions.md)). No new services; also fixes the
      single-user-multi-machine gap.
- [ ] **Approach B — deployed, centralized (Postgres + S3 + Lambda).** Only when clients
      **can't run locally** (claude.ai-web, no-install) or you need one central store.
      Brain logic on **Lambda**, notes in **S3**, vector index in **Postgres/`pgvector`**
      (MVCC → real concurrent writers, **retiring the SQLite-only
      [OQ-5](open-questions.md#oq-5) WAL/hydrate/`flock` layering** for this variant),
      embeddings via a cloud API, reached over HTTP / remote MCP (the hosted variant
      [mcp-server.md §2](docs/mcp-server.md) deferred). Requires abstracting three seams —
      **store** (git→S3), **cache** (sqlite-vec→pgvector), **embedder** (→cloud) — via the
      `embedder.py` pattern. Bigger lift.
      Both reuse the `add_note` write design (G6 / task #5). **Local-first must not be
      eroded to enable either.** Not started.
