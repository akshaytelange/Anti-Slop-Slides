"""Drawing kit for the layout library.

Every layout is drawn with these few functions, as native PowerPoint shapes
that stay editable. Positions are in pixels on a 1280 x 720 page (16:9), so a
layout reads as plain numbers: x, y, width, height. Font sizes are in points.

No shadows, no gradients, one accent colour. Text that would not fit its box
is shrunk down to a floor size; if it still does not fit, the deck records a
warning so the caller can shorten the text or pick another layout.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_THEME_COLOR
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION, XL_TICK_MARK
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

W, H = 1280, 720
EMU_PER_PX = 12192000 / W
X0, X1 = 62, 1218          # left and right margins (0.65 in)
BODY_Y0, BODY_Y1 = 160, 664  # body area under the title and lead
BODY_TOP = BODY_Y0          # the usual start of the body; a slide with no lead starts higher (build_layouts.body_top)
BODY_W, BODY_H = X1 - X0, BODY_Y1 - BODY_Y0

# Type scale (points): four text sizes in a deck, the same four that chart
# slides from build_deck.py use. Secondary text is set apart by colour, not by
# a size of its own. Big figures use one of three display sizes.
T_TITLE, T_HEAD, T_BODY, T_CAPTION = 24, 15, 12.5, 10
T_SMALL = FLOOR = T_BODY
T_DISPLAY = (36, 48, 72, 96)
LEAD_TOP_ONE_LINE, LEAD_TOP_TWO_LINES = 84, 112   # where the line under the title starts
TITLE_TOP = 28        # px from the top edge to the top of every slide title
TITLE_LEADING = 1.04  # line spacing of a title; two lines end at about y = 95
GRID = 4  # every edge sits on a 4 px lattice; gaps between boxes are multiples of 8

THEMES_PATH = Path(__file__).resolve().parent.parent / "themes.json"
DEFAULT_THEME = "white_teal"
SIZES = (T_CAPTION, T_BODY, T_HEAD, T_TITLE) + T_DISPLAY  # every font size snaps to one of these


def snap(size: float) -> float:
    if 17 < size < 21:
        return T_HEAD  # a sub-heading never grows to the title size
    return min(SIZES, key=lambda v: (abs(v - size), v))


def gx(v: float) -> float:
    """Snap a horizontal position to the grid, measured from the left margin."""
    if v <= 0 or v >= W:
        return v  # full-bleed edges stay on the page edge
    return X0 + round((v - X0) / GRID) * GRID


def gy(v: float) -> float:
    return round(v / GRID) * GRID


def _mix(a: str, b: str, t: float) -> str:
    """Blend hex colour a towards b; t=0 gives a, t=1 gives b."""
    a, b = a.lstrip("#"), b.lstrip("#")
    return "".join(f"{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02X}" for i in (0, 2, 4))


def load_theme(name: str | None = None) -> dict:
    """Read a palette from themes.json and derive the tints the layouts need."""
    raw = json.loads(THEMES_PATH.read_text())[name or DEFAULT_THEME]
    c = {k: v.lstrip("#") for k, v in raw.items() if isinstance(v, str) and v.startswith("#")}
    bg, accent = c["bg"], c["accent"]
    return {
        "font": raw.get("font", "Calibri"),
        "page": bg, "ink": c["ink"], "muted": c["muted"], "line": c["rule"], "accent": accent,
        "card": c.get("card", "FFFFFF"),
        "panel": c.get("panel", c["track"]),          # quiet neutral panel
        "tint": c.get("tint", _mix(accent, bg, 0.86)),  # light accent panel
        "chip": c.get("chip", _mix(c["track"], bg, 0.35)),
        "grey": c.get("bar_ctx", "9A9A9A"),
        "alert": "991B1B", "amber": "B45309",
    }


def fit_h(need: float, share: float = 0.8) -> float:
    """Height for a row of boxes: as tall as the content needs, never less than
    a share of the body and never more than the body. Empty space then sits
    under the group, not inside each box."""
    return gy(min(BODY_H, max(BODY_H * share, need)))


def figure_width(txt: str, size: float) -> float:
    """Rough width in px of a bold figure on one line, in Calibri or Lato-like type."""
    em = 0.0
    for ch in str(txt):
        if ch.isdigit():
            em += 0.58
        elif ch in ".,:;'":
            em += 0.28
        elif ch == " ":
            em += 0.26
        elif ch in "mwMW%":
            em += 0.90
        elif ch in "il|!":
            em += 0.30
        elif ch.isupper() or ch in "₹£$€¥+-−–=<>~":
            em += 0.66
        else:
            em += 0.56
    return em * size * 96 / 72


def figure_size(txt: str, w_px: float, sizes=(96, 72, 48, 36)) -> int:
    """The largest display size at which a figure fits on one line with its unit.
    A figure is never broken or trimmed to keep it large: "£2.57m", "₹29.5 lakh"
    and "₹1,20,000" each stay whole and step down a size instead."""
    return next((sz for sz in sizes if figure_width(txt, sz) <= w_px), sizes[-1])


def est_lines(txt: str, w_px: float, size: float, bold: bool = False) -> int:
    """Rough line count for a paragraph in Calibri-like type."""
    per_line = max(1, (w_px * 0.75) / (size * (0.54 if bold else 0.50)))
    return max(1, math.ceil(len(txt) / per_line))


# Advance widths of Calibri Bold for the printable ASCII characters, in thousandths of an em
# (space first). A title's printed width is read from these, so a long title that still prints
# on one line is not taken for two.
_BOLD_W = "226326438498507729705233312312498498258306267430507507507507507507507507507507276276498498498463898606561529630488459637631267331547423874659676532686563473495653591906551520478325430325498498300494537418537503316474537246255480246813537538537537355399347537473745459474397344475344498"
# Arial Bold has its own widths (Helvetica shares them): one factor against Calibri is wrong by up to 5% either way,
# which is a whole word at the end of a title line.
_ARIAL_BOLD_W = "278333474556556889722238333333389584278333278278556556556556556556556556556556333333584584584611975722722722722667611778722278556722611833722778667778722667611722667944667667611333278333584556333556611556611556333611611278278556278889611611611611389556333611556778556556500389280389584"
_OWN_W = {"Arial": _ARIAL_BOLD_W, "Helvetica": _ARIAL_BOLD_W, "Liberation Sans": _ARIAL_BOLD_W}
WIDE_FONTS = {"Verdana": 1.25, "Tahoma": 1.1, "Segoe UI": 1.08}   # other fonts, as a factor against Calibri


def bold_width(txt: str, size_pt: float, font: str = "Calibri") -> float:
    """Printed width in px of bold text at a size in points (1 pt = 4/3 px on the 1280 px page)."""
    table = _OWN_W.get(font, _BOLD_W)
    em = sum(int(table[(ord(ch) - 32) * 3:(ord(ch) - 32) * 3 + 3]) if 32 <= ord(ch) < 127 else 560 for ch in txt) / 1000
    return em * size_pt * 4 / 3 * WIDE_FONTS.get(font, 1.0)


def bold_lines(txt: str, w_px: float, size_pt: float, font: str = "Calibri", slack: float = 0.995) -> int:
    """Lines a bold title takes in a box, wrapping at spaces as PowerPoint does. `slack` keeps a
    little of the width back, so a title within a hair of the edge is counted as wrapping."""
    room, lines, cur = w_px * slack, 1, ""
    for word in txt.split():
        trial = (cur + " " + word).strip()
        if cur and bold_width(trial, size_pt, font) > room:
            lines, cur = lines + 1, word
        else:
            cur = trial
    return lines


ASSUMED_MARK = "Illustrative figures: assumed, not measured."


def assumed_mark(assumed) -> str:
    """The footer mark of a slide with assumed figures. When the slide names them, the mark names
    them too, so the reader is not told that every figure on the slide is illustrative when one is."""
    figs = [str(it.get("figure") if isinstance(it, dict) else it or "").strip() for it in assumed] if isinstance(assumed, list) else []
    figs = [f for f in dict.fromkeys(figs) if f]
    named = "Assumed, not measured: " + ", ".join(figs) + "."
    return named if figs and len(figs) <= 4 and len(named) <= 80 else ASSUMED_MARK


_ECHO = re.compile(r"\b(illustrative|assumed (?:figure|number|value)s?|(?:figure|number|value)s? (?:are |is )?assumed|not (?:yet )?measured|made[- ]up)\b", re.I)


def without_assumed_echo(text: str) -> str:
    """The footer already carries the mark for assumed figures, so a note or source that says
    "illustrative figures" again is dropped: the reader is told once. A bracketed or trailing
    remark goes alone; a sentence that is only the remark goes whole."""
    text = re.sub(r"\s*[(\[][^()\[\]]*[)\]]", lambda m: "" if _ECHO.search(m.group(0)) and "NEEDED" not in m.group(0) else m.group(0), str(text))
    keep = []
    for sent in re.split(r"(?<=[.;])\s+", text):
        if _ECHO.search(sent):
            head = re.split(r",\s*(?=[^,]*$)", sent)[0] if "," in sent and not _ECHO.search(re.split(r",\s*(?=[^,]*$)", sent)[0]) else ""
            if head:
                keep.append(head.rstrip(".;") + ".")
            continue
        keep.append(sent)
    return " ".join(keep).strip()

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
# The states of work, drawn in the deck's own colour so a change of palette carries them. The further along, the
# darker: finished work is the darkest, work under way is lighter, planned work is an outline, and late work is red.
# None of them is the full accent, which stays free for the one element the title is about.
STATES = ("done", "in_progress", "planned", "late")
STATE_WORDS = {"done": "Done", "in_progress": "In progress", "planned": "Planned", "late": "Late"}
STATE_STYLE = {"done": {"fill": ("accent", -0.25), "line": None, "text": "FFFFFF"},
               "in_progress": {"fill": ("accent", 0.45), "line": None, "text": "ink"},
               "planned": {"fill": "card", "line": ("accent", -0.25), "text": "ink"},
               "late": {"fill": "alert", "line": None, "text": "FFFFFF"}}


def state_of(value):
    """The state a spec names, or None. Accepts a few everyday spellings."""
    word = str(value or "").strip().lower().replace("-", "_").replace(" ", "_")
    word = {"complete": "done", "completed": "done", "live": "done", "ongoing": "in_progress", "under_way": "in_progress",
            "wip": "in_progress", "not_started": "planned", "to_do": "planned", "delayed": "late", "overdue": "late",
            "slipped": "late"}.get(word, word)
    return word if word in STATES else None


def contrast_ratio(a: str, b: str) -> float:
    """WCAG contrast of two hex colours."""
    def lum(h):
        h = str(h).lstrip("#")
        if len(h) != 6:
            return 0.0
        ch = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        ch = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in ch]
        return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def red_like(hex_colour: str) -> bool:
    """True for a colour a reader would call red: it cannot also stand for finished work beside late work."""
    import colorsys
    h = str(hex_colour).lstrip("#")
    if len(h) != 6:
        return False
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, sat = colorsys.rgb_to_hls(r, g, b)
    return (hue <= 0.055 or hue >= 0.93) and sat >= 0.4 and 0.15 <= light <= 0.75


def ramp(i, n, light=0.7, dark=0.0, accent=None):
    """Step i of n (from 0) on a scale from a light to a dark shade of the deck's colour: the order of the work,
    with the furthest stage the darkest. Returns (fill, text colour)."""
    b = light if n <= 1 else light + (dark - light) * i / (n - 1)
    ink = "FFFFFF" if b <= 0.2 else "ink"
    if accent and red_like(accent):
        # In a red deck red means late, so a scale of progress runs in the text colour instead (see state_style).
        b = max(0.0, 0.1 + 0.75 * (1 - (i / (n - 1) if n > 1 else 1)))
        return ("ink", round(b, 2)), ("FFFFFF" if b <= 0.35 else "ink")
    if accent and ink == "FFFFFF":          # white only where it can be read on this deck's colour
        h = str(accent).lstrip("#")
        rgb = [int(h[k:k + 2], 16) for k in (0, 2, 4)] if len(h) == 6 else [0, 0, 0]
        shade = [v + (255 - v) * b if b > 0 else v * (1 + b) for v in rgb]
        if contrast_ratio("".join(f"{int(v):02X}" for v in shade), "FFFFFF") < 3:
            ink = "ink"
    return ("accent", round(b, 2)), ink


FIXED = {"alert", "amber"}  # meaning-carrying colours that must not change with the palette


def clean_paras(paras) -> list:
    """Paragraphs as lists of (text, options) runs. A number written where a text is expected
    ("number": 5) is drawn as that number, and a null as nothing, so a small slip in the spec
    does not stop the build."""
    def word(v):
        return "" if v is None else (v if isinstance(v, str) else str(v))
    paras = paras if isinstance(paras, list) else [paras]
    out = []
    for p in paras:
        if isinstance(p, list):
            out.append([(word(r[0]), r[1] if len(r) > 1 and isinstance(r[1], dict) else {}) if isinstance(r, (list, tuple)) and r else (word(r), {}) for r in p])
        else:
            out.append([(word(p), {})])
    return out


LOGO_TOP, LOGO_H, LOGO_MAX_W, LOGO_GAP = 20, 40, 168, 24   # px: the logo's box at the top right, and the clear space beside it


def logo_of(spec: dict | None, base: Path | None = None) -> dict | None:
    """The deck's logo, from the spec: "logo" is a picture file, or {"file", "height"} (24 to 56 px, 40 when left
    out). Returns its path and its box in px: right edge on the right margin, top 20 px under the page edge, so it
    stands beside the first line of the title. The title's box ends a clear gap before it (Deck.title_w and
    build_deck.add_chrome), so a long title wraps to a second line and never runs into the logo. The file is the
    user's own and stays outside the skill's folder."""
    raw = (spec or {}).get("logo")
    if not raw:
        return None
    raw = {"file": raw} if isinstance(raw, str) else dict(raw)
    f = Path(str(raw.get("file") or ""))
    if not f.is_absolute():
        f = (base or Path.cwd()) / f
    if not f.is_file():
        raise ValueError(f"deck \"logo\": no picture at {f}. Give a PNG or JPEG file, by a path from the spec's folder.")
    h = raw.get("height", LOGO_H)
    if not isinstance(h, (int, float)) or isinstance(h, bool) or not 24 <= h <= 56:
        raise ValueError("deck \"logo\": \"height\" is 24 to 56 px (40 when left out); a taller logo would stand in the title's second line.")
    from PIL import Image
    with Image.open(f) as im:
        pw, ph = im.size
    w = h * pw / max(ph, 1)
    if w > LOGO_MAX_W:
        w, h = LOGO_MAX_W, LOGO_MAX_W * ph / max(pw, 1)
    return {"path": str(f), "x": X1 - w, "y": LOGO_TOP + (LOGO_H - h) / 2 if h < LOGO_H else LOGO_TOP, "w": w, "h": h}


def title_width(logo: dict | None) -> float:
    """Width in px of the title's box: the body width, less the logo and a clear gap when the deck has a logo."""
    return BODY_W - (math.ceil(logo["w"]) + LOGO_GAP if logo else 0)


