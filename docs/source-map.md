# Source map — what every file is for

A one-line purpose for each source file, grouped by role. Two families: the **emitted
brain** (what every generated brain ships) and the **devkit** (the generator +
validation, never emitted).

- *Complements, doesn't replace, [`emit-manifest.toml`](../emit-manifest.toml)* — the
  manifest is the source of truth for **how** each file is emitted
  (`verbatim`/`cleaned`/`generated`/`exclude`); this doc says **what** it does. If a
  file is added/removed, update both (the partition check enforces the manifest side).
- Each script also carries a module docstring with the fuller story.

---

## A. The emitted brain (`scripts/`, `skill/`, hooks, config)

Everything a generated brain owns and runs. Lives in the golden at
`../second-brain-test/`, vendored to `tests/golden/`, emitted via `template/`.

### Embedding & cache pipeline (`scripts/`)
| File | Purpose |
|---|---|
| `embedder.py` | Embedding backends (`test` / `ollama`); resolves the active backend (env var > `config/embedder.toml` > `test`) and exposes `embed(text)→vector` + `EMBED_DIM`. The same-model choke point. |
| `db.py` | Opens SQLite with the `sqlite-vec` extension loaded (stdlib `sqlite3`, else `apsw` fallback); applies `WAL` + `busy_timeout` PRAGMAs (OQ-5 layer 1). |
| `note_view.py` | The **canonical substance view** — the single projection every consumer embeds, hashes, and lexically indexes. Drops frontmatter, rewrites `[[wikilinks]]` to surface text, cuts **no-embed blocks** (#39), pins byte-level details so the view is machine-identical. `content_hash` fingerprints that same view, which is what lets the pipeline skip a cosmetic re-embed. Also `estimate_tokens` — the embed budget is tokens, not lines. |
| `marked_block.py` | Shared begin/end marked-block logic over arbitrary markers (`related_auto:`, the README region, the global-memory nudge, no-embed). **Write** side (`splice_block`/`remove_block`) raises on a half-marked document; **read** side (`remove_all_blocks`/`unpaired_markers`) is total, so a projection never throws on the malformed input it describes. |
| `embed_staged.py` | Pre-commit helper — (re)generate `.embed.json` sidecars for **staged** PARA notes. Also prints the two **advisory** embed-input warnings (unpaired no-embed marker; canonical view near the context budget) — never blocking, since a hook that refuses a note is a note the user cannot save. |
| `embed_vault.py` | Bulk-embed **every** PARA note in the vault, refreshing sidecars. |
| `hydrate_cache.py` | Full rebuild of `data/brain.db` from all sidecars, in one **in-place** transaction (OQ-5 layer 2). |
| `update_cache.py` | Incremental cache updates, one note at a time (`--upsert`/`--delete`/`--from-commit`) — no teardown. Driven by the post-commit hook. |
| `search_vault.py` | Semantic search over the vec0 cache; exposes the reusable `search()` (shared by CLI, skill, MCP) plus a CLI. |

### AI interface (reach the brain from elsewhere)
| File | Purpose |
|---|---|
| `skill/second-brain/SKILL.md` | Skill manifest — its `name`+`description` drive proactive "consult before designing" use in Claude Code / Gemini CLI. |
| `skill/second-brain/query.py` | Skill entry point — resolves the brain root through the install symlink, ensures the cache, forwards to `search_vault`, prints **absolute** note paths. |
| `scripts/mcp_server.py` | MCP **stdio** server for **Claude Desktop** — search/fetch/browse/glossary/**tags**, plus two writers — `add_note` and `add_glossary_term` — which **commit + push** (the commit is what embeds; add_glossary_term also link-cascades across the vault). See [mcp-server.md](mcp-server.md). |
| `scripts/install_skill.py` | Install/uninstall the skill (symlink) for Claude/Gemini; `--global`/`--project`, `--nudge`, `--apply`-gated. |

### Health, setup & housekeeping
| File | Purpose |
|---|---|
| `dashboard_audit.py` | Dashboard drift audit (#63) — a row whose project changed after its *Last touched* date, a project with open items and no row, a row for an archived project. Run by `doctor.py` (every finding) and by the post-commit hook (`--from-commit HEAD`, only what that commit touched). Reports only; never writes the dashboard. |
| `doctor.py` | "Is this brain ready?" preflight — deps, Ollama reachability/model, full vault↔sidecar↔db consistency **including stale-embedding detection** (a vector whose `content_hash` predates the note's current canonical view — #30), with `--repair`. Also reports dashboard drift (#63, via `dashboard_audit.py`) and counts waiting inbox messages (#64). |
| `self_test.py` | Deterministic **structural** self-test (`test` backend, byte-exact fixtures) — a CI gate. |
| `check_line_count.py` | Markdown line-count guard (pre-commit warning). |
| `seed_vault.py` | Seed/reset the PARA vault from the canonical `seeds/` (the generation post-step). |
| `register.py` | Register a project repo with this brain. |

### Desktop e2e (`desktop-e2e/`) — emitted, human-driven (tasks #33/#34/#35)
Ships in every brain so a user can confirm their **Claude Desktop** connection reads/writes/searches
this brain. A human pastes the prompts; scripts assert the deterministic side effects. Not a CI gate.
| File | Purpose |
|---|---|
| `desktop-e2e/README.md` | The human protocol — run on a disposable branch, paste prompts in order, run the verifiers. |
| `desktop-e2e/setup.sh` / `teardown.sh` | Isolate a write-scenario run on a throwaway git branch (#34) and restore the brain **byte-identical** (drop orphan sidecars + rebuild the index via `doctor --repair`, then assert HEAD/clean/doctor-green). Self-target the brain they ship in. |
| `desktop-e2e/prompts/NN-*.md` | 5 pasteable scenarios (add_note, near-miss tag, glossary, path-traversal refusal, search). |
| `desktop-e2e/verify/verify_*.py`, `run_all.py`, `_lib.py` | Side-effect verifiers (`--brain` defaults to the enclosing brain); import the brain's own stdlib modules, so no third-party deps. |
| `desktop-e2e/pure-client/` (#36) | Pure black-box cross-session test — **no** verifier scripts. `README.md` + `ingest-01..03` + `query-01..04`: seed canary values in one Desktop chat, delete it, retrieve in a fresh chat (human reads the reply). Each query targets its seed's substrate (search / glossary lookup / tag list) + a never-seeded negative control. |

### Hooks, config, deps
| File | Purpose |
|---|---|
| `.githooks/pre-commit` | Embed staged notes (`embed_staged`) + run the line-count guard. |
| `.githooks/post-commit` | Refresh the cache after a commit (`update_cache --from-commit HEAD`). |
| `config/embedder.toml` | Per-brain default backend (`ollama` in a generated brain; `test` in the golden). |
| `requirements.txt` | Core deps — `sqlite-vec`, `apsw`. |
| `requirements-mcp.txt` | Optional MCP SDK (`mcp`), isolated so core + CI stay lean. |

---

## B. The devkit (generator + validation — never emitted)

Lives only here, under `tools/`. Never copied into a brain.

### Generator
| File | Purpose |
|---|---|
| `tools/generate.py` | The generator **core** — `generate(target, params)` copies `template/` → target + runs the `seed_vault` post-step. The pure function both modes call. |
| `tools/create_second_brain.py` | **Mode B** (production) — generate a real brain you own: `generate` + `git init` + first commit. The end-user entry point. |
| `tools/update_brain.py` | **Lifecycle (G4)** — non-destructively upgrade an existing brain's tooling from `template/` (dry-run; `--apply` commits). Preserves `vault/`/`data/`/`config/` + history, and the user's space outside the `README.md`/`CLAUDE.md` managed markers, which it **splices** rather than clobbers (#9, #40). `--adopt` brings either file, when marker-less, under management — keeping the old file verbatim below the block. Writes exactly one file inside the vault — `vault/templates/new-note.md` (`VAULT_OWNED`), devkit-owned but located there for Obsidian's Templates plugin, and the carrier of the gate-9 note gate. |
| `tools/run_sandbox.py` | **Mode A** harness — wipe `sandbox/scratch/`, regenerate, and run the gates. |

### Template / golden machinery
| File | Purpose |
|---|---|
| `tools/vendor_golden.py` | Snapshot the live golden's tracked files into `tests/golden/` (a dev-machine step; CI never runs it). |
| `tools/build_template.py` | Build `template/` from `tests/golden/` + `emit-manifest.toml` (verbatim copy + clean the `cleaned` files). |
| `emit-manifest.toml` | Source of truth for the emitted file set + its classification (partition-enforced). |

### Validation guards (all run by `ci.py`)
| File | Purpose |
|---|---|
| `tools/ci.py` | The full acceptance gate (30 gates, fail-fast) — one entry point for local **≡** CI; the `STEPS` list is the authoritative order. Two run-wide rules (task #68): `OLLAMA_HOST` points at an unreachable address on every run, so a gate that reaches a real Ollama fails locally as it would in CI; and with `CI=true` a step 0 requires every package in `template/requirements*.txt`, and a gate that skips for a missing package fails. |
| `tools/check_manifest_partition.py` | Verify `emit-manifest.toml` partitions the golden's tracked files exactly. |
| `tools/check_no_forbidden_refs.py` | Grep the emitted tree against the denylist (`ai-project-status`) — zero hits. |
| `tools/check_structural_diff.py` | The Mode-A acceptance oracle — generated tree **==** golden, byte-for-byte. |
| `tools/check_semantic_retrieval.py` | Opt-in Ollama retrieval-quality check (SKIP + exit 0 when Ollama absent). |
| `tools/check_config_matrix.py` | **Gate 10** — exercises every `config/features.toml` toggle **off its default** (n+1 runs, not 2^n), because #28 shipped through a green suite whose only file-modifying hook was off by default. **Derives the toggle space from `features.toml`, so a new toggle with no coverage FAILS the build.** Names its uncovered gaps (toggle interactions, the `ollama` backend) rather than implying coverage. |
| `tools/check_hang_safety.py` | **Gate 12** — nothing the server does can hang forever (#24): the emitted embedder's HTTP call is timeout-bounded (tested **behaviorally** against a local wedged socket, no external network), and `_git` spawns non-interactively (DEVNULL stdin, ssh BatchMode, git-prompt off) with a caught timeout (static). The gate bounds its *own* wait, so it fails rather than hangs. |
| `tools/check_doctor_stale.py` | **Gate 11** — `doctor.py` must detect a stale embedding (a sidecar whose vector predates the note's current canonical view — #30) and `--repair` must clear it, while a clean brain reports none. Guards the silent-staleness the #26 view change would otherwise leave in every upgraded brain. |
| `tools/check_claude_block.py` | **Gate 16** — an *upgraded* brain must receive documentation updates, not just code (#40). Drives the paths a from-scratch check cannot reach: splice preserves user space, is idempotent, a marker-less `CLAUDE.md` **or README** is **named** (never silently skipped, and the run does not sign off "already up to date"), `--adopt` loses not a byte and leaves the brain genuinely managed, half-marked is refused, and the note template that would break gate 9 after an upgrade is refreshed while every real note beside it stays untouched. |
| `tools/check_inbox.py` | **Gate 28** — the inbox (#64) is seeded into a fresh brain, delivered to one that lacks it, never overwritten (a waiting message survives `update_brain --apply`), unembeddable, named as read-first in the emitted `CLAUDE.md`, and counted by `doctor.py` (empty seed, one message). Runs the vendored `test_inbox.py`. |
| `tools/check_encrypted_upgrade.py` | **Gate 27** — upgrading an *encrypted* brain must keep its vault git-ignored (#62): ages a brain to the pre-#62 ignore block, runs `update_brain --apply`, and asserts the block survives with the current body, the vault stays untracked, only `MACHINERY` is tracked, `doctor.py` reports no PLAINTEXT, and a plaintext brain grows no block. |
| `tools/check_embed_excluded.py` | **Gate 15** — the emitted no-embed block (#39) must be cut from the embed input **and** from the content hash. Same view or the two disagree: a redrawn diagram would re-embed the note *and* read stale forever. Also pins the **unmarked** path against a literal digest, since drift there restamps every hash in every existing brain. |
| `tools/check_note_gate.py` | **Gate 9** — the "what earns a note" editorial gate must be identical in `CLAUDE.md` (the in-repo agent's always-loaded copy) and `seeds/templates/new-note.md` (the only copy Claude Desktop can reach, via `get_note_template()`). Deliberate duplication, disjoint audiences; `--sync` rewrites the mirror from the canonical. |
| `tools/check_status_files.py` | **Gate 31** — the inbox and dashboard rules (#71) must be identical in `CLAUDE.md` (between the `status-file:<name>` markers) and `scripts/mcp_server.py` (`_INBOX_RULE` / `_DASHBOARD_RULE`), which `second_brain_overview` serves to Claude Desktop. Reads the server with `ast`, so it needs no `mcp`. Runs a negative control: a one-sided `CLAUDE.md` edit must fail. `--sync` rewrites the server copies. |
| `tools/check_mcp_server.py` | Opt-in behavioral MCP check — drives the emitted stdio server (test backend); asserts the **nine-tool** surface, **no `outputSchema`**, search + glossary tools, the #21 negative suite (traversal refusals, substrate disjointness, glossary embedding-free — against a brain whose vector cache is poisoned), the #5 write path (add_note commits + pushes to a bare remote, is searchable at once, cannot escape the vault via the title, never sweeps a user's staged work into its commit, and leaves a clean index under `glossary_autolink=true` — #28), and the #25 glossary write path (add_glossary_term defines + link-cascades + commits + pushes, term note not embedded, duplicate/alias-collision refused, excluded from search), and the #27 list tools (match filter; an **honest cap** that announces truncation — a silent cap fails the tier; `list_tags` surfaces the vocabulary sorted by count). SKIP when `mcp` absent. |

---

## Where the design lives (docs/)
| Doc | Covers |
|---|---|
| [`SPEC.md`](../SPEC.md) | System & generator spec (workflow, roles, lifecycle, validation loop). |
| [`mcp-server.md`](mcp-server.md) | MCP server design, verify recipe (§10), Claude Desktop `outputSchema` gotcha (§11). |
| [`retrieval-quality.md`](retrieval-quality.md) | Planned hybrid FTS5 search + nomic embedding prefixes. |
| [`claude-desktop-workflow.md`](claude-desktop-workflow.md) | End-to-end Claude Desktop walk-thru. |
| [`desktop-e2e.md`](desktop-e2e.md) | Desktop e2e suite design (#33) — assert side effects, not prose; now emitted (#35). |
| [`desktop-e2e-disposable-branch.md`](desktop-e2e-disposable-branch.md) | Run the suite against a real brain on a throwaway branch (#34), byte-identical restore. |
| [`remote-backed-brains.md`](remote-backed-brains.md) | Task — connect a new brain to a git remote at creation (`--remote`). |
| [`big-brain.md`](big-brain.md) | Roadmap — shared brain (git-remote sync, or Postgres/S3/Lambda). |
| **this file** | What every source file is for. |
