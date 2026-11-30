#!/usr/bin/env python3
"""The full devkit acceptance gate — one entry point for local **and** CI.

``.github/workflows/ci.yml`` runs exactly this, so a green ``python3 tools/ci.py``
locally predicts a green CI run (local ≡ CI). Everything here is self-contained:
it uses only the in-repo vendored golden (``tests/golden/``, OQ-1 Option A) and the
deterministic ``test`` embedder, so it needs no external golden, no Ollama and no
network at test time — just Python 3.11+ with the brain's ``template/requirements*.txt``
installed (CI installs them at setup). Locally, a gate whose optional dep is absent prints
SKIP and passes. With ``CI=true`` (GitHub Actions sets it) a skip **fails**: a preflight
step 0 requires every package in the requirements files, and any gate output that reports a
dependency skip turns that gate red (task #68). On every run, local or CI, ``OLLAMA_HOST``
points at an unreachable address, so a gate that reaches a real Ollama fails on a dev
machine exactly as it would in CI, which has none (task #68).

Gate (fail-fast on any red):
  1. **Manifest partition** — emit-manifest.toml partitions the vendored golden.
  2. **Template in sync** — rebuild ``template/`` from the golden and assert the
     committed tree is byte-identical (catches a stale template after a golden
     change). Mutates ``template/`` in place; a clean rebuild leaves it unchanged.
  3. **Emitted scripts compile** — syntax-check every ``.py`` a brain ships (the
     post-clean ``template/`` tree). Byte-diffing proves a file was *copied*, not that
     it *parses*; several emitted scripts (``mcp_server.py``, ``doctor.py``, …) are
     never executed in CI and ``mcp_server.py`` can't even be imported (its optional
     ``mcp`` dep is absent), so a ``SyntaxError`` would otherwise ship green. Pure
     ``compile()`` — no import, no bytecode written, stays stdlib-only.
  4. **Autolink format** — assert ``autolink.py`` emits ``related_auto:`` as *quoted*
     wikilinks in a YAML list (the only form Obsidian graphs; a bare ``[[x]]`` ships
     green but is silently un-graphed — the ``outputSchema`` lesson). Imports the emitted
     ``apply_links`` (db import is lazy → no sqlite-vec); asserts the format independently
     with a negative self-test (``tools/check_autolink_format.py``). Hermetic.
  5. **Mode-A harness** — wipe-regenerate ``sandbox/scratch/`` + guard + in-scaffold
     self-test + structural diff vs the golden (``tools/run_sandbox.py``).
  6. **Mode-B smoke** — ``create_second_brain.py`` into a throwaway temp path, then the same
     structural-diff oracle on it (proves production output ≡ the validated Mode-A
     output).
  7. **Remote-sync** — ``create_second_brain.py --remote`` connect → push → clone-as-peer
     against a local **bare** repo (``file://``). Hermetic (git + stdlib, no network
     or credentials), unlike the Ollama/``mcp`` behavioral checks, so it belongs in
     the gate (``tools/check_remote_sync.py``).
  8. **README managed block** — create a brain, add a user preamble/appendix, let the
     managed body go stale, then ``update_brain --apply`` and assert it **splices**:
     user space preserved, the devkit block regenerated to match ``template/README.md``,
     idempotent, and a marker-less/half-marked README left untouched
     (``tools/check_readme_block.py``). Hermetic (git + stdlib).

    python3 tools/ci.py

This is a devkit tool; it is never emitted into a brain.
"""
from __future__ import annotations

import importlib
import importlib.metadata
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS = REPO_ROOT / "tools"
TEMPLATE = REPO_ROOT / "template"  # the post-clean emitted scaffold
PY = sys.executable

# A self-contained git identity so create_second_brain's first commit works even in a bare
# CI runner with no global git config. Only set if the environment lacks one.
GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "devkit-ci",
    "GIT_AUTHOR_EMAIL": "ci@second-brain-devkit.local",
    "GIT_COMMITTER_NAME": "devkit-ci",
    "GIT_COMMITTER_EMAIL": "ci@second-brain-devkit.local",
}


# In CI a skip is a failure (task #68). Locally a gate whose optional package is absent prints a
# SKIP and passes — a convenience for a dev machine without, say, `cryptography`. In CI the same
# skip is a green gate that ran nothing, which is how gates 11-29 went unexercised for four
# months. GitHub Actions sets CI=true; set it yourself to reproduce CI's rule locally.
IN_CI = os.environ.get("CI", "").strip().lower() in {"true", "1", "yes"}

