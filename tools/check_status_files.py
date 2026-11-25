#!/usr/bin/env python3
"""Gate 31 — the status-file rules must be identical in CLAUDE.md and the MCP server.

Task #71. Two files at a brain's vault root are never embedded, so search never returns them:
``vault/inbox.md`` (messages the owner left for the next session) and
``vault/dashboard-index.md`` (one row per active effort). An agent in the repo learns both from
``CLAUDE.md``. An assistant in Claude Desktop never sees ``CLAUDE.md``; it learns them from the
MCP ``second_brain_overview`` tool. One rule, two readers that never meet — the same shape as
the note gate (gate 9, ``check_note_gate.py``), handled the same way: a deliberate duplicate
that a gate keeps from drifting.

What is compared, per file:

  • ``CLAUDE.md``: the text between ``<!-- BEGIN status-file:<name> -->`` and
    ``<!-- END status-file:<name> -->``. Canonical.
  • ``scripts/mcp_server.py``: the string assigned between the comment markers
    ``# [status-file:<name>: BEGIN]`` / ``# [status-file:<name>: END]``, read with ``ast``
    so this gate never imports the server (the ``mcp`` SDK is optional).

The comparison is exact apart from trailing newlines, because the overview prints the text
line for line. ``--sync`` rewrites the server's copies from ``CLAUDE.md``.

The gate also proves it can fail: it copies both files to a scratch directory, changes each
``CLAUDE.md`` block in turn without touching the server, and requires a failure each time.

    python3 tools/check_status_files.py [--sync]

Devkit tool; never emitted. Runs against ``template/`` (what a user gets) and the vendored
golden.
"""
from __future__ import annotations

import ast
import re
import shutil
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TREES = [REPO_ROOT / "template", REPO_ROOT / "tests" / "golden"]

# name -> (the file the rule describes, the server variable that mirrors it)
BLOCKS = {
    "inbox": ("vault/inbox.md", "_INBOX_RULE"),
    "dashboard": ("vault/dashboard-index.md", "_DASHBOARD_RULE"),
}


def _md_markers(name: str) -> tuple[str, str]:
    return f"<!-- BEGIN status-file:{name} -->", f"<!-- END status-file:{name} -->"


def _py_markers(name: str) -> tuple[str, str]:
    return f"# [status-file:{name}: BEGIN]", f"# [status-file:{name}: END]"


def _between(text: str, begin: str, end: str, where: Path) -> str | None:
    i, j = text.find(begin), text.find(end)
    if i == -1 or j == -1 or j < i:
        return None
    return text[i + len(begin):j]


def claude_block(claude: Path, name: str) -> str | None:
    raw = _between(claude.read_text(encoding="utf-8"), *_md_markers(name), claude)
    return None if raw is None else raw.strip("\n")


def server_block(server: Path, name: str) -> str | None:
    """The string literal assigned between the Python markers, without importing the module."""
    raw = _between(server.read_text(encoding="utf-8"), *_py_markers(name), server)
    if raw is None:
        return None
    var = BLOCKS[name][1]
    for node in ast.parse(raw).body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and getattr(node.targets[0], "id", None) == var
                and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)):
            return node.value.value.strip("\n")
    return None


def check(tree: Path) -> list[str]:
    claude, server = tree / "CLAUDE.md", tree / "scripts" / "mcp_server.py"
    if not claude.is_file() or not server.is_file():
        return [f"{tree}: missing CLAUDE.md or scripts/mcp_server.py"]
    fails = []
    server_text = server.read_text(encoding="utf-8")
    for name, (rel, var) in BLOCKS.items():
        canonical = claude_block(claude, name)
        if canonical is None:
            fails.append(f"{claude}: no complete `status-file:{name}` marker pair — the rule for "
                         f"{rel} has no canonical copy")
            continue
        if rel not in canonical:
            fails.append(f"{claude}: the `status-file:{name}` block does not name {rel} — a "
                         f"rule that never names its file tells nobody where to look")
        mirror = server_block(server, name)
        if mirror is None:
            fails.append(f"{server}: no `{var}` string between the `status-file:{name}` "
                         f"markers — Claude Desktop would never hear this rule")
            continue
        if mirror != canonical:
            fails.append(f"{tree}: the {rel} rule has DRIFTED between CLAUDE.md (canonical) and "
                         f"mcp_server.py's {var} — an assistant in Claude Desktop would follow a "
                         f"different rule than one in the repo. Run: "
                         f"python3 tools/check_status_files.py --sync")
        # The overview reports a missing file by checking this path, so it must be the real one.
        if f'"{Path(rel).name}"' not in server_text:
            fails.append(f"{server}: STATUS_FILES does not name {Path(rel).name}")
    return fails


def sync(tree: Path) -> None:
    claude, server = tree / "CLAUDE.md", tree / "scripts" / "mcp_server.py"
    text = server.read_text(encoding="utf-8")
    for name, (_, var) in BLOCKS.items():
        canonical = claude_block(claude, name)
        if canonical is None:
            raise SystemExit(f"{claude}: no `status-file:{name}` block to sync from")
        if '"""' in canonical or "\\" in canonical:
            raise SystemExit(f"{claude}: the {name} block holds a triple quote or a backslash; "
                             f"--sync writes a plain triple-quoted string and cannot carry it")
        begin, end = _py_markers(name)
        new = f'{begin}\n{var} = """\\\n{canonical}\n"""\n{end}'
        text, n = re.subn(re.escape(begin) + r".*?" + re.escape(end), lambda _m: new, text,
                          count=1, flags=re.DOTALL)
        if n != 1:
            raise SystemExit(f"{server}: no `status-file:{name}` markers to sync into")
    server.write_text(text, encoding="utf-8")
    print(f"synced {server} from {claude}")


def negative_control(tree: Path) -> list[str]:
    """Change each CLAUDE.md block alone; the gate must fail every time."""
    fails = []
    for name in BLOCKS:
        tmp = Path(tempfile.mkdtemp(prefix="status-files-"))
        try:
            (tmp / "scripts").mkdir()
            shutil.copy2(tree / "CLAUDE.md", tmp / "CLAUDE.md")
            shutil.copy2(tree / "scripts" / "mcp_server.py", tmp / "scripts" / "mcp_server.py")
            claude = tmp / "CLAUDE.md"
            begin, _ = _md_markers(name)
            claude.write_text(claude.read_text(encoding="utf-8").replace(
                begin, begin + "\nA rule changed in CLAUDE.md only.", 1), encoding="utf-8")
            if not any("DRIFTED" in f for f in check(tmp)):
                fails.append(f"negative control: changing only the CLAUDE.md `{name}` block did "
                             f"NOT fail the gate — it would let the two copies drift")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return fails


def main() -> int:
    if "--sync" in sys.argv:
        for t in TREES:
            sync(t)
        print("NOTE: --sync edits the generated trees. Fix the LIVE golden "
              "(../second-brain-test/) too, then re-vendor — it is the prototyping surface.")
        return 0

    fails = [f for t in TREES for f in check(t)]
    if not fails:
        fails = negative_control(TREES[0])
    if fails:
        for f in fails:
            print(f"  FAIL  {f}")
        return 1
    print("status-files OK: the inbox and dashboard rules are identical in CLAUDE.md and "
          "mcp_server.py")
    print("  (deliberate duplication — disjoint readers: in-repo agent vs Claude Desktop; "
          "the negative control proved a one-sided edit fails)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
