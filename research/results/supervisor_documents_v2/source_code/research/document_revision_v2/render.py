"""Render shared, editable structured manuscripts into DOCX and paginated PDF."""

from html import escape
from pathlib import Path
import re

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
                               PageBreak, LongTable, TableStyle, Image, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents

from .common import ROOT, OLD, OUT, read, save
from .equations import Equation
from lxml import etree as X
EQUATIONS = {v['id']:v for v in read(OUT/'equation_specifications_v2.json')['formulas']}
from research.document_authoring.manuscripts import typography

NAMES = {"report": "DhakaNest_Complete_Research_and_Development_Report", "paper": "DhakaNest_Academic_Research_Paper"}
FONT = Path("C:/Windows/Fonts")
for label, name in (("Scholar", "times.ttf"), ("Scholar-Bold", "timesbd.ttf"), ("Scholar-Italic", "timesi.ttf"), ("Scholar-BoldItalic", "timesbi.ttf")):
    pdfmetrics.registerFont(TTFont(label, str(FONT / name)))
pdfmetrics.registerFontFamily("Scholar", normal="Scholar", bold="Scholar-Bold", italic="Scholar-Italic", boldItalic="Scholar-BoldItalic")
pdfmetrics.registerFont(TTFont("MathText", str(FONT / "cambria.ttc"), subfontIndex=0))


def plain(text):
    return escape(str(text)).replace("\n", "<br/>")


def figure_text(registry, key, number):
    item = registry[key]
    refs = "; ".join(x if isinstance(x,str) else x["path"] for x in item["sources"])
    return f"Figure {number}. {typography(item['caption'])} Source: {refs}."


class ScholarPDF(BaseDocTemplate):
    def __init__(self, path, manuscript):
        self.manuscript = manuscript
        super().__init__(str(path), pagesize=A4, leftMargin=53, rightMargin=53,
                         topMargin=55, bottomMargin=48, title=manuscript["title"],
                         author="DhakaNest Project", subject=manuscript["scope"])
        frame=Frame(self.leftMargin,self.bottomMargin,self.width,self.height,id="normal",leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
        self.addPageTemplates(PageTemplate(id="normal",frames=frame,onPage=self.page_furniture))

    def page_furniture(self, canvas, doc):
        canvas.saveState()
        if doc.page > 1:
            canvas.setStrokeColor(colors.HexColor("#B7C5C8")); canvas.setLineWidth(.4)
            canvas.line(53,A4[1]-36,A4[0]-53,A4[1]-36)
            canvas.setFont("Scholar",8)
            canvas.setFillColor(colors.HexColor("#47585C"))
            label="DhakaNest | " + ("Research and Development Report" if self.manuscript["kind"]=="report" else "Academic Research Paper")
            canvas.drawString(53,A4[1]-29,label)
        canvas.setFont("Scholar",8); canvas.setFillColor(colors.HexColor("#47585C"))
        canvas.drawString(53,27,"Revised supervisor review | 5 November 2026")
        canvas.drawRightString(A4[0]-53,27,str(doc.page))
        canvas.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable,Paragraph) and flowable.style.name in {"H1","H2"}:
            text=flowable.getPlainText(); level=0 if flowable.style.name=="H1" else 1
            key="h"+str(self.seq.nextf("heading"))
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text,key,level=level,closed=False)
            self.notify("TOCEntry",(level,text,self.page,key))


def cover_pdf(manuscript,styles,width):
    rows=[[Paragraph(plain(k),styles["cell"]),Paragraph(plain(v),styles["cell"])] for k,v in manuscript["identification"]]
    table=LongTable(rows,colWidths=[width*.24,width*.76])
    table.setStyle(TableStyle([("BACKGROUND",(0,0),(0,-1),colors.HexColor("#F1F5F5")),("VALIGN",(0,0),(-1,-1),"TOP"),
                               ("TOPPADDING",(0,0),(-1,-1),7),("BOTTOMPADDING",(0,0),(-1,-1),7)]))
    return [table,Spacer(1,9),Paragraph("Identification fields in square brackets are editable placeholders awaiting confirmation.",styles["caption"])]


