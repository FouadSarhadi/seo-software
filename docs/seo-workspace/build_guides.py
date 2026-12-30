"""Generate the two Sherlock guides with python-docx, using the sidebar's tool descriptions."""
import argparse
import ast
from io import BytesIO
from zipfile import ZipFile
from pathlib import Path
from runpy import run_path
import re

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
UI = HERE.parents[1] / "src/seo_analysis/ui"
tips = run_path(str(UI / "guide.py"))["TOOL_HELP"]
menu = next(ast.literal_eval(n.value) for n in ast.parse((UI/"seo_reports.py").read_text("utf8")).body
            if isinstance(n,ast.Assign) and getattr(n.targets[0],"id","")=="MENU")
labels = [label for _,tools in menu for label in tools]
labels.insert(labels.index("Semrush Rank")+1,"Search Discovery")
assert {name.lower().replace(" ","-").replace(".","-") for name in labels} == set(tips)


def page(doc, title, lead):
    doc.add_page_break()
    doc.add_heading(title,1)
    doc.add_paragraph(lead)


def step(doc, name, body):
    p=doc.add_paragraph()
    p.add_run(name+"  ").bold=True
    p.add_run(body)


def guide(testing, check=False):
    doc=Document()
    section=doc.sections[0]
    section.page_width=Inches(8.5)
    section.page_height=Inches(11)
    section.top_margin=section.left_margin=section.bottom_margin=section.right_margin=Inches(1)
    for name,size in [("Normal",12),("Title",19),("Heading 1",16),("Heading 2",14),("Header",10),("Footer",10)]:
        style=doc.styles[name]
        style.font.name="Times New Roman"
        style.font.size=Pt(size)
        style.font.color.rgb=RGBColor.from_string("000000")
        fonts=style.element.get_or_add_rPr().rFonts
        for key in list(fonts.attrib):
            if "theme" in key.lower():
                del fonts.attrib[key]
        style.paragraph_format.line_spacing=1.1
        style.paragraph_format.space_before=Pt(0 if name=="Normal" else 9)
        style.paragraph_format.space_after=Pt(6)
        borders=style.element.find("w:pPr/w:pBdr",style.element.nsmap)
        if borders is not None:
            borders.getparent().remove(borders)
    title="Sherlock user guide"+(" and testing workbook" if testing else "")
    doc.core_properties.title=title
    p=section.header.paragraphs[0]
    r=p.add_run("SHERLOCK     /     "+("TESTING COPY" if testing else "QUICK START"))
    r.bold=True
    r.font.color.rgb=RGBColor.from_string("1853A4")
    foot=section.footer.paragraphs[0]
    foot.alignment=1
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    foot._p.append(field)
    doc.add_heading(title,0)
    doc.add_paragraph("Start with sample data. No Google account or live website is needed.")
    doc.add_heading("Open Sherlock",2)
    step(doc,"1. Start the app.","Use Start Sherlock.bat for existing projects or Try Sherlock.bat for practice. Keep the window open.")
    step(doc,"2. Open your browser.","Go to http://127.0.0.1:8766/ for your projects or http://127.0.0.1:8767/ for practice. Practice resets on exit.")
    step(doc,"3. Create a practice project.","Name it QA, leave Website blank and choose a market and language. Create project opens Dashboard. All devices are included.")
    doc.add_heading("Make your first report",2)
    step(doc,"4. Find the samples.","In practice, try Research keywords or Audit a sample site. For regular setup, use the fictional examples in docs/seo-workspace.")
    step(doc,"5. Import two files.","In Dashboard, open Import Google Search Console data under Search Console settings if needed. Enter sc-domain:example.test and select January 1–28, 2026. Hold Ctrl to select example-chart.csv and example-pages.csv together. Choose Import snapshot.")
    step(doc,"6. Check your results.","Expect 207 clicks over 27 days. January 8 has no reading. Open a Pages row to check its source.")
    step(doc,"7. Try rankings.","Open Data providers → Import data. Import example-serpapi.json for example.test with IR, fa and mobile. Confirm the sample settings. Open Position Changes to see a keyword move from 2 to 1.")
    step(doc,"8. Find a decline.","For a synced site, choose Last 28 days. Open a losing page and select a query. Its clicks are already part of the page total.")
    step(doc,"9. Track a phrase.","Open Data providers → Collect keywords. Describe your business under Business profile. Enter a topic and collect. Rate a phrase under Teach Sherlock and save. Use Forget to undo. Source groups count independent autocomplete providers. Read site dates above clicks and impressions.")
    step(doc,"Explore publishers.","Choose Data providers → Content & publisher research. Enter a public topic, choose sources and select Research and save. Reopen a saved report to avoid new requests.")
    step(doc,"Check site history.","Dashboard → Search Console accepts up to 24 months. Beyond Google’s usual 16 months, only saved days can contribute. Missing days stay unknown.")
    step(doc,"10. Check an estimate.","In Data providers → Forecast checks, try w8d-check.csv under Check prediction accuracy. Use Match forecasts to outcomes for separate files.")
    doc.add_heading("Find your way around",2)
    doc.add_paragraph("Use Switch to change sites. Press Ctrl+K to analyze a website or keyword. Use the menu button on a phone. Hover over a ? or press it for help. Escape closes it.")
    doc.add_paragraph("A dash means no reading. Zero is a measured value. To stop Sherlock, return to its startup window and press Ctrl+C. Your saved reports stay on this computer.")
    if testing:
        doc.paragraphs[-1].add_run(" Practice checks start on page 5.")
    for heading,lead,tools in [
        ("Check a site and compare competitors","Open SEO in the left menu. Start with a project, then pick the report that answers your question.",labels[:10]),
        ("Find keywords and plan content","A keyword is a search phrase. A search result records what appeared for that phrase on a specific date and device.",labels[10:20]),
        ("Review links and other signals","A backlink is a link from another site to yours. Imported samples show only what those files contain.",labels[20:])]:
        page(doc,heading,lead)
        table=doc.add_table(rows=0,cols=2)
        table.autofit=False
        for col,width in zip(table.columns,[1.78,4.72]):
            col.width=Inches(width)
        for i,name in enumerate(["Tool"]+tools):
            cells=table.add_row().cells
            if not i:
                table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
            table.rows[-1]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for j,text in enumerate((name,tips[name.lower().replace(" ","-").replace(".","-")] if i else "What to do")):
                c=cells[j]
                c.width=Inches([1.78,4.72][j])
                fill=OxmlElement("w:shd")
                fill.set(qn("w:fill"),"193960" if i==0 else ("ECF2F9" if i%2 else "FAFBFD"))
                c._tc.get_or_add_tcPr().append(fill)
                p=c.paragraphs[0]
                p.paragraph_format.space_before=Pt(4)
                p.paragraph_format.space_after=Pt(4)
                r=p.add_run(text)
                r.bold=not i or not j
                if not i:
                    r.font.color.rgb=RGBColor.from_string("FFFFFF")
    if testing:
        checks(doc)
    path = HERE/("Sherlock-Testing-Guide.docx" if testing else "Sherlock-Guide.docx")
    if not check:
        doc.save(path)
        return
    # Compare generated content and layout without ZIP timestamps or volatile metadata.
    expected = BytesIO()
    doc.save(expected)
    with ZipFile(expected) as fresh, ZipFile(path) as stored:
        if stored.testzip() or set(fresh.namelist()) != set(stored.namelist()):
            raise ValueError(f"{path.name} has missing, unexpected or damaged parts")
        for part in fresh.namelist():
            if part.startswith("word/") and fresh.read(part)!=stored.read(part):
                raise ValueError(f"{path.name} is out of date in {part}. Rebuild the guides.")
    actual = Document(path)
    if len(actual.tables)!=3 or sum(len(t.rows)-1 for t in actual.tables)!=len(labels):
        raise ValueError(f"{path.name} has incomplete tool tables")
    if actual.core_properties.title!=title or actual.paragraphs[0].text!=title:
        raise ValueError(f"{path.name} has an incorrect title")

