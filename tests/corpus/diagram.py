"""Small DrawingML diagram probe. Tests part traversal, not Office layout fidelity."""

from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls


def diagram(slide):
    uri = "http://schemas.openxmlformats.org/drawingml/2006/diagram"
    data = """<dgm:ptLst><dgm:pt modelId="0" type="doc"/>
    <dgm:pt modelId="1"><dgm:t><a:bodyPr/><a:lstStyle/><a:p><a:r>
    <a:t>Unlock growth</a:t></a:r></a:p></dgm:t></dgm:pt></dgm:ptLst>
    <dgm:cxnLst><dgm:cxn modelId="2" srcId="0" destId="1" srcOrd="0" destOrd="0"/></dgm:cxnLst>
    <dgm:bg/><dgm:whole/>"""
    links = []
    for attr, name, root, body in [
        ("dm", "Data", "dataModel", data),
        (
            "lo",
            "Layout",
            "layoutDef",
            '<dgm:layoutNode name="root"><dgm:alg type="lin"/></dgm:layoutNode>',
        ),
        ("qs", "QuickStyle", "styleDef", "<dgm:title val='Basic'/>"),
        ("cs", "Colors", "colorsDef", "<dgm:title val='Blue'/>"),
    ]:
        payload = f'<dgm:{root} xmlns:dgm="{uri}" {nsdecls("a")}>{body}</dgm:{root}>'
        part = Part(
            PackURI("/ppt/diagrams/" + name.lower() + "1.xml"),
            "application/vnd.openxmlformats-officedocument.drawingml.diagram"
            + name
            + "+xml",
            slide.part.package,
            payload.encode(),
        )
        rid = slide.part.relate_to(
            part,
            "http://schemas.openxmlformats.org/officeDocument/2006/relationships/diagram"
            + name,
        )
        links.append(f'r:{attr}="{rid}"')
    slide.shapes._spTree.append(parse_xml(f"""<p:graphicFrame {nsdecls("p","a","r")}>
    <p:nvGraphicFramePr><p:cNvPr id="9" name="Diagram"/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>
    <p:xfrm><a:off x="900000" y="1800000"/><a:ext cx="7200000" cy="3000000"/></p:xfrm>
    <a:graphic><a:graphicData uri="{uri}"><dgm:relIds xmlns:dgm="{uri}" {" ".join(links)}/>
    </a:graphicData></a:graphic></p:graphicFrame>"""))
