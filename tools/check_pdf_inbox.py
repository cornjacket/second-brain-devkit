#!/usr/bin/env python3
"""Gate 32 — every brain has its PDF inbox, and so does every clone of it (task #74).

`vault/pdf-inbox` is the configured PDF source folder (`[pdf] inbox_dirs`). Git never tracks an
empty folder, and `/vault/**/*.pdf` ignores every PDF in it, so nothing carried the folder into a
brain: the live brain had none, and `add_pdf` could not work until its owner ran `mkdir`.

The fix is a tracked placeholder, `vault/pdf-inbox/.gitkeep`, delivered the way the dashboard and
the message inbox are (``VAULT_SEEDED``: created if absent, never overwritten). Creating folders
is the generator's and the updater's job, not the runtime's, so this gate also pins that
``doctor.py`` only *reports* a missing inbox and never creates it.

Asserted, on a generated brain:

1. the placeholder is generated and committed, and a PDF dropped beside it is ignored;
2. a clone of the brain has the folder;
3. ``update_brain.py`` gives an existing brain that lacks it the placeholder;
4. ``doctor.py`` reports the missing folder and leaves it missing.

Out of scope: an encrypted brain. ``update_brain.py`` skips every ``VAULT_SEEDED`` file there on
purpose, and its vault never reaches git, so the owner creates the folder by hand (#74, #49).

Hermetic: stdlib + git. Devkit tool, never emitted.

    python3 tools/check_pdf_inbox.py
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
TOOLS = REPO_ROOT / "tools"
PY = sys.executable
REL = "vault/pdf-inbox/.gitkeep"

sys.path.insert(0, str(TOOLS))
from generate import generate  # noqa: E402
import update_brain as ub  # noqa: E402


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, timeout=120)


def _init(brain: Path) -> None:
    _git(brain, "init", "-q")
    _git(brain, "config", "user.email", "pdf-inbox@example.invalid")
    _git(brain, "config", "user.name", "PDF inbox")
    _git(brain, "config", "commit.gpgsign", "false")
    _git(brain, "add", "-A")
    _git(brain, "commit", "-q", "-m", "seed brain")


def main() -> int:
    fails: list[str] = []

    if not (REPO_ROOT / "template" / "seeds" / "pdf-inbox" / ".gitkeep").is_file():
        fails.append("template/seeds/pdf-inbox/.gitkeep is missing — nothing to seed")
    if ub.VAULT_SEEDED.get(REL) != "seeds/pdf-inbox/.gitkeep":
        fails.append(f"{REL} is not in update_brain.VAULT_SEEDED, so an existing brain never "
                     f"receives its PDF inbox")
    if REL in ub.VAULT_OWNED:
        fails.append(f"{REL} is in VAULT_OWNED — it is the user's folder, seeded once")

    parent = Path(tempfile.mkdtemp(prefix="pdf-inbox-"))
    try:
        brain = parent / "brain"
        generate(brain)
        if not (brain / REL).is_file():
            fails.append("a freshly generated brain has no vault/pdf-inbox placeholder")
        (brain / "vault" / "pdf-inbox" / "paper.pdf").write_bytes(b"%PDF-1.4")
        _init(brain)

        # --- 1. committed, and its PDFs are not ---------------------------------------
        tracked = _git(brain, "ls-files", "vault/pdf-inbox").stdout.split()
        if tracked != [REL]:
            fails.append(f"vault/pdf-inbox tracks {tracked}, expected exactly [{REL}] — "
                         f"either the placeholder is ignored or a PDF was committed")

        # --- 2. a clone has the folder --------------------------------------------------
        clone = parent / "clone"
        r = _git(parent, "clone", "-q", str(brain), str(clone))
        if r.returncode != 0:
            fails.append(f"git clone failed: {r.stderr.strip()}")
        elif not (clone / "vault" / "pdf-inbox").is_dir():
            fails.append("a clone of the brain has no vault/pdf-inbox")

        # --- 4. doctor reports a missing inbox, and does not create it -----------------
        shutil.rmtree(brain / "vault" / "pdf-inbox")
        _git(brain, "add", "-A")
        _git(brain, "commit", "-q", "-m", "a brain predating the PDF inbox")
        r = subprocess.run([PY, "-B", "scripts/doctor.py"], cwd=brain, capture_output=True,
                           text=True, timeout=300)
        if "PDF source folder absent" not in r.stdout:
            fails.append("doctor does not report the missing PDF inbox")
        if (brain / "vault" / "pdf-inbox").exists():
            fails.append("doctor CREATED the PDF inbox — creating folders is the generator's "
                         "and update_brain's job, not doctor's")

        # --- 3. update_brain delivers it to a brain that lacks it -----------------------
        r = subprocess.run([PY, "-B", str(TOOLS / "update_brain.py"), str(brain), "--apply"],
                           capture_output=True, text=True, timeout=600)
        if not (brain / REL).is_file():
            fails.append(f"update_brain did NOT give an existing brain its PDF inbox:\n"
                         f"{(r.stdout + r.stderr)[-1500:]}")
        elif REL not in _git(brain, "ls-files", REL).stdout:
            fails.append("update_brain wrote the placeholder but did not commit it — a clone "
                         "would still lack the folder")

        # --- and leaves an existing one alone ------------------------------------------
        r = subprocess.run([PY, "-B", str(TOOLS / "update_brain.py"), str(brain)],
                           capture_output=True, text=True, timeout=600)
        if f"NEW      {REL}" in r.stdout or f"CHANGED  {REL}" in r.stdout:
            fails.append("update_brain plans to write the placeholder into a brain that has it")
    finally:
        shutil.rmtree(parent, ignore_errors=True)

    if fails:
        for f in fails:
            print(f"  FAIL  {f}", file=sys.stderr)
        print(f"\npdf inbox FAILED: {len(fails)} assertion(s)", file=sys.stderr)
        return 1
    print("pdf inbox OK: generated and committed, carried by a clone, its PDFs ignored, delivered "
          "by update_brain to a brain that lacks it, and only reported (never created) by doctor")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