# No gate may reach a real embedder (task #68). CI has no Ollama, so a gate that quietly talks to
# one passes on a dev machine and fails in CI — gate 23 did exactly that. For the whole run,
# OLLAMA_HOST (the only embedder endpoint a brain reads: scripts/embedder.py and scripts/doctor.py)
# points at the discard port, where a connection is refused at once. Every gate inherits it, so a
# gate that forgets SECOND_BRAIN_EMBEDDER=test fails locally too. A gate that needs its own
# endpoint (gate 12's wedged Ollama) still sets one explicitly and wins.
UNREACHABLE_OLLAMA = "http://127.0.0.1:9"

# Every way a gate reports "my optional package is absent". Matched per line of a gate's output.
# Anchored and specific on purpose: "(SKIP, unchanged ...)" in gate 8 is a behaviour under test,
# not a dependency skip, and must not match.
SKIP_MARKERS = re.compile(
    r"^SKIP "                                             # check_mcp_server: SKIP MCP tier
    r"|SKIPPED \(no "                                    # check_encrypted_roundtrip
    r"|optional '[^']+'(?: SDK)?(?: is)? (?:absent|not installed)",  # every other gate
    re.MULTILINE,
)

# The modules the gates probe to decide whether to skip. Checked by the CI-only preflight, which
# catches a skip that no output reports: gate 14 runs the emitted PDF suites and discards their
# output, so a pypdf skip inside them never reaches SKIP_MARKERS.
PROBED_MODULES = ("sqlite_vec", "apsw", "cryptography", "mcp.server.fastmcp",
                  "mcp.client.stdio", "pypdf")


def _run(cmd: list[str], *, cwd: Path | None = None, env: dict | None = None) -> bool:
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    sys.stdout.write(result.stdout)
    if result.stderr:
        sys.stderr.write(result.stderr)
    if IN_CI and result.returncode == 0:
        skipped = SKIP_MARKERS.findall(result.stdout + result.stderr)
        if skipped:
            print(f"\nFAIL (CI=true): this gate skipped for a missing package {skipped} — "
                  "in CI a skip is a gate that ran nothing")
            return False
    return result.returncode == 0


def _requirement_names() -> list[str]:
    """Distribution names from every requirements file a brain ships (base + optional tiers)."""
    names = []
    for req in sorted(TEMPLATE.glob("requirements*.txt")):
        for line in req.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                names.append(re.split(r"[<>=!~;\[ ]", line, maxsplit=1)[0])
    return names


def step_ci_dependencies() -> bool:
    # CI only. Fails before any gate if a package a brain can install is missing, so no gate can
    # skip for it. Reads the requirements files rather than a list, so a new optional tier is
    # covered the day its file ships.
    missing = []
    for name in _requirement_names():
        try:
            importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            missing.append(f"{name} (not installed)")
    for mod in PROBED_MODULES:
        try:
            importlib.import_module(mod)
        except Exception as exc:  # noqa: BLE001 — any import failure is a skip waiting to happen
            missing.append(f"{mod} (import failed: {str(exc).splitlines()[0][:120]})")
    if missing:
        print("FAIL (CI=true): optional packages are missing, so gates would skip:")
        for m in missing:
            print(f"  - {m}")
        print("  install every template/requirements*.txt (see .github/workflows/ci.yml)")
        return False
    print(f"dependencies OK: {len(_requirement_names())} requirement(s) installed, "
          f"{len(PROBED_MODULES)} probed module(s) import")
    return True


def step_partition() -> bool:
    return _run([PY, str(TOOLS / "check_manifest_partition.py")])


