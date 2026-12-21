"""Compile a decision storyboard into live and standalone decks, plus a reader test."""

from copy import deepcopy
import argparse
import json
from pathlib import Path
import re
import html

if __package__:
    from . import build_deck, critic_storyline
else:
    import build_deck, critic_storyline


def require(obj, keys):
    for k in keys.split():
        if not isinstance(obj.get(k), str) or not obj[k].strip():
            raise ValueError(f"Missing {k} in storyboard")


def compile_pair(spec):
    board = spec["storyboard"]
    require(board, "audience question decision objection mechanism alternative")
    live, read = [], []
    steps = board["steps"]
    ids = [s.get("id") for s in spec["slides"]]
    if not all(ids) or len(set(ids)) != len(ids) or set(ids) != set(steps):
        raise ValueError("Match every unique slide ID to one step")
    groups = {}
    notes = []
    for s in spec["slides"]:
        key = s["id"]
        step = steps[key]
        require(step, "purpose transition")
        notes.append(
            f"## {key} · {s['title']}\n\n{step['purpose']}\n\n{step['transition']}"
        )
        beats = step.get("reveals", [])
        if beats:
            if (
                s["type"] != "line_chart"
                or len(s["series"]) != 1
                or s.get("direct_labels")
            ):
                raise ValueError(
                    "Use one line and selective labels for a controlled reveal"
                )
            require(step, "handout")
            points = s["series"][0].get("label_points", [])
            if not points or len(set(points)) != len(points):
                raise ValueError("Declare the complete ordered label_points list")
            seen = set()
            head = set()
            group = []
            for i, beat in enumerate(beats):
                require(beat, "title note inference")
                new = set(beat["add"])
                if (
                    not new
                    or new & seen
                    or not new <= set(points)
                    or beat["title"] in head
                ):
                    raise ValueError(
                        "Every reveal must add fresh visible evidence and a distinct title"
                    )
                head.add(beat["title"])
                seen.update(new)
                frame = deepcopy(s)
                frame["series"][0]["label_points"] = sorted(seen)
                frame["end_labels"] = False
                frame["events"] = [e for e in s.get("events", []) if e["index"] in seen]
                frame.update(title=beat["title"], note=beat["note"])
                if i + 1 < len(beats):
                    frame["id"] = f"{key}--{i+1}"
                live.append(frame)
                group.append(frame["id"])
                notes.append(f"**{beat['title']}**  \n{beat['inference']}")
            if (
                seen != set(points)
                or len(group) < 2
                or any(e["index"] not in seen for e in s.get("events", []))
            ):
                raise ValueError(
                    "Finish each sequence with all the selected points and events"
                )
            groups[key] = group
            read.append(dict(s, note=step["handout"], end_labels=False))
        else:
            live.append(deepcopy(s))
            reader = deepcopy(s)
            if step.get("handout"):
                if s["type"] not in (
                    "line_chart",
                    "line_panels",
                    "time_matrix",
                    "chart_table",
                ):
                    raise ValueError("Choose a handout layout that renders note text")
                reader["note"] = step["handout"]
            read.append(reader)
    base = {k: v for k, v in spec.items() if k != "storyboard"}
    for slides in [live, read]:
        # Regenerate explicit section references separately for the two delivery lengths.
        for summary in [s for s in slides if s.get("type") == "exec_summary"]:
            for item in summary.get("items", []):
                if not item.get("section"):
                    continue
                pages = [
                    i
                    for i, s in enumerate(slides, 1)
                    if s.get("section") == item["section"]
                    and s.get("type")
                    not in {"cover", "exec_summary", "decision_ask", "agenda"}
                ]
                if not pages or pages[-1] - pages[0] + 1 != len(pages):
                    raise ValueError("Each mapped section needs contiguous evidence")
                label = (
                    f"p. {pages[0]}"
                    if len(pages) == 1
                    else f"pp. {pages[0]}–{pages[-1]}"
                )
                detail = item.get("detail", "")
                item["detail"] = re.sub(
                    r"\b(?:pp?\.?|pages?|slides?)\s*\d+(?:\s*[-–]\s*\d+)?",
                    label,
                    detail,
                    flags=re.I,
                )
        if len(set(s["id"] for s in slides)) != len(slides):
            raise ValueError("Reveal IDs collide")
        close = slides[-1]
        visible = (close["title"] + " " + close.get("ask", "")).casefold()
        for phrase in [board["decision"], *board.get("conditions", [])]:
            if phrase.casefold() not in visible or re.search(
                r"\b(?:not|never|don't)\s+" + re.escape(phrase.casefold()), visible
            ):
                raise ValueError(f"Closing decision or condition missing: {phrase}")
        if not any(
            board["mechanism"].casefold()
            in (
                s["title"]
                + " "
                + s.get("note", "")
                + " "
                + " ".join(item.get("detail", "") for item in s.get("items", []))
            ).casefold()
            for s in slides[:-1]
        ):
            raise ValueError("Show the mechanism in the body of both versions")
    for q in board["questions"]:
        require(q, "prompt expected")
    if not board["questions"]:
        raise ValueError("Include an independent comprehension question")
    preface = [
        f"**{k.title()}**  \n{board[k]}"
        for k in "audience question decision objection mechanism alternative".split()
    ]
    return (
        dict(base, slides=live, delivery="live", reveal_groups=groups),
        dict(base, slides=read, delivery="read"),
        "\n\n".join(["# Presenter rehearsal"] + preface + notes),
    )


