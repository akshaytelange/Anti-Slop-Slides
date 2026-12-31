#!/usr/bin/env python3
"""Tell whether a deck run changed the skill's own checks or shared layouts.

A deck run fixes the deck (its spec, or a new layout under layouts/custom/). It
never edits the checks (scripts/*.py) or the shared layouts (layouts/*.py) to
make a deck pass. This script compares those files with the list saved in
skill_files.json and names any that differ.

    python3 scripts/check_skill_files.py            # exit 1 and a list if a shared file changed
    python3 scripts/check_skill_files.py --update   # maintainers only: after a deliberate change to the skill

Files a deck run may write are not on the list: layouts/custom/, the catalog,
themes.json.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAVED = ROOT / "skill_files.json"


def current() -> dict[str, str]:
    files = sorted(ROOT.glob("scripts/*.py")) + sorted(ROOT.glob("layouts/*.py"))
    # Line endings differ between systems; the content is what counts.
    return {f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:16] for f in files}


def changed() -> list[str]:
    if not SAVED.exists():
        return []
    saved, now = json.loads(SAVED.read_text()), current()
    return sorted(k for k in set(saved) | set(now) if saved.get(k) != now.get(k))


def main() -> int:
    if "--update" in sys.argv:
        SAVED.write_text(json.dumps(current(), indent=1) + "\n")
        print(f"Saved {len(current())} files to {SAVED.name}.")
        return 0
    diff = changed()
    if not diff:
        print("Shared checks and layouts are unchanged.")
        return 0
    print("These shared files differ from the skill as installed:")
    for f in diff:
        print("  " + f)
    print("A deck run must not change the checks or the shared layouts. Undo the change and fix the slide instead "
          "(shorten, split, another layout, or a new one under layouts/custom/). If a check is wrong, leave it, "
          "say so in your report with the slide and the message, and let the user decide.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