def step_template_in_sync() -> bool:
    # Build a throwaway copy from the golden and compare it to the on-disk
    # template/ — git-state-independent (works whether or not template/ is
    # committed), so this catches a stale template without false-flagging
    # legitimate uncommitted rebuilds.
    tmp = Path(tempfile.mkdtemp(prefix="template-check-"))
    fresh = tmp / "template"
    try:
        if not _run([PY, str(TOOLS / "build_template.py"), str(fresh)]):
            return False
        # -r recursive, --no-dereference compares symlinks by target not content.
        if _run(["diff", "-r", "--no-dereference", str(fresh), str(REPO_ROOT / "template")]):
            print("template/ is in sync with the vendored golden")
            return True
        print("FAIL: template/ differs from a fresh rebuild — run "
              "tools/build_template.py and commit the result", file=sys.stderr)
        return False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def step_py_compile() -> bool:
    # Syntax-check every emitted Python file. compile() (not the py_compile module)
    # so nothing is imported and NO .pyc is written into the tracked template/ tree.
    # Catches a SyntaxError in scripts CI never runs (mcp_server.py, doctor.py, …),
    # incl. breakage introduced by the `cleaned` transform (register.py). Hermetic.
    py_files = sorted(TEMPLATE.rglob("*.py"))
    if not py_files:
        print("FAIL: no emitted .py files found under template/", file=sys.stderr)
        return False
    ok = True
    for f in py_files:
        try:
            compile(f.read_text(encoding="utf-8"), str(f.relative_to(REPO_ROOT)), "exec")
        except SyntaxError as exc:
            print(f"FAIL: {f.relative_to(REPO_ROOT)}: {exc}", file=sys.stderr)
            ok = False
    if ok:
        print(f"py-compile OK: {len(py_files)} emitted script(s) parse cleanly")
    return ok


def step_autolink_format() -> bool:
    return _run([PY, str(TOOLS / "check_autolink_format.py")])


def step_mode_a() -> bool:
    return _run([PY, str(TOOLS / "run_sandbox.py")])


def step_mode_b_smoke() -> bool:
    env = {**os.environ, **{k: v for k, v in GIT_IDENTITY.items() if k not in os.environ}}
    parent = Path(tempfile.mkdtemp(prefix="brain-smoke-"))
    target = parent / "brain"
    try:
        if not _run([PY, str(TOOLS / "create_second_brain.py"), str(target)], env=env):
            return False
        return _run([PY, str(TOOLS / "check_structural_diff.py"), str(target)])
    finally:
        shutil.rmtree(parent, ignore_errors=True)


def step_remote_sync() -> bool:
    # Hermetic: git + a file:// bare repo, no network/credentials. Uses the same
    # self-contained identity as the Mode-B smoke so the brain's first commit and
    # the --remote preflight's identity probe both pass on a bare runner.
    env = {**os.environ, **{k: v for k, v in GIT_IDENTITY.items() if k not in os.environ}}
    return _run([PY, str(TOOLS / "check_remote_sync.py")], env=env)


def step_hang_safety() -> bool:
    # Nothing the server does may hang forever (#24): the embedder's HTTP call is timeout-bounded
    # (tested behaviorally against a local wedged socket), and _git spawns non-interactively with
    # DEVNULL stdin, ssh BatchMode, and a caught timeout. Hermetic, stdlib only.
    return _run([PY, str(TOOLS / "check_hang_safety.py")])


def step_doctor_stale() -> bool:
    # doctor.py must detect a stale embedding — a sidecar whose vector predates the note's current
    # canonical view (#30). update_brain ships a new view but never re-embeds, so without this an
    # upgraded brain is silently stale and doctor would still say "healthy". Hermetic: generate,
    # embed (test backend), mutate, assert stale + repair.
    return _run([PY, str(TOOLS / "check_doctor_stale.py")])


def step_config_matrix() -> bool:
    # Exercise NON-DEFAULT config (#29). #28 shipped through a green suite because the toggle that
    # triggers it defaults to false, so the harness never ran the config the user runs. This flips
    # every features.toml toggle off its default at least once, and FAILS if a new toggle ships
    # with no coverage. Hermetic: generates brains, test backend, git + stdlib.
    env = {**os.environ, **{k: v for k, v in GIT_IDENTITY.items() if k not in os.environ}}
    return _run([PY, str(TOOLS / "check_config_matrix.py")], env=env)


def step_note_gate() -> bool:
    # The "what earns a note" gate is deliberately duplicated (CLAUDE.md for an in-repo agent,
    # the note template for Claude Desktop via get_note_template — disjoint audiences that
    # cannot see each other's copy). Duplication is only safe if it can't drift, so this makes
    # drift a build failure instead of a promise. Pure stdlib, no git.
    return _run([PY, str(TOOLS / "check_note_gate.py")])


def step_readme_block() -> bool:
    # Hermetic: create a brain + drive update_brain's README splice (git + stdlib,
    # no Ollama/mcp). Same self-contained identity so the brain's commits pass on a
    # bare runner.
    env = {**os.environ, **{k: v for k, v in GIT_IDENTITY.items() if k not in os.environ}}
    return _run([PY, str(TOOLS / "check_readme_block.py")], env=env)