def cover_docx(doc,manuscript):
    from docx.enum.text import WD_COLOR_INDEX
    table=doc.add_table(rows=0,cols=2)
    table.style="Light Shading Accent 1"
    for label,value in manuscript["identification"]:
        cells=table.add_row().cells;cells[0].text=label;cells[1].text=value
        for run in cells[1].paragraphs[0].runs:run.font.highlight_color=WD_COLOR_INDEX.YELLOW
    doc.add_paragraph("Identification fields in square brackets are editable placeholders awaiting confirmation.","Caption")


def pdf(manuscript, registry, path):
    paper=manuscript["kind"]=="paper"
    size=10.5 if paper else 11
    styles={
        "body": ParagraphStyle("Body",fontName="Scholar",fontSize=size,leading=size*1.34,spaceAfter=7,alignment=TA_JUSTIFY,allowWidows=0,allowOrphans=0),
        "H1": ParagraphStyle("H1",fontName="Scholar-Bold",fontSize=15,leading=19,spaceBefore=14,spaceAfter=9,keepWithNext=True),
        "H2": ParagraphStyle("H2",fontName="Scholar-Bold",fontSize=12,leading=16,spaceBefore=11,spaceAfter=6,keepWithNext=True),
        "caption": ParagraphStyle("Caption",fontName="Scholar",fontSize=9,leading=11.4,spaceBefore=5,spaceAfter=10),
        "listentry": ParagraphStyle("ListEntry",fontName="Scholar",fontSize=9,leading=11.2,spaceBefore=0,spaceAfter=4),
        "tablecaption": ParagraphStyle("TableCaption",fontName="Scholar-Bold",fontSize=9.5,leading=12,spaceBefore=9,spaceAfter=5,keepWithNext=True),
        "cell": ParagraphStyle("Cell",fontName="Scholar",fontSize=8.5,leading=10.6,splitLongWords=True),
        "headcell": ParagraphStyle("HeadCell",fontName="Scholar-Bold",fontSize=8.5,leading=10.6,textColor=colors.white),
        "equation": ParagraphStyle("Equation",fontName="MathText",fontSize=10,leading=14,spaceBefore=6,spaceAfter=4,alignment=TA_LEFT),
        "title": ParagraphStyle("Title",fontName="Scholar-Bold",fontSize=27,leading=32,spaceAfter=24),
        "subtitle": ParagraphStyle("Subtitle",fontName="Scholar",fontSize=12,leading=17,spaceAfter=18),
    }
    doc=ScholarPDF(path,manuscript)
    story=[Spacer(1,95),Paragraph("DHAKANEST",ParagraphStyle("Brand",fontName="Scholar-Bold",fontSize=12,textColor=colors.HexColor("#006F78"),spaceAfter=25)),
           Paragraph(plain(manuscript["title"]),styles["title"]),Paragraph(plain(manuscript["subtitle"]),styles["subtitle"]),
           *cover_pdf(manuscript,styles,doc.width),Spacer(1,15),
           Paragraph("Evidence-led research synthesis integrating historical ML development, provider-backed routing and verified computational experiments.",styles["subtitle"]),
           Paragraph("Prepared for supervisor review. No publication, methodological approval or independent human evaluation is implied.",styles["caption"]),PageBreak()]
    if not paper:
        story.append(Paragraph("Contents",ParagraphStyle("Front",parent=styles["H1"])))
        toc=TableOfContents()
        toc.levelStyles=[ParagraphStyle("TOC1",fontName="Scholar",fontSize=10.5,leading=15,leftIndent=0,firstLineIndent=0,spaceBefore=4),
                         ParagraphStyle("TOC2",fontName="Scholar",fontSize=9.2,leading=12,leftIndent=14,firstLineIndent=0)]
        story.extend([toc,PageBreak()])
    figure_number=table_number=equation_number=0
    if not paper:
        story.append(Paragraph("List of Figures",ParagraphStyle("Front",parent=styles["H1"])))
        number=0
        for block in manuscript["blocks"]:
            if block["type"]=="figure":
                number+=1; cap=typography(registry[block["key"]]["caption"]).split(". ")[0]
                story.append(Paragraph(plain(f"Figure {number}. {cap}"),styles["listentry"]))
        story.append(Paragraph("List of Tables",ParagraphStyle("Front",parent=styles["H1"])))
        number=0
        for block in manuscript["blocks"]:
            if block["type"]=="table":
                number+=1;story.append(Paragraph(plain(f"Table {number}. {block['caption']}"),styles["listentry"]))
        story.append(PageBreak())
    for block in manuscript["blocks"]:
        kind=block["type"]
        if kind=="heading":
            if not paper and block["level"]==1 and re.match(r"(?:\d+\.|Appendix)",block["text"]):
                story.append(PageBreak())
            story.append(Paragraph(plain(block["text"]),styles["H"+str(block["level"])]))
        elif kind=="paragraph":
            story.append(Paragraph(plain(block["text"]),styles["body"]))
        elif kind=="equation":
            equation_number+=1
            spec=EQUATIONS[block["equation_id"]]
            story.append(KeepTogether([Equation(spec,equation_number,max_width=doc.width),Paragraph(plain(spec["meaning"])+" Evidence: E24-E25,E30-E31.",styles["caption"])]))
        elif kind=="table":
            table_number+=1
            story.append(Paragraph(plain(f"Table {table_number}. "+block["caption"]),styles["tablecaption"]))
            count=len(block["headers"])
            if count==2: widths=[doc.width*.29,doc.width*.71]
            elif count==3: widths=[doc.width*.24,doc.width*.25,doc.width*.51]
            else: widths=[doc.width*.29]+[doc.width*.71/(count-1)]*(count-1)
            values=[[Paragraph(plain(v),styles["headcell"]) for v in block["headers"]]]
            values.extend([[Paragraph(plain(v),styles["cell"]) for v in row] for row in block["rows"]])
            table=LongTable(values,colWidths=widths,repeatRows=1,hAlign="LEFT")
            table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#244B53")),("VALIGN",(0,0),(-1,-1),"TOP"),
                                       ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,colors.HexColor("#F1F5F5")]),
                                       ("LINEBELOW",(0,0),(-1,0),.5,colors.HexColor("#244B53")),
                                       ("LEFTPADDING",(0,0),(-1,-1),5),("RIGHTPADDING",(0,0),(-1,-1),5),
                                       ("TOPPADDING",(0,0),(-1,-1),5),("BOTTOMPADDING",(0,0),(-1,-1),5)]))
            story.extend([table,Paragraph("Source: "+plain(block["source"]),styles["caption"])])
        elif kind=="figure":
            figure_number+=1
            image_path=OUT/registry[block["key"]]["png"]
            with PILImage.open(image_path) as bitmap: iw,ih=bitmap.size
            width=doc.width; height=width*ih/iw
            maximum=260 if paper else 285
            if height>maximum: width*=maximum/height;height=maximum
            image=Image(str(image_path),width=width,height=height)
            image.hAlign="CENTER"
            story.append(KeepTogether([Spacer(1,6),image,Paragraph(plain(figure_text(registry,block["key"],figure_number)),styles["caption"])]))
    doc.multiBuild(story)
    return {"figures":figure_number,"tables":table_number,"equations":equation_number}