def checks(doc):
    records=(HERE/"practice-checks.txt").read_text("utf8").strip().splitlines()
    ids=[]
    for raw in records:
        parts=raw.split("|",2)
        if len(parts)==2:
            page(doc,*parts)
            continue
        case,where,steps=parts
        numbers = re.findall(r"\d+",case)
        if not numbers or set(ids).intersection(numbers) - {'05','28'} or len(set(numbers))!=len(numbers) or not where or not steps:
            raise ValueError(f"Invalid or duplicate practice check {case}")
        ids.extend(numbers)
        p=doc.add_paragraph()
        p.paragraph_format.keep_with_next=True
        r=p.add_run("□  "+case+"   "+where)
        r.bold=True
        r.font.color.rgb=RGBColor.from_string("174C87")
        p=doc.add_paragraph(steps)
        p.paragraph_format.keep_together=True
        p.paragraph_format.space_after=Pt(11)
    # Cases 05 and 28 each span two distinct steps in the workbook.
    if ids.count('05')!=2 or ids.count('28')!=2 or set(ids)!={f"{n:02}" for n in range(1,217)}:
        raise ValueError("Practice check numbering is incomplete")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true",help="Verify both committed guides without writing files")
    args=parser.parse_args()
    for testing in (False,True):
        guide(testing,args.check)
    print("Both guides verified" if args.check else "Both guides rebuilt")
