from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches
from fix_deck import fix_deck


def test_preserve_edge_content(tmp_path):
    p = Presentation()
    slide = p.slides.add_slide(p.slide_layouts[6])
    for kind, text in [(MSO_SHAPE.RECTANGLE, ""), (MSO_SHAPE.RECTANGLE, "Q"),
                       (MSO_SHAPE.UP_ARROW, "")]:
        sh = slide.shapes.add_shape(kind, 0, 0, Inches(.3), p.slide_height)
        sh.text = text
    src, dst = tmp_path / "in.pptx", tmp_path / "out.pptx"
    p.save(src)
    fix_deck(src, dst, "Arial", True)
    kept = Presentation(dst).slides[0].shapes
    assert [sh.shape_id for sh in kept] == [3, 4]
    assert kept[0].text == "Q"
