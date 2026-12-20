import pytest
from pptx import Presentation
from pptx.util import Inches

import build_deck as b


def build(kind, **fields):
    p = Presentation()
    p.slide_width = b.SLIDE_W
    s = p.slides.add_slide(p.slide_layouts[6])
    b.RENDERERS[kind](s, b.load_theme("neutral_slate"),
                      {"title": "Review the pilot", **fields}, 1, "Source: Synthetic")
    return s.shapes


def test_two_line_cover_clears_rule():
    title, rule, subtitle = build("cover", title="Shift weekend dispatch to West within the current budget",
                                  subtitle="Monthly steering review")
    assert title.height > Inches(1.4)
    assert title.top + title.height < rule.top < subtitle.top