def field(paragraph, code):
    item=OxmlElement("w:fldSimple");item.set(qn("w:instr"),code);paragraph._p.append(item)


def docx(manuscript,registry,path):
    doc=Document()
    section=doc.sections[0]
    section.page_height=Inches(11.6929);section.page_width=Inches(8.2677)
    section.top_margin=Inches(.75);section.bottom_margin=Inches(.72)
    section.left_margin=Inches(.75);section.right_margin=Inches(.75)
    section.header_distance=Inches(.3);section.footer_distance=Inches(.3)
    normal=doc.styles["Normal"]
    normal.font.name="Times New Roman";normal.font.size=Pt(10.5 if manuscript["kind"]=="paper" else 11)
    normal.paragraph_format.line_spacing=1.15;normal.paragraph_format.space_after=Pt(7)
    for name,size in (("Title",26),("Subtitle",12),("Heading 1",15),("Heading 2",12),("Caption",9)):
        style=doc.styles[name];style.font.name="Times New Roman";style.font.size=Pt(size)
        style.font.color.rgb=RGBColor.from_string("244B53" if name.startswith("Heading") else"202020")
    for name in ("Heading 1","Heading 2"):
        doc.styles[name].paragraph_format.keep_with_next=True
    header=section.header.paragraphs[0];header.text="DhakaNest | "+("Academic Research Paper" if manuscript["kind"]=="paper" else"Research and Development Report")
    header.style="Caption"
    footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Supervisor review edition | ");field(footer,"PAGE")
    doc.core_properties.title=manuscript["title"];doc.core_properties.author="DhakaNest Project"
    doc.core_properties.subject=manuscript["scope"]
    settings=doc.settings.element
    update=OxmlElement("w:updateFields");update.set(qn("w:val"),"true");settings.append(update)
    doc.add_paragraph("DHAKANEST","Subtitle");doc.add_paragraph(manuscript["title"],"Title")
    doc.add_paragraph(manuscript["subtitle"],"Subtitle");cover_docx(doc,manuscript)
    doc.add_paragraph("Prepared for supervisor review. No publication, methodological approval or independent human evaluation is implied.")
    doc.add_page_break()
    if manuscript["kind"]=="report":
        doc.add_heading("Contents",level=1)
        # A static section outline remains usable without Word field updates.
        # Page-numbered contents and PDF bookmarks are generated in the PDF.
        for block in manuscript["blocks"]:
            if block["type"]=="heading":
                paragraph=doc.add_paragraph(block["text"])
                paragraph.paragraph_format.left_indent=Inches(.18 if block["level"]==2 else 0)
                paragraph.paragraph_format.space_after=Pt(2)
                for run in paragraph.runs: run.font.size=Pt(9)
        doc.add_page_break()
    number=table_number=equation_number=0
    for block in manuscript["blocks"]:
        kind=block["type"]
        if kind=="heading":
            paragraph=doc.add_heading(block["text"],level=block["level"])
            if manuscript["kind"]=="report" and block["level"]==1 and re.match(r"(?:\d+\.|Appendix)",block["text"]):
                paragraph.paragraph_format.page_break_before=True
        elif kind=="paragraph":
            paragraph=doc.add_paragraph(block["text"]);paragraph.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
        elif kind=="equation":
            equation_number+=1
            paragraph=doc.add_paragraph()
            spec=EQUATIONS[block["equation_id"]]
            paragraph._p.append(X.fromstring(spec["omml_xml"].encode()))
            paragraph.add_run(f"  ({equation_number})")
            paragraph.alignment=WD_ALIGN_PARAGRAPH.CENTER
            paragraph.paragraph_format.keep_with_next=True
            doc.add_paragraph(spec["meaning"]+" Evidence: E24-E25,E30-E31.","Caption")
        elif kind=="table":
            table_number+=1
            paragraph=doc.add_paragraph(f"Table {table_number}. "+block["caption"],"Caption");paragraph.paragraph_format.keep_with_next=True
            table=doc.add_table(rows=1,cols=len(block["headers"]));table.style="Light Shading Accent 1"
            for cell,value in zip(table.rows[0].cells,block["headers"]): cell.text=value
            repeat=OxmlElement("w:tblHeader");table.rows[0]._tr.get_or_add_trPr().append(repeat)
            for row in block["rows"]:
                cells=table.add_row().cells
                for cell,value in zip(cells,row):
                    cell.text=value
                    for para in cell.paragraphs:
                        for run in para.runs: run.font.size=Pt(8.5)
            for row in table.rows:
                cant=OxmlElement("w:cantSplit");row._tr.get_or_add_trPr().append(cant)
            doc.add_paragraph("Source: "+block["source"],"Caption")
        elif kind=="figure":
            number+=1;image_path=OUT/registry[block["key"]]["png"]
            with PILImage.open(image_path) as image: iw,ih=image.size
            width=min(6.55,3.9*iw/ih)
            para=doc.add_paragraph();para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.paragraph_format.keep_with_next=True
            para.add_run().add_picture(str(image_path),width=Inches(width))
            doc.add_paragraph(figure_text(registry,block["key"],number),"Caption")
    doc.save(path)
    return {"figures":number,"tables":table_number,"equations":equation_number}


def create():
    registry=read(OUT/"figure_registry.json")
    directory=OUT/"documents/revised"
    directory.mkdir(exist_ok=True,parents=True)
    results={}
    for key,name in NAMES.items():
        manuscript=read(OUT/"sources"/(key+".content.json"))
        docx_path=directory/(name+".docx");pdf_path=directory/(name+".pdf")
        if docx_path.exists() or pdf_path.exists(): raise FileExistsError("Preserve generated document versions")
        results[key]={"docx":docx(manuscript,registry,docx_path),"pdf":pdf(manuscript,registry,pdf_path)}
        assert results[key]["docx"]==results[key]["pdf"]
        print(key,results[key])
    save(OUT/"render_manifest_final.json",results)


if __name__=="__main__":
    create()