class Deck:
    """Colours are linked to the PowerPoint theme, not fixed codes, so Design >
    Variants > Colors recolours every slide. The deck's own palette and font are
    written into the file as a named theme. With a firm template (`prs` given and
    `own_scheme=False`) the template's palette and fonts are used as they are."""

    def __init__(self, theme: str | None = None, prs=None, own_scheme: bool = True):
        self.t = load_theme(theme)
        self.theme_name = theme or DEFAULT_THEME
        self.prs = prs or Presentation()
        if prs is None:
            self.prs.slide_width, self.prs.slide_height = Emu(12192000), Emu(6858000)
        self.warnings: list[str] = []
        self._n = 0
        self.assumed_ok = False   # set by the builder when the person asked for assumed figures
        self.logo = None          # set by settings(): the deck's logo and its box
        self.show_sources = True  # set by settings(): "source_lines": false leaves the "Source: ..." text off the slides
        tinted_page = self.t["page"].upper() != self.t["card"].upper()
        base = MSO_THEME_COLOR.BACKGROUND_2 if tinted_page and own_scheme else MSO_THEME_COLOR.BACKGROUND_1
        A1, BG1 = MSO_THEME_COLOR.ACCENT_1, MSO_THEME_COLOR.BACKGROUND_1
        # name -> (theme colour, brightness). Brightness > 0 is lighter, < 0 darker.
        self.link = {
            "page": (base, 0), "card": (BG1, 0), "FFFFFF": (BG1, 0),
            "ink": (MSO_THEME_COLOR.TEXT_1, 0), "muted": (MSO_THEME_COLOR.TEXT_2, 0),
            "line": (base, -0.15), "panel": (base, -0.05), "chip": (base, -0.05), "grey": (BG1, -0.35),
            "accent": (A1, 0), "tint": (A1, "tint"),
        }
        if own_scheme:
            self._write_scheme()

    def settings(self, spec: dict | None, base: Path | None = None):
        """Deck-wide choices from the spec that every slide follows: the logo and whether source lines are shown."""
        self.logo = logo_of(spec, base)
        self.show_sources = (spec or {}).get("source_lines") is not False
        return self

    def title_w(self) -> float:
        return title_width(getattr(self, "logo", None))

    def _write_scheme(self):
        """Store this deck's palette and font as the file's theme."""
        part = self.prs.slide_masters[0].part.part_related_by(RT.THEME)
        root = etree.fromstring(part.blob)
        t = self.t
        tinted_page = t["page"].upper() != t["card"].upper()
        scheme = {"dk1": t["ink"], "lt1": t["card"], "dk2": t["muted"], "lt2": t["page"] if tinted_page else t["panel"],
                  "accent1": t["accent"], "accent2": t["grey"], "accent3": _mix(t["accent"], "FFFFFF", 0.45),
                  "accent4": t["amber"], "accent5": t["alert"], "accent6": _mix(t["ink"], "FFFFFF", 0.35)}
        clr = root.find(f".//{{{A_NS}}}clrScheme")
        clr.set("name", self.theme_name)
        for key, hexval in scheme.items():
            el = clr.find(f"{{{A_NS}}}{key}")
            for child in list(el):
                el.remove(child)
            etree.SubElement(el, f"{{{A_NS}}}srgbClr").set("val", hexval.upper())
        fonts = root.find(f".//{{{A_NS}}}fontScheme")
        fonts.set("name", self.theme_name)
        for kind in ("majorFont", "minorFont"):
            fonts.find(f"{{{A_NS}}}{kind}/{{{A_NS}}}latin").set("typeface", t["font"])
        part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)

    def paint(self, color_format, name):
        """Set a colour by name. Theme-linked unless it is a fixed meaning colour or a raw hex code."""
        if isinstance(name, tuple):
            theme_color, brightness = self.link[name[0]][0], name[1]
        elif name in self.link:
            theme_color, brightness = self.link[name]
        else:
            color_format.rgb = RGBColor.from_string(self.t.get(name, name))
            return
        color_format.theme_color = theme_color
        if brightness == "tint":
            # A pale, calm version of the accent: much lighter and less saturated,
            # so any palette picked in PowerPoint gives a quiet panel colour.
            color_format.brightness = 0.88
            sat = etree.Element(qn("a:satMod"))
            sat.set("val", "45000")
            color_format._color._xClr.insert(0, sat)
        elif brightness:
            color_format.brightness = brightness
            if isinstance(name, tuple) and brightness > 0:
                # A lighter shade of a strong colour turns neon unless it is also calmer.
                sat = etree.Element(qn("a:satMod"))
                sat.set("val", "60000")
                color_format._color._xClr.insert(0, sat)

    def link_fixed_colours(self):
        """Slides drawn by build_deck.py use fixed colour codes. Point the ones
        that match this deck's accent, ink and muted text at the theme instead,
        so the Colors dropdown recolours chart and table slides as well."""
        t = self.t
        for slide in self.prs.slides:
            # A rule under the title appears only on chart slides; without it
            # every slide in a mixed deck has the same header.
            for sh in list(slide.shapes):
                if sh.shape_type == 1 and sh.height <= self.E(3) and sh.width > self.E(BODY_W * 0.9) and sh.top < self.E(140):
                    sh._element.getparent().remove(sh._element)
        swap = {t["accent"].upper(): "accent1", t["ink"].upper(): "tx1", t["muted"].upper(): "tx2"}
        for slide in self.prs.slides:
            roots = [slide._element] + [sh.chart._chartSpace for sh in slide.shapes if getattr(sh, "has_chart", False)]
            for root in roots:
                for el in root.iter(qn("a:srgbClr")):
                    to = swap.get((el.get("val") or "").upper())
                    if to:
                        el.tag = qn("a:schemeClr")
                        el.set("val", to)

    def draw_on(self, slide, n: int):
        """Prepare a slide made elsewhere (for example by build_deck.py) for a layout."""
        self._n = n
        f = slide.background.fill
        f.solid()
        self.paint(f.fore_color, "page")
        return slide

    mode = "read"

    def advise(self, msg: str):
        """Something a layout noticed while drawing that the author should look at (an area left empty, for example)."""
        self.warnings.append(f"slide {self._n}: {msg}")

    # ---- basics -------------------------------------------------------
    def E(self, px: float) -> Emu:
        return Emu(int(px * EMU_PER_PX))

    def slide(self):
        s = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        f = s.background.fill
        f.solid()
        self.paint(f.fore_color, "page")
        self._n += 1
        return s

    @staticmethod
    def _flat(sh):
        st = sh._element.find(qn("p:style"))
        if st is not None:
            sh._element.remove(st)

    def box(self, s, x, y, w, h, fill="card", line=None, radius=8, shape=MSO_SHAPE.ROUNDED_RECTANGLE, lw=0.75):
        if radius == 0 and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            shape = MSO_SHAPE.RECTANGLE
        if shape != MSO_SHAPE.OVAL and w >= 24 and h >= 24:
            # Snap both edges, not the size, so boxes that share an edge still do.
            x, y, w, h = gx(x), gy(y), gx(x + w) - gx(x), gy(y + h) - gy(y)
        sh = s.shapes.add_shape(shape, self.E(x), self.E(y), self.E(w), self.E(h))
        if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
            sh.adjustments[0] = min(0.5, radius / min(w, h))
        if fill:
            sh.fill.solid()
            self.paint(sh.fill.fore_color, fill)
            # Remembered in drawing order, so text can tell whether it stands on the deck's colour or on a card laid over it.
            self._fills = getattr(self, "_fills", [])[-600:] + [(s, sh, x, y, w, h, fill == "accent")]
        else:
            sh.fill.background()
        if line:
            self.paint(sh.line.color, line)
            sh.line.width = Pt(lw)
        else:
            sh.line.fill.background()
        self._flat(sh)
        return sh

    def text(self, s, x, y, w, h, paras, size=T_BODY, color="ink", bold=False, align="l", anchor="t",
             shape=None, pad=0, floor=None, gap=0, fit=True, snap_grid=True, wrap=True, spacing=None):
        """paras: a string, or a list of paragraphs. A paragraph is a string or
        a list of (text, {bold, color, size}) runs. Shrinks to fit the box."""
        paras = clean_paras(paras)
        size = snap(size)
        paras = [[(t, {**o, "size": snap(o["size"])} if "size" in o else o) for t, o in p] for p in paras]
        if snap_grid and shape is None and w >= 24 and h >= 16:
            x, y, w, h = gx(x), gy(y), gx(x + w) - gx(x), gy(y + h) - gy(y)
        floor = min(size, floor or (FLOOR if size >= FLOOR else size))
        inner_w, scale = w - 2 * pad, 1.0
        if fit and h > 0:
            while True:
                need = 0.0
                for p in paras:
                    sz = max((o.get("size", size) for _, o in p), default=size) * scale
                    b = any(o.get("bold", bold) for _, o in p)
                    need += est_lines("".join(t for t, _ in p), inner_w, sz, b) * sz * 1.2 / 0.75 + gap / 0.75
                if need <= h + 2 or size * scale <= floor:
                    break
                scale -= 0.04
            if need > h + 6 and all(any(o.get("bold", bold) for _, o in p) for p in paras):
                # Bold text is counted again from the letters' real widths before a warning is given: the rough
                # count takes a heading that prints on two lines for three, and warned where the picture fits.
                font = self.t.get("font", "Calibri")
                need = sum(bold_lines("".join(t for t, _ in p), inner_w, max((o.get("size", size) for _, o in p), default=size) * scale, font, slack=0.97)
                           * max((o.get("size", size) for _, o in p), default=size) * scale * 1.2 / 0.75 + gap / 0.75 for p in paras)
            if need > h + 6:
                snippet = "".join(t for t, _ in paras[0])[:40]
                self.warnings.append(f"slide {self._n}: text may overflow its box: \"{snippet}...\"")
        on_pale = self._on_pale_accent(s, shape, x + w / 2, y + h / 2)
        sh = shape or s.shapes.add_textbox(self.E(x), self.E(y), self.E(w), self.E(h))
        if fit and shape is None and h > 0 and not any("size" in o for p in paras for _, o in p):
            # Remembered for level_text: texts of one kind (one column of row names, one row of headings) that each
            # shrank alone end at different sizes, and are then set at the smallest of them.
            kind = (size, bool(bold or any(o.get("bold") for p in paras for _, o in p)), str(color), align)
            used = snap(max(min(size, floor), size * scale))
            getattr(self, "_kinds", None) is None and setattr(self, "_kinds", [])
            self._kinds.append((self._n, kind + ("col", round(x), round(w), round(h)), kind + ("row", round(y), round(h)), sh, used))
        tf = sh.text_frame
        tf.word_wrap = wrap   # a big figure is set with wrap=False, so its unit never drops to a second line
        tf.margin_left = tf.margin_right = self.E(pad)
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        for i, para in enumerate(paras):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}[align]
            if gap and i:
                p.space_before = Pt(gap)
            if spacing:
                p.line_spacing = spacing
            for t, o in para:
                r = p.add_run()
                r.text = str(t)
                f = r.font
                f.name = "+mn-lt"  # the theme's body font, so Design > Fonts works too
                want = o.get("size", size)
                f.size = Pt(snap(max(min(want, floor), want * scale)))
                f.bold = o.get("bold", bold)
                ink = o.get("color", color)
                if ink == "accent" and not on_pale and self._pale_accent():
                    ink = ("accent", -0.5)     # a pale brand colour cannot be read as text on white: its dark shade can
                self.paint(f.color, "ink" if on_pale and ink == "FFFFFF" else ink)
        return sh

    def level_text(self) -> int:
        """Texts of one kind on the slide just drawn take one size: the smallest any of them needed.

        Each text shrinks to fit its own box, so five row names could print at three sizes because one of them was
        long. A kind is the texts that asked for the same size, weight and colour and stand in one column (same left
        edge, width and height) or one row (same top and height). Returns how many texts were changed."""
        mine = [k for k in getattr(self, "_kinds", []) if k[0] == self._n]
        self._kinds = []
        changed = 0
        for which in (1, 2):
            groups: dict = {}
            for rec in mine:
                groups.setdefault(rec[which], []).append(rec)
            for g in groups.values():
                least = min(r[4] for r in g)
                if len(g) < 2 or all(r[4] == least for r in g):
                    continue
                for n, rec in enumerate(mine):
                    if rec in g and rec[4] != least:
                        for para in rec[3].text_frame.paragraphs:
                            for run in para.runs:
                                run.font.size = Pt(least)
                        mine[n] = rec[:4] + (least,)
                        changed += 1
        return changed

    def _pale_accent(self) -> bool:
        t = getattr(self, "t", None)
        return isinstance(t, dict) and contrast_ratio(t.get("accent", "000000"), "FFFFFF") < 3

    def _on_pale_accent(self, s, shape, cx, cy) -> bool:
        """White text is the rule on the deck's colour. On a pale one (a yellow, a light green) white cannot be read,
        so text that stands on an accent box is drawn dark there."""
        if not self._pale_accent():
            return False
        on = False
        for slide, sh, x, y, w, h, accent in getattr(self, "_fills", []):
            if slide is s and sh is shape:
                return accent
            if slide is s and shape is None and x <= cx <= x + w and y <= cy <= y + h:
                on = accent              # the box drawn last at this point is the one the text stands on
        return on

    def tbox(self, s, x, y, w, h, paras, fill="card", line="line", size=T_SMALL, color="ink", align="l",
             pad=16, bold=False, radius=8, anchor="m", gap=0):
        """A box with text inside it."""
        b = self.box(s, x, y, w, h, fill=fill, line=line, radius=radius)
        self.text(s, x, y, w, h - 8, paras, size=size, color=color, align=align, anchor=anchor, bold=bold,
                  shape=b, pad=pad, gap=gap)
        return b

    def line(self, s, x1, y1, x2, y2, color="line", w=0.75, dash=False, arrow=False):
        x1, y1, x2, y2 = gx(x1), gy(y1), gx(x2), gy(y2)
        c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, self.E(x1), self.E(y1), self.E(x2), self.E(y2))
        self.paint(c.line.color, color)
        c.line.width = Pt(w)
        self._flat(c)
        ln = c.line._get_or_add_ln()
        if dash:
            etree.SubElement(ln, qn("a:prstDash")).set("val", "dash")
        if arrow:
            t = etree.SubElement(ln, qn("a:tailEnd"))
            t.set("type", "triangle"); t.set("w", "med"); t.set("len", "med")
        return c

    def arrow(self, s, x1, y1, x2, y2, color="muted", w=1.25, dash=False):
        return self.line(s, x1, y1, x2, y2, color=color, w=w, dash=dash, arrow=True)

    def circle(self, s, cx, cy, r, label="", fill="accent", color="FFFFFF", size=T_SMALL, line=None):
        c = self.box(s, cx - r, cy - r, 2 * r, 2 * r, fill=fill, line=line, shape=MSO_SHAPE.OVAL, lw=1.25)
        if label != "":
            self.text(s, 0, 0, 2 * r, 2 * r, str(label), size=size, color=color, bold=True, align="c",
                      anchor="m", shape=c, fit=False)
        return c

    def shown(self, size: float) -> float:
        """The size a text asked for at `size` is drawn at in this version of the deck."""
        return snap(size)

    def one_line_size(self, txt, w, sizes, bold=False) -> float:
        """The first of `sizes` at which the text stays on one line in a width w, and the last when none does.
        For a cell that must not wrap, such as a date or a placeholder."""
        return next((sz for sz in sizes if est_lines(str(txt), w, self.shown(sz), bold) == 1), sizes[-1])

    def pill_w(self, label, least=64, size=T_CAPTION):
        """The width a pill needs for its label."""
        return max(least, math.ceil((len(str(label)) * size * 0.78 + 32) / 8) * 8)

    def pill(self, s, x, y, label, fill="accent", color="FFFFFF", h=24, size=T_CAPTION, w=None, line=None):
        label = "" if label is None else str(label)
        w = w or max(64, len(label) * size * 0.78 + 32)
        p = self.box(s, x, y, w, h, fill=fill, radius=h / 2, line=line)
        self.text(s, 0, 0, w, h, label, size=size, color=color, bold=True, align="c", anchor="m", shape=p, fit=False)
        return p

    def chevron(self, s, x, y, w, h, label, fill="accent", color="FFFFFF", first=False, size=T_HEAD, overlap=0):
        """An arrow step. The label sits in its own text box inside the arrow,
        so neighbouring arrows can interlock without their labels overlapping."""
        sh = self.box(s, x, y, w, h, fill=fill, shape=MSO_SHAPE.PENTAGON if first else MSO_SHAPE.CHEVRON)
        sh.adjustments[0] = min(0.5, 0.32 * h / w * 1.6)
        notch = 0.32 * h
        lx = x + (8 if first else notch + 4)
        self.text(s, lx, y, x + w - notch - overlap - 4 - lx, h, label, size=size, color=color, bold=True,
                  align="c", anchor="m", floor=FLOOR)
        return sh

    def card(self, s, x, y, w, h, heading=None, fill="card", line="line"):
        """A bordered card. Returns the y where its content starts."""
        self.box(s, x, y, w, h, fill=fill, line=line)
        if not heading:
            return y + 16
        self.text(s, x + 24, y + 16, w - 48, 24, heading, size=T_HEAD, color="ink", bold=True)
        return y + 56

    @staticmethod
    def bullets_need(items, w, size=T_BODY) -> float:
        """Height a bullet list takes at its natural spacing."""
        if not items:
            return 0.0
        return len(items) * (max(est_lines(str(i), w - 16, size) for i in items) * size * 1.65 + 22)

    @staticmethod
    def bullets_step(lists, w, size=T_BODY) -> float:
        """One natural row height for several lists drawn side by side, so their rows line up across cards."""
        items = [i for lst in lists for i in (lst or []) if i != ""]
        return (max(est_lines(str(i), w - 18, size) for i in items) * size * 1.65 + 22) if items else 0.0

    def bullets(self, s, x, y, w, h, items, size=T_BODY, color="ink", spread=1.0, step=None):
        """Evenly spaced bullet points inside a height h. size="auto" uses the
        larger reading size when the list fits at it, so a short list does not
        sit small in a large box. spread lets a short list open up to that many
        times its natural spacing, so it fills a box that has grown to the body height.
        step is the natural row height when it is shared with the lists beside this one (bullets_step)."""
        if not items:
            return
        if size == "auto":
            size = T_HEAD if self.bullets_need(items, w, T_HEAD) <= h else T_BODY
        natural = step or (max(est_lines(str(i), w - 18, size) for i in items) * size * 1.65 + 22)
        step = min(h / len(items), natural * spread)
        for i, it in enumerate(items):
            if it == "":
                continue
            yy = y + i * step
            self.box(s, x, yy + size * 0.62, 6, 6, fill="muted", shape=MSO_SHAPE.OVAL)
            self.text(s, x + 16, yy, w - 16, step - 8, it, size=size, color=color)

    title_pt = T_TITLE

    def title_lines(self, c) -> int:
        title = str(c.get("title", "")) + (f" ({c['part']})" if c.get("part") else "")
        # By the title's printed width, not its character count: at 24 pt a line holds about 85
        # characters of ordinary words, and a count of 66 started the body a line too low.
        return bold_lines(title, self.title_w(), self.title_pt, self.t.get("font", "Calibri") if isinstance(getattr(self, "t", None), dict) else "Calibri")

    def header(self, s, c):
        """Every slide starts with its action title; an optional lead sits
        under it. Nothing goes above the title."""
        # Every title starts at the same place, on every slide and in both versions: anchored to
        # the top of a fixed box, so a second line grows downward and the first line never moves.
        # Chart slides from build_deck.py use the same start (TITLE_TOP).
        # A list that continues on a second slide keeps its title and says which part this is.
        title = c["title"] + (f" ({c['part']})" if c.get("part") else "")
        self.text(s, X0, TITLE_TOP, self.title_w(), 40 if self.title_lines(c) == 1 else 72, title, size=T_TITLE, bold=True, floor=T_TITLE, anchor="t", snap_grid=False,
                  fit=False, spacing=TITLE_LEADING)
        logo = getattr(self, "logo", None)
        if logo:
            # Same box on every slide; the title's box ends before it, so the two never touch.
            s.shapes.add_picture(logo["path"], self.E(logo["x"]), self.E(logo["y"]), self.E(logo["w"]), self.E(logo["h"])).name = "logo"
        if c.get("lead"):
            # The line under the title belongs to the title: close under a one-line title, and a
            # line lower under a two-line one so the two never touch.
            self.text(s, X0, LEAD_TOP_ONE_LINE if self.title_lines(c) == 1 else LEAD_TOP_TWO_LINES, BODY_W, 24, c["lead"], size=T_BODY, color="muted")   # one line: a lead holds 120 characters
        self.footer(s, c)

    FOOT_CHARS = 200   # what the footer line holds in the pre-read (one line at the caption size)

    def footer(self, s, c):
        note, src = c.get("note"), re.sub(r"^\s*sources?\s*:\s*", "", str(c.get("source") or ""), flags=re.I)
        if c.get("assumed"):   # the mark below says it once
            note, src = without_assumed_echo(note or ""), without_assumed_echo(src)
        if not getattr(self, "show_sources", True):
            src = ""     # the person chose a deck without source lines; notes and the mark for assumed figures stay
        bits = [b for b in (note, ("Source: " + src) if src else None) if b]
        paras = []
        if c.get("assumed"):
            # Assumed figures are named as such on the slide itself, in both versions, ahead of the source.
            paras.append((assumed_mark(c["assumed"]) + "  ", {"bold": True, "color": "ink"}))
        if bits:
            paras.append(("  ".join(bits), {}))
        if paras:
            whole = "".join(t for t, _ in paras)
            size = 12 if self.mode == "present" else T_CAPTION
            two = est_lines(whole, BODY_W - 80, size) > 1
            # A second line grows upward into the gap under the body, never off the page.
            y, h = (668, 44) if two and self.mode == "present" else ((672, 36) if two else (680, 28))
            self.text(s, X0, y, BODY_W - 80, h, [paras], size=T_CAPTION, color="muted", floor=9, snap_grid=False)
        self.text(s, X1 - 60, 684, 60, 16, str(self._n), size=T_CAPTION, color="muted", align="r", fit=False)

    def row_tag(self, s, x1, y, text, width=360):
        """Why a row is marked, written at the top right of its band. A mark with no stated reason reads as decoration."""
        if str(text or "").strip():
            self.text(s, x1 - width - 12, y + 4, width, 18, [[(str(text).strip(), {"bold": True})]], size=T_CAPTION, color="accent",
                      align="r", anchor="m", fit=False)

    def state_box(self, s, x, y, w, h, state, radius=0):
        """One bar or mark in the colour of its state."""
        st = self.state_style(state)
        return self.box(s, x, y, w, h, fill=st["fill"], line=st["line"], radius=radius, lw=1.25 if st["line"] else 0.75)

    def state_style(self, state):
        """The look of one state in this deck. In a deck whose own colour is a red, finished work in that colour
        could not be told from late work, so there the scale runs in the text colour and red stays for late alone."""
        if state != "late" and red_like(self.t.get("accent", "")):
            return {"done": {"fill": "ink", "line": None, "text": "FFFFFF"},
                    "in_progress": {"fill": ("ink", 0.55), "line": None, "text": "ink"},
                    "planned": {"fill": "card", "line": "ink", "text": "ink"}}[state]
        return STATE_STYLE[state]

    def state_key(self, s, x, y, states, words=None, size=None):
        """The key for the states a slide uses, in the order of the work. Returns the x where it ends."""
        size = size or T_CAPTION
        for st in [k for k in STATES if k in states]:
            self.state_box(s, x, y + 5, 28, 14, st)
            txt = str((words or {}).get(st) or STATE_WORDS[st])
            tw = bold_width(txt, self.shown(size)) + 12
            self.text(s, x + 36, y, tw, 24, txt, size=size, color="muted", anchor="m", fit=False)
            x += 36 + tw + 12
        return x

    def bar_chart(self, s, x, y, w, h, cats, vals, highlight=0, fmt="0", horizontal=True):
        """A native, editable bar chart: one accent bar, the rest in a light, calm shade of the deck's own colour,
        so the bars that give the context follow a change of theme as well."""
        quiet = ramp(0, 1, light=0.6, accent=self.t.get("accent"))[0]
        cd = CategoryChartData()
        cd.categories = cats
        cd.add_series("Value", vals)
        kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
        ch = s.shapes.add_chart(kind, self.E(x), self.E(y), self.E(w), self.E(h), cd).chart
        ch.has_legend = ch.has_title = False
        ch.font.name, ch.font.size = "+mn-lt", Pt(T_BODY)
        self.paint(ch.font.color, "ink")
        va, ca = ch.value_axis, ch.category_axis
        va.visible = False
        va.has_major_gridlines = False
        low = min([v for v in vals if isinstance(v, (int, float))] or [0])
        # Bars below zero are drawn. Their value labels stand beyond the bar's end, where the category
        # names also are, so the scale runs a quarter of its span past the lowest value to keep the two apart.
        high = max([v for v in vals if isinstance(v, (int, float))] or [0])
        va.minimum_scale = 0 if low >= 0 else low - 0.28 * (max(high, 0) - low)
        ca.reverse_order = horizontal
        self.paint(ca.format.line.color, "line")
        ca.major_tick_mark = XL_TICK_MARK.NONE
        ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
        pl = ch.plots[0]
        pl.gap_width = 55
        pl.has_data_labels = True
        dl = pl.data_labels
        dl.number_format, dl.number_format_is_linked = fmt, False
        dl.position = XL_LABEL_POSITION.OUTSIDE_END
        dl.font.size, dl.font.bold = Pt(T_BODY), True
        ser = pl.series[0]
        ser.invert_if_negative = False
        for i in range(len(vals)):
            pt = ser.points[i]
            pt.format.fill.solid()
            self.paint(pt.format.fill.fore_color, "accent" if i == highlight else quiet)
        return ch

    def picture(self, s, x, y, w, h, path=None, need="image", fill=False):
        """Place a picture scaled to fit, or a marked space that says what is
        missing. fill=True crops the picture to cover the whole area instead."""
        if fill and path and Path(path).exists():
            pic = s.shapes.add_picture(str(path), self.E(x), self.E(y))
            want, have = w / h, pic.width / pic.height
            if have > want:   # too wide: crop the sides
                cut = (1 - want / have) / 2
                pic.crop_left = pic.crop_right = cut
            else:             # too tall: crop top and bottom
                cut = (1 - have / want) / 2
                pic.crop_top = pic.crop_bottom = cut
            pic.left, pic.top, pic.width, pic.height = self.E(x), self.E(y), self.E(w), self.E(h)
            return pic
        if path and Path(path).exists():
            pic = s.shapes.add_picture(str(path), self.E(x), self.E(y))
            k = min(self.E(w) / pic.width, self.E(h) / pic.height)
            pic.width, pic.height = int(pic.width * k), int(pic.height * k)
            pic.left = self.E(x) + (self.E(w) - pic.width) // 2
            pic.top = self.E(y) + (self.E(h) - pic.height) // 2
            return pic
        b = self.box(s, x, y, w, h, fill="chip", line="muted", radius=6)
        etree.SubElement(b.line._get_or_add_ln(), qn("a:prstDash")).set("val", "dash")
        self.text(s, 0, 0, w, h, f"[IMAGE NEEDED: {need}]", size=T_BODY, color="muted", align="c", anchor="m",
                  shape=b, pad=20)
        return b

    def save(self, path):
        self.prs.save(str(path))
        return path