def step_tag_lint() -> bool:
    # Byte-diffing proves the tag-hygiene scripts were copied; this proves the emitted
    # detector still WORKS — it runs the suite against the vendored bytes and smoke-runs
    # the lint CLI. The lint's informational posture (exit 0 on findings) is in the tool;
    # this gate is the regression check. Hermetic: stdlib + the vendored tree.
    return _run([PY, str(TOOLS / "check_tag_lint.py")])


def step_pdf() -> bool:
    # Byte-diffing proves the PDF modules were copied; this proves they still WORK — it runs
    # the vendored PDF suites (chunk, extract, sidecar, bolt-on cache, passage search, ingest,
    # MCP tools) against the vendored bytes. The optional pypdf/mcp paths skip cleanly, so it
    # stays hermetic (stdlib + sqlite-vec + the vendored tree). Task #7.
    return _run([PY, str(TOOLS / "check_pdf.py")])


def step_encryption() -> bool:
    # Byte-diffing proves the encryption modules were copied; this proves they still WORK.
    # The load-bearing half is note selection: three callers used to ask git what was staged,
    # which returns an EMPTY LIST once the vault is git-ignored — no error, so every caller
    # silently does nothing. Hermetic (stdlib + the vendored tree); the optional cryptography
    # paths skip cleanly, and the gate refuses to count a skip as coverage. Task #42.
    return _run([PY, str(TOOLS / "check_encryption.py")])


def step_classification() -> bool:
    # Which files encryption covers follows update_brain's own preserve rule rather than a
    # hand-kept list; this gate is what makes that a rule instead of a hope. Both directions
    # fail: a preserved file encryption misses would go to a remote in the clear, and an
    # encrypted file the devkit would overwrite breaks upgrades. Hermetic. Task #42.
    return _run([PY, str(TOOLS / "check_content_classification.py")])


def step_encrypted_roundtrip() -> bool:
    # Every other encryption gate proves BYTES round-trip; this proves the brain still works.
    # Sidecars are git-ignored, so a fresh clone has no vectors and an empty cache — the
    # restore path (clone -> decrypt -> embed -> hydrate -> search) is the whole point of
    # having a remote and was never exercised. Bare repo, deterministic embedder, no
    # network; the two-query search assertion fails a search that ignores its query. #42.
    return _run([PY, str(TOOLS / "check_encrypted_roundtrip.py")])


def step_claude_block() -> bool:
    # An UPGRADED brain must receive documentation updates, not just code (#40). CLAUDE.md is
    # now a managed block like the README, plus --adopt for a brain that predates the markers.
    # New brains always looked fine (both files are emitted), which is what hid this — so the
    # gate drives the upgrade path specifically, incl. the note-template drift report that
    # keeps gate 9's invariant honest after an update. Hermetic (git + stdlib).
    env = {**os.environ, **{k: v for k, v in GIT_IDENTITY.items() if k not in os.environ}}
    return _run([PY, str(TOOLS / "check_claude_block.py")], env=env)


def step_embed_excluded() -> bool:
    # The no-embed block must be cut from the embed input AND from the content hash — the
    # same view, or the two disagree and a redrawn diagram both re-embeds and reads stale
    # forever (#39). Also pins the UNMARKED path against a literal digest: drift there
    # would restamp every hash in every existing brain. Hermetic: stdlib + vendored tree.
    return _run([PY, str(TOOLS / "check_embed_excluded.py")])


def step_embed_opt_out() -> bool:
    # `embed: false` lets non-note Markdown live inside a PARA root (#45). Two things rot
    # silently: the parser's polarity (it must fail OPEN — only an explicit false/no/off
    # excludes, or a note you forgot to mark goes silently unsearchable) and RETRACTION
    # (adding the key to an already-indexed file must remove its sidecar, vector and search
    # row, not merely stop refreshing them). Drives real commits through the real hooks.
    return _run([PY, str(TOOLS / "check_embed_opt_out.py")])


def step_note_move() -> bool:
    # Archiving a note used to remove it from the brain (#47): git labels a staged move `R`,
    # the pre-commit selector whitelisted only `ACM`, so nothing re-embedded it at the new
    # path and the post-commit update dropped the old row and died on the missing sidecar.
    # The fix is one letter, which is exactly why this is gated — a one-character regression
    # restores a bug whose symptom appears a commit later, in a different tool, as a note
    # that is simply not there. Covers both modes; they reach the move through different code.
    return _run([PY, str(TOOLS / "check_note_move.py")])


