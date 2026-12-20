"""Run after generation. Private files are processed in place in an ignored temp directory."""

import ast
import collections
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from lxml import etree as ET
import psutil
import pymupdf
from pptx import Presentation
from build_corpus import OUT, HERE
import render_slides as render


def cli(script, *args):
    return subprocess.run(
        [sys.executable, "scripts/" + script + ".py", *args],
        capture_output=True,
        env=dict(os.environ, PYTHONIOENCODING="utf-8"),
    )


def audit(p, *opts):
    r = cli("audit_deck", p, "--json", *opts)
    return (
        json.loads(r.stdout)
        if r.stdout
        else {
            "error": r.stderr.decode(errors="replace").splitlines()[-1].split(":")[0],
            "trace": b"Traceback" in r.stderr,
        }
    )


def snapshot(p):
    with zipfile.ZipFile(p) as z:
        xml = {k: z.read(k) for k in z.namelist()}
    values = {
        k: [
            a.text
            for a in ET.fromstring(v).iter()
            if ET.QName(a).localname in ("t", "v", "f", "fld") and a.text
        ]
        for k, v in xml.items()
        if k.endswith(".xml") and k.startswith("ppt/")
    }
    charts = {
        k: v
        for k, v in xml.items()
        if k.startswith(("ppt/charts/", "ppt/embeddings/", "ppt/media/"))
    }
    shapes = {
        (i, sh.shape_id)
        for i, s in enumerate(Presentation(p).slides, 1)
        for sh in s.shapes
    }
    return values, charts, shapes, xml


def office(files, folder):
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(
            [
                render.find_soffice(),
                "-env:UserInstallation=" + Path(tmp).as_uri(),
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                folder,
                *files,
            ],
            capture_output=True,
            timeout=180,
        )
    return [p for p in files if not (folder / (p.stem + ".pdf")).exists()]


def check(p, folder, private=False):
    a = audit(p, *([] if private else ["--no-cover"]))
    target = folder / p.name
    second = folder / "again" / p.name
    for src, dst in [(p, target), (target, second)]:
        r = cli(
            "fix_deck",
            src,
            "--strip-shadows",
            "--remove-edge-strips",
            "--font",
            "Arial",
            "--out",
            dst,
        )
        if r.returncode:
            return a, {"failed": True, "trace": b"Traceback" in r.stderr}
    v, c, s, _ = snapshot(p)
    u, d, t, x = snapshot(target)
    lost = s - t
    if not private and p.name.startswith("slop_"):
        lost.discard((1, 4))
    return a, dict(
        text=v == u,
        charts=c == d,
        removed=sorted(lost),
        stable=x == snapshot(second)[3],
    )


def main(tag):
    folder = OUT / tag
    folder.mkdir(exist_ok=False)
    manifest = json.loads((HERE / "manifest.json").read_text())
    files = sorted(
        {OUT / r["deck"] for r in manifest} | {OUT / "broken.pptx", OUT / "locked.pptx"}
    )
    result = {}
    with ThreadPoolExecutor(5) as pool:
        for p, (a, f) in zip(files, pool.map(lambda p: check(p, folder), files)):
            if "error" in a:
                result[p.name] = [a, f]
                continue
            rows = [r for r in manifest if r["deck"] == p.name]
            assert len(rows) == len(a["slides"])
            for row, slide in zip(rows, a["slides"]):
                row["seen"] = sorted(
                    {int(i["tell"].split()[0][1:]) for i in slide["findings"]}
                )
                row["details"] = [i["tell"] for i in slide["findings"]]
            result[p.name] = [
                a["score"],
                a["ship_status"],
                f,
                [i["tell"] for i in a["deck_findings"]],
            ]
    fixed = list(folder.glob("*.pptx"))
    result["office missing"] = [p.name for p in office(fixed, folder / "pdf")]
    private = HERE / "private"
    if private.exists():
        with tempfile.TemporaryDirectory(dir=private) as tmp:
            dest = Path(tmp)
            checks = [check(p, dest, True) for p in private.glob("*.pptx")]
            result["private"] = [
                len(checks),
                statistics.median(a["score"] for a, f in checks) if checks else None,
                sum(a.get("ship_status") == "READY" for a, f in checks),
                sum(
                    f == dict(text=True, charts=True, removed=[], stable=True)
                    for a, f in checks
                ),
                len(office(list(dest.glob("*.pptx")), dest / "pdf")) if checks else 0,
            ]
    for label in ["clean_consulting", "ai_slop", "edge_case"]:
        rows = [r for r in manifest if r["label"] == label and "seen" in r]
        counts = {}
        for n in range(1, 32):
            tp = fp = fn = 0
            for r in rows:
                e = n in r["expected_tells"]
                g = n in r["seen"]
                tp += e and g
                fp += g and not e
                fn += e and not g
            if tp + fp + fn:
                counts[n] = [
                    tp,
                    fp,
                    fn,
                    round(tp / (tp + fp), 3) if tp + fp else None,
                    round(tp / (tp + fn), 3) if tp + fn else None,
                ]
        scores = sorted(result[k][0] for k in {r["deck"] for r in rows})
        result[label] = [
            len(rows),
            sum(bool(set(r["seen"]) - set(r["expected_tells"])) for r in rows),
            sum(not r["seen"] for r in rows),
            [min(scores), statistics.median(scores), max(scores)],
            counts,
        ]
    result["differences"] = [
        r
        for r in manifest
        if "seen" in r and set(r["seen"]) != set(r["expected_tells"])
    ]
    start = time.perf_counter()
    proc = psutil.Popen(
        [sys.executable, "scripts/audit_deck.py", OUT / "edge_timing.pptx", "--json"],
        stdout=subprocess.DEVNULL,
    )
    peak = 0
    while proc.poll() is None:
        try:
            m = proc.memory_info()
            peak = max(peak, getattr(m, "peak_wset", m.rss))
        except psutil.NoSuchProcess:
            break
        time.sleep(0.01)
    result["performance"] = [
        proc.returncode,
        round(time.perf_counter() - start, 3),
        round(peak / 2**20, 2),
    ]
    for minor in range(9, 14):
        for path in Path("scripts").glob("*.py"):
            ast.parse(path.read_text("utf8"), feature_version=(3, minor))
    result["fallback"] = len(render.render_wireframe(OUT / "clean_rank.pptx", folder))
    (HERE / (tag + ".json")).write_text(json.dumps(result, indent=2), encoding="utf8")


if __name__ == "__main__":
    main(sys.argv[1])
