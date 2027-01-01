"""Opt-in widescreen chart layouts. Compute in points, then convert once at draw time."""

from dataclasses import dataclass
from functools import lru_cache
import re
import math
import unicodedata

from PIL import ImageFont
from pptx.enum.text import PP_ALIGN
from pptx.util import Pt

if __package__:
    from . import time_series
else:
    import time_series

WIDTH, HEIGHT, MARGIN, GUTTER = 960, 540, 44, 32
CONTENT = WIDTH - 2 * MARGIN
SUPPORTED = ("line_chart", "waterfall", "chart_table")


def enabled(s):
    return "chart_layout" in s or "commentary" in s


def mode(s):
    choice = s.get("chart_layout", "commentary" if "commentary" in s else "full_width")
    if choice not in ("commentary", "full_width"):
        raise ValueError("Use chart_layout 'commentary' or 'full_width'")
    if s["type"] not in SUPPORTED:
        raise ValueError("Adaptive layouts support line_chart, waterfall and chart_table bars")
    if choice == "full_width" and "commentary" in s:
        raise ValueError("Remove commentary for full_width or choose the commentary layout")
    if choice == "commentary":
        blocks = s.get("commentary")
        if not isinstance(blocks, list) or not 1 <= len(blocks) <= 3:
            raise ValueError("Supply one to three commentary blocks")
        for block in blocks:
            if not isinstance(block, dict) or not all(
                isinstance(block.get(k), str) and block[k].strip() for k in ("heading", "body")
            ):
                raise ValueError("Each commentary block needs a heading and body")
    if s["type"] == "waterfall" and (s.get("axis_from") or s.get("bracket")):
        raise ValueError("Use the original waterfall layout for a broken axis or bracket")
    if s["type"] == "chart_table" and any(s.get(k) for k in (
        "table_columns", "table_rows", "callouts", "ref_line", "show_tracks"
    )):
        raise ValueError("Use the original chart_table layout for a table, tracks, references or callouts")
    return choice


@lru_cache(maxsize=32)
def _font(family, size, bold):
    # Use the target font when present. Offline CI may not have Office fonts.
    stem = family.lower().replace(" ", "")
    if bold:
        stem += {"arial": "bd", "aptos": "-bold"}.get(stem, "b")
    try:
        return ImageFont.truetype(stem + ".ttf", size * 2)
    except OSError:
        return None


def measure(text, family, size, bold=False):
    font = _font(family, size, bold)
    if font:
        return font.getlength(text) / 2
    try:            # the stored character widths of the deck's fonts, when the font file is not on this machine
        import kit
        return kit.bold_width(str(text), size, family) * .75 * (1 if bold else .93)
    except Exception:
        pass
    return size * sum(
        1 if unicodedata.east_asian_width(c) in "WF" or c in "MW@" else
        .29 if c in " il.,:!'" else .65 if c.isupper() else .55
        for c in text
    )


def wrap(text, family, width, size, bold=False):
    lines = []
    # Without the font file the widths are an estimate, so lines break a little earlier: a line broken here and
    # broken again by PowerPoint leaves one word alone on a line and pushes the text out of its box.
    room = .965 if _font(family, size, bold) else .90
    for paragraph in str(text).splitlines():
        line = ""
        for word in paragraph.split():
            trial = (line + " " + word).strip()
            if measure(trial, family, size, bold) > width * room:
                if not line or measure(word, family, size, bold) > width * room:
                    raise ValueError("Shorten an unbreakable word in the chart layout")
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
    return "\n".join(lines), len(lines) * size * 1.26


@dataclass(frozen=True)
class Frame:
    x: float
    y: float
    width: float
    height: float

    @property
    def emu(self):
        return tuple(Pt(v) for v in (self.x, self.y, self.width, self.height))


def plot_frame(kind, split, top, bottom, count, series_count=1):
    """Cap the plot's vertical stretch. Dense plots need more horizontal room."""
    width = (CONTENT - GUTTER) * .70 if split else CONTENT
    if count < 1:
        raise ValueError("Provide chart data")
    if kind == "line_chart":
        # Native frame includes ticks and category labels. Reserve a wider aspect
        # ratio for long histories. Never change the axis limits to fit a panel.
        ratio = 1.95 + min(.55, max(0, count - 8) * .045 + max(0, series_count - 5) * .04)
        cap = width / ratio
        if (width - 58) / count < 26:
            raise ValueError("Too many periods. Use full_width or split the history")
    elif kind == "waterfall":
        cap = min(width / 1.55, 84 + 1.7 * width / count)
    else:
        cap = min(width / 1.5, 70 + count * 84)
    height = min(bottom - top, cap)
    if height < (min(212, 60 + 50 * count) if kind == "chart_table" else 210):
        raise ValueError("Too little plot height. Shorten headings or notes or split the slide")
    if kind == "chart_table" and height / count < 32:
        raise ValueError("Too many bars for readable labels. Split the slide")
    return Frame(MARGIN, top + (bottom - top - height) / 2, width, height)