def step_commit_indexes() -> bool:
    # The product's central promise: a committed note is searchable immediately, no manual
    # step. It was FALSE on an encrypted brain (#48) — the commit holds only opaque blobs, so
    # `git diff-tree` truthfully reported no PARA notes and the updater exited 0 while the
    # cache never changed. Drives the whole lifecycle (create/edit/move/delete) in both modes
    # and asserts the user-visible outcome — search returns it — not that a row exists.
    return _run([PY, str(TOOLS / "check_commit_indexes.py")])


def step_asset_colocation() -> bool:
    # A note and its material in one nested project folder. Three mechanisms at once: nesting
    # allowed only where archiving-as-one-unit motivates it; an asset committed but never
    # embedded AND its filename cut from the note's embed input; and note-filename uniqueness,
    # which Obsidian's [[wikilink]] resolution depends on and which subfolders silently undid.
    return _run([PY, str(TOOLS / "check_asset_colocation.py")])


def step_lexical_fence() -> bool:
    # Search is hybrid, and the two halves are good at different things. `lexical-only` keeps a
    # region out of the VECTOR while leaving it in KEYWORD search — for IDs, contacts and
    # checklists, which are tokens rather than meanings (#55). The safety property is
    # narrowness: lexical_body must differ from canonical_body in exactly one way, or the
    # embedding, the content hash and the lexical index drift apart the way #39 showed.
    return _run([PY, str(TOOLS / "check_lexical_fence.py")])


def step_dashboard_index() -> bool:
    # A brain can relate notes four ways and report state none. The dashboard index is that
    # view, and its delivery rule is unique: devkit-created ONCE, user-owned forever after.
    # Both failure modes are silent — overwrite clobbers live status, user-owned means an
    # existing brain never receives it at all.
    return _run([PY, str(TOOLS / "check_dashboard_index.py")])


def step_doc_coverage() -> bool:
    # README.md spent four months describing the mid-2026 product while eight shipped features
    # went unmentioned (#58). The emitted docs stayed current because gates touch them; nothing
    # forced the devkit's own front door. Asserts that artifacts which already exist agree —
    # it generates no prose. The classification is PARTITIONED against docs/, so it cannot
    # quietly omit a page, which is what would make a gate like this green and useless.
    return _run([PY, str(TOOLS / "check_doc_coverage.py")])


def step_encrypted_upgrade() -> bool:
    # Gates 17 and 19 only ever encrypted a brain at the current version. The upgrade path ran
    # update_brain over an encrypted brain and re-emitted .gitignore without its encryption
    # block (#62), un-ignoring every plaintext note. Needs the optional `cryptography`.
    return _run([PY, str(TOOLS / "check_encrypted_upgrade.py")])



def step_inbox() -> bool:
    # The inbox shares the dashboard's delivery rule and so its two silent failures (#64) —
    # waiting messages clobbered by an upgrade, or never delivered to an older brain. It adds
    # one of its own: a message nobody is told to read is worse than no inbox.
    return _run([PY, str(TOOLS / "check_inbox.py")])


def step_note_edit() -> bool:
    # replace_note's risk is not a bad write but a STALE one — a client overwriting what the
    # owner changed in Obsidian after its read (#67). The guard is an edit token, and the token
    # must be a whole-file digest: content_hash is taken over the canonical view and is blind to
    # fenced and frontmatter edits by design, which are exactly the edits a fence invites.
    return _run([PY, str(TOOLS / "check_note_edit.py")])


def step_mcp_tier() -> bool:
    # The only gate that starts the emitted stdio server and talks to it as Claude Desktop does.
    # It sat outside this list because `mcp` is optional, ran by hand, and drifted three times
    # (#67). CI installs requirements-mcp.txt so it runs. Without `mcp` it prints SKIP and
    # exits 0 — locally that is a convenience; in CI it would be a green gate that ran nothing.
    return _run([PY, str(TOOLS / "check_mcp_server.py")])


def step_status_files() -> bool:
    # The inbox and dashboard rules are deliberately duplicated (#71): CLAUDE.md for an in-repo
    # agent, second_brain_overview for Claude Desktop, which never sees CLAUDE.md. Same shape as
    # gate 9, same answer: drift is a build failure. Pure stdlib (ast, not an import of the server).
    return _run([PY, str(TOOLS / "check_status_files.py")])


