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


def test_chart_data_survives_two_passes(tmp_path):
    from zipfile import ZipFile
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE

    p = Presentation()
    slide = p.slides.add_slide(p.slide_layouts[6])
    data = CategoryChartData()
    data.categories = ["West", "East"]
    data.add_series("Orders", [5, 3])
    slide.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, 0, 0, Inches(8), Inches(5), data)
    src, once, twice = [tmp_path / f"{n}.pptx" for n in range(3)]
    p.save(src)
    fix_deck(src, once, "Arial", True)
    fix_deck(once, twice, "Arial", True)
    with ZipFile(src) as original, ZipFile(once) as a, ZipFile(twice) as b:
        assert set(a.namelist()) == set(b.namelist())
        for k in a.namelist():
            assert a.read(k) == b.read(k)
            if k.startswith(("ppt/charts/", "ppt/embeddings/")):
                assert original.read(k) == a.read(k)
    assert Presentation(twice).slides[0].shapes[0].chart.series[0].values == (5, 3)