def text(api, slide, theme, x, y, width, value, size, color, bold=False, align=PP_ALIGN.LEFT, accent_phrases=None):
    written, h = wrap(value, theme["font"], width, size, bold)
    if h:
        api.add_text(slide, theme, Pt(x), Pt(y), Pt(width), Pt(h), written,
                     size=Pt(size), color=theme[color], bold=bold, align=align, line_spacing=1.,
                     accent_phrases=accent_phrases)
    return h


def commentary(api, slide, theme, blocks, left, top, bottom, focus=None):
    width = WIDTH - MARGIN - left
    for size in (20, 18):  # the two text sizes of a full-width chart slide
        items = []
        for block in blocks:
            h = wrap(block["heading"], theme["font"], width, size, True)
            b = wrap(block["body"], theme["font"], width, size)
            items.append((h, b))
        room = bottom - top - sum(h[1] + 9 + b[1] for h, b in items)
        if room >= 20 * (len(items) - 1):
            break
    else:
        raise ValueError("Commentary would overflow at 18 pt. Shorten it or split the slide")
    gap = min(64, room / max(1, len(items) - 1))
    for h, b in items:
        # Headings stay in ink. The accent belongs to the highlighted data and the words that name it.
        top += text(api, slide, theme, left, top, width, h[0], size, "ink", True,
                    accent_phrases=api.focus_phrases(focus, h[0])) + 9
        top += text(api, slide, theme, left, top, width, b[0], size, "ink",
                    accent_phrases=api.focus_phrases(focus, b[0])) + gap


def render(api, slide, theme, s, page, source):
    split = mode(s) == "commentary"
    width = (CONTENT - GUTTER) * .70 if split else CONTENT
    kind = s["type"]
    keys = []
    if kind == "line_chart":
        values, low, high = time_series.validate(s)
        count = len(s["categories"])
        if time_series.forecast_index(s) is not None:
            keys.append("F = forecast")
        if any(None in row for row in values):
            keys.append("Gaps indicate missing observations")
        if low > 0:
            keys.append(f"Scale starts at {time_series.fmt(low)}{s.get('unit', '')}")
    elif kind == "waterfall":
        count = len(s["steps"])
    else:
        count = len(s["bars"])

    # All positions belong to this pass. The legacy furniture resizer would
    # otherwise compress text boxes a second time without changing font size.
    y = 36 if api._PAGE.get("furniture") else 22
    # Keep the chart still across a reveal, even if only one headline wraps.
    deck = api._PAGE["deck"]
    siblings = [s]
    if deck.get("delivery") == "live" and s.get("id"):
        for ids in deck.get("reveal_groups", {}).values():
            if s["id"] in ids:
                siblings = [slide_spec for slide_spec in deck["slides"] if slide_spec.get("id") in ids]
                break
    # The title, the source line and the page number are the deck's own, so this slide starts where every other
    # slide starts and its title is the same size. (It used to set a larger title of its own, which wrapped to three
    # lines on screen and ran into the chart heading.)
    footer = s.get("source", source)
    slide.name = "chart_layout"      # its body text is set at 18 and 20 pt and wrapped here, so the screen pass leaves it alone
    api.add_chrome(slide, theme, s["title"], footer or "", page)
    y = api.BODY_TOP / 12700 + (14 if api._PAGE.get("furniture") else 0)
    if s.get("lead"):
        y += text(api, slide, theme, MARGIN, y, CONTENT, s["lead"], 18, "muted") + 12
    bottom = 500
    for field, size in (("footnote", 12.5), ("note", 18)):
        h = max(wrap(item.get(field) or "", theme["font"], CONTENT, size)[1] for item in siblings)
        if h:
            bottom -= h
            if s.get(field):
                text(api, slide, theme, MARGIN, bottom, CONTENT, s[field], size, "muted")
            bottom -= 10
    if bottom-y < 210:
        raise ValueError("Shorten title, lead or notes to leave room for the chart")
    if split:
        commentary(api, slide, theme, s["commentary"], MARGIN+width+GUTTER, y, bottom, focus=s)
    heading = s.get("chart_heading")
    if heading:
        y += text(api, slide, theme, MARGIN, y, width, heading, 20, "ink", True) + 6
    sub = "  ·  ".join(filter(None, [s.get("chart_subheading"), *keys]))
    if sub:
        y += text(api, slide, theme, MARGIN, y, width, sub, 18, "muted") + 5

    frame = plot_frame(kind, split, y + 7, bottom, count, len(s.get("series", [])))
    if kind == "line_chart":
        time_series.draw_chart(api, slide, theme, s, range(len(values)), values, low, high,
                              frame.x/72, frame.y/72, frame.width/72, frame.height/72, False, adaptive=True)
    elif kind == "waterfall":
        api.render_waterfall(slide, theme, s, page, source, frame=frame)
    else:
        bars(api, slide, theme, s, frame)


