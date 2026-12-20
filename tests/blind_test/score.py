"""Score completed local exports against the matching trial key."""

import json
import sys
from collections import Counter
from pathlib import Path

key = json.loads(Path(__file__).with_name("key.json").read_text())
if len(sys.argv) < 2:
    raise SystemExit("Pass one exported JSON file per participant.")
seen = set()
totals = Counter()
for name in sys.argv[1:]:
    trial = json.loads(Path(name).read_text(encoding="utf8"))
    answers = trial["answers"]
    ids = [a["slide"] for a in answers]
    if trial["id"] in seen or ids != trial["order"] or sorted(ids) != list(range(30)):
        raise ValueError("Duplicate participant or incomplete export")
    seen.add(trial["id"])
    for a in answers:
        if a["answer"] not in ("AI-made", "Human-made"):
            raise ValueError("Unknown response")
        totals[key[str(a["slide"])][0]] += a["answer"] == "AI-made"
rates = {arm: totals[arm] / (10 * len(seen)) for arm in ("plain", "skill", "clean")}
print(len(seen), "participants")
for arm, rate in rates.items():
    print(arm, f"{rate:.1%} AI votes")
print("Reduction vs plain (pp)", round(100 * (rates["plain"] - rates["skill"]), 1))
print("Gap vs recreations (pp)", round(100 * (rates["skill"] - rates["clean"]), 1))
