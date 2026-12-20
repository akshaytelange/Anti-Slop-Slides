"""Compare default audit with all five brief conventions enabled on the same slides."""
from pathlib import Path
import json
import sys

sys.path.insert(0, str(Path("scripts").resolve()))
from audit_deck import ALLOWANCES, audit_pptx

here = Path(__file__).resolve().parent
results = {}
for path in sorted((here / "out").glob("*.pptx")):
    if path.stem in ("broken", "locked"):
        continue
    default = audit_pptx(path, False)
    opted = audit_pptx(path, False, allow=tuple(sorted(ALLOWANCES)))
    if opted["exceptions"] or path.stem == "clean_RAG":
        results[path.name] = [default["score"], opted["score"], opted["exceptions"]]
    if path.stem.startswith("slop_"):
        assert opted["slides"] == default["slides"]
    if path.stem.startswith("edge_Δ"):
        final = audit_pptx(path, False, final=True)
        results["ghost"] = [
            [o["text"] for o in default["open_items"] if o["slide"] == 6],
            [f["detail"] for f in final["slides"][5]["findings"] if f["gate"] == "FLOOR"],
        ]
(here / "conventions.json").write_text(json.dumps(results, indent=2), encoding="utf8")
print(results)