def bars(api, slide, theme, s, f):
    rows = api._ranked_rows(s)
    values = [time_series.finite(v) for _, v, _ in rows]
    high = time_series.finite(s.get("max_value", max(values)))
    if high < max(values):
        raise ValueError("max_value clips a bar")
    if s.get("native_chart"):
        if any("value_label" in b for b in s["bars"]):
            raise ValueError("Use shape bars for custom value_label text")
        chart = api.add_native_bar_chart(slide, theme, *f.emu, rows, high, s.get("highlight"),
                                         number_format=s.get("number_format")).chart
        chart.category_axis.tick_labels.font.size = Pt(18)
        chart.plots[0].data_labels.font.size = Pt(18)
        return
    label_w = max(measure(str(label), theme["font"], 18, True) for label, _, _ in rows) + 22
    value_w = max(measure(v, theme["font"], 18, True) for _, _, v in rows) + 20
    plot_w = f.width - label_w - value_w
    if plot_w < f.width * .45:
        raise ValueError("Shorten the bar labels or use full_width")
    step = f.height / len(rows)
    lo = min(0, min(values))
    scale = plot_w / (max(high, 0) - lo or 1)
    zero = f.x + label_w - lo * scale
    for i, (label, value, shown) in enumerate(rows):
        y = f.y + step * (i + .5)
        c = "accent" if label == s.get("highlight") else "bar_ctx"
        text(api, slide, theme, f.x, y-12, label_w-6, label, 18, "ink", c=="accent")
        end = zero + scale * value
        h = min(44, step * .54)
        if value:
            api.add_rect(slide, Pt(min(zero, end)), Pt(y-h/2), Pt(abs(end-zero)), Pt(h), theme[c])
        text(api, slide, theme, max(zero, end)+8, y-12, value_w-8, shown, 18, "ink", True)

def check_steps(theme, spec, frame, spans, decimals, api):
    slot = (frame.width - 30) / len(spans)
    for label, lo, hi, value, kind in spans:
        if kind not in ("start", "delta", "total") or not math.isfinite(value):
            raise ValueError("Waterfall needs finite start, delta or total values")
        number = api.format_value(value, spec, decimals, signed=(kind == "delta"))
        if (measure(number, theme["font"], 19, True) > slot * .82 or
                measure(label, theme["font"], 18, True) > slot * .91):
            raise ValueError("Waterfall labels are crowded. Use short units, full_width or fewer steps")


def signed_bridge(api, slide, theme, spec, frame, spans, decimals, low, high):
    """Preserve the zero crossing with editable marks and outside labels."""
    slot = (frame.width - 30) / len(spans)
    bar_width = min(slot * .63, frame.height * .40)
    scale = (frame.height - 95) / (high - low)

    named = api.waterfall_highlights(spec)

    def y(value):
        return frame.y + 44 + (high - value) * scale

    for i, (label, bottom, top, value, kind) in enumerate(spans):
        x = frame.x + 30 + slot * i
        color = "ink" if kind != "delta" else "accent" if str(label) in named else "muted"
        if top > bottom:
            api.add_rect(slide, Pt(x+(slot-bar_width)/2), Pt(y(top)),
                         Pt(bar_width), Pt(y(bottom)-y(top)), theme[color])
        number = api.format_value(value, spec, decimals, signed=kind != "total")
        text(api, slide, theme, x, y(top)-36, slot, number, 20, color, True, PP_ALIGN.CENTER)
        text(api, slide, theme, x, frame.y+frame.height-30, slot, label,
             18, "ink", True, PP_ALIGN.CENTER)
    api.add_rule(slide, Pt(frame.x+30), Pt(y(0)), Pt(frame.width-30), theme["ink"])
    text(api, slide, theme, frame.x, y(0)-11, 26, "0", 18, "muted")