def step_pdf_inbox() -> bool:
    # Git never tracks an empty folder and the PDFs in vault/pdf-inbox are ignored, so nothing
    # carried the PDF source folder into a brain or a clone (#74). A tracked placeholder does,
    # delivered like the dashboard: generated, and seeded into an older brain by update_brain.
    return _run([PY, str(TOOLS / "check_pdf_inbox.py")])


STEPS = [
    ("1/32 manifest partition", step_partition),
    ("2/32 template in sync with golden", step_template_in_sync),
    ("3/32 emitted scripts compile", step_py_compile),
    ("4/32 autolink emits Obsidian-graphable frontmatter", step_autolink_format),
    ("5/32 Mode-A harness (generate + guard + self-test + diff)", step_mode_a),
    ("6/32 Mode-B smoke (create_second_brain ≡ Mode-A)", step_mode_b_smoke),
    ("7/32 remote-sync (--remote connect/push/clone, bare repo)", step_remote_sync),
    ("8/32 README managed block (update_brain splices, preserves user space)", step_readme_block),
    ("9/32 note-gate in sync (CLAUDE.md == note template)", step_note_gate),
    ("10/32 config matrix (every toggle exercised off its default)", step_config_matrix),
    ("11/32 doctor detects a stale embedding (and --repair fixes it)", step_doctor_stale),
    ("12/32 hang-safety (embedder timeout + non-interactive git)", step_hang_safety),
    ("13/32 tag hygiene (emitted detector correct + lint CLI wires up)", step_tag_lint),
    ("14/32 pdf ingestion (emitted chunk/extract/cache/search/ingest/mcp suite)", step_pdf),
    ("15/32 embed-excluded block (no-embed cut from both view and hash)", step_embed_excluded),
    ("16/32 upgraded brain receives its docs (CLAUDE.md block + --adopt)", step_claude_block),
    ("17/32 encryption (mechanism + a commit path that does not go blind)", step_encryption),
    ("18/32 content classification (every .md is content or machinery)", step_classification),
    ("19/32 encrypted round-trip (push, destroy, clone, decrypt, search)", step_encrypted_roundtrip),
    ("20/32 embed opt-out (embed: false excludes, retracts, and fails open)", step_embed_opt_out),
    ("21/32 note moves (archiving a note keeps it in the brain)", step_note_move),
    ("22/32 a committed note is searchable, in both modes", step_commit_indexes),
    ("23/32 asset colocation (nested note + sibling asset, unique names)", step_asset_colocation),
    ("24/32 lexical-only fence (out of the vector, in keyword search)", step_lexical_fence),
    ("25/32 dashboard index (seeded once, never overwritten)", step_dashboard_index),
    ("26/32 doc coverage (a shipped feature is named in the README)", step_doc_coverage),
    ("27/32 encrypted upgrade (the vault stays ignored, nothing in the clear)", step_encrypted_upgrade),
    ("28/32 inbox (seeded once, never overwritten, read first, counted)", step_inbox),
    ("29/32 note edit (a stale write cannot pass the token)", step_note_edit),
    ("30/32 MCP tier (drive the emitted stdio server with a real client)", step_mcp_tier),
    ("31/32 status files in sync (CLAUDE.md == MCP overview: inbox, dashboard)", step_status_files),
    ("32/32 PDF inbox (generated, carried by a clone, seeded into an older brain)", step_pdf_inbox),
]


def main() -> int:
    os.environ["OLLAMA_HOST"] = UNREACHABLE_OLLAMA
    print(f"OLLAMA_HOST={UNREACHABLE_OLLAMA} — no gate may reach a real embedder")
    results: list[tuple[str, bool]] = []
    steps = STEPS
    if IN_CI:
        print("CI=true — a gate that skips for a missing package FAILS")
        steps = [("0/32 optional packages installed (CI only)", step_ci_dependencies), *STEPS]
    for name, fn in steps:
        print(f"\n=== {name} ===")
        ok = fn()
        results.append((name, ok))
        if not ok:
            print(f"\n✗ CI FAILED at step: {name}")
            # Fail fast: later steps assume earlier ones held.
            for n, r in results:
                print(f"  {'✓' if r else '✗'} {n}")
            return 1

    print("\n✓ CI PASSED — all gates green")
    for n, _ in results:
        print(f"  ✓ {n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