def reader_test(questions):
    prompts = "".join(
        f'<p><label>{html.escape(q["prompt"])}<br><input name="q{i}" required></label></p>'
        for i, q in enumerate(questions)
    )
    return (
        """<!doctype html><meta charset=utf-8><title>Reader check</title>
    <style>body{max-width:680px;margin:4% auto;font:18px/1.5 system-ui;color:#193747}
    input,button,select{font:inherit;padding:8px}input{width:90%}</style>
    <h1>What did you take away?</h1><p>Review one deck first. Answer without presenter notes. Write “unsure” if necessary.
    Save your answers locally. This page sends nothing.</p><form>
    <label>Version <select name="version"><option>Live</option><option>Read</option></select></label>"""
        + prompts
        + """
    <p><label>What was difficult to understand?<br><input name="feedback"></label></p>
    <button>Download answers</button></form><output></output>
    <script>document.querySelector('form').onsubmit=e=>{e.preventDefault();
    let data=Object.fromEntries(new FormData(e.target)),a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
    a.download='answers-'+data.version+'.json';a.click();
    document.querySelector('output').textContent='Download requested. Verify the JSON in Downloads.';
    setTimeout(()=>URL.revokeObjectURL(a.href),5000)}</script>"""
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    spec = json.loads(args.spec.read_text(encoding="utf8"))
    live, read, notes = compile_pair(spec)
    folder = args.out
    folder.mkdir(parents=True, exist_ok=True)

    def save(name, value):
        (folder / name).write_text(
            (
                value
                if isinstance(value, str)
                else json.dumps(value, indent=2, ensure_ascii=False)
            ),
            encoding="utf8",
        )

    questions = spec["storyboard"]["questions"]
    save("Presenter.md", notes)
    save("Reader.html", reader_test(questions))
    save("Scoring-key.json", questions)
    for name, variant in (("Live", live), ("Read", read)):
        save(name + ".json", variant)
        path = folder / (name + ".json")
        report = critic_storyline.critique_storyline(path)
        save(name + "-critique.json", report)
        print(name, report["verdict"], report["partner_score"])
        for issue in report["issues"]:
            print(issue["severity"], issue["slide"], issue["message"])
        build_deck.build_from_spec(path, folder / (name + ".pptx"), None)


if __name__ == "__main__":
    main()
