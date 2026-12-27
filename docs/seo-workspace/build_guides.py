"""Generate the two Studio guides with python-docx, using the sidebar's tool descriptions."""
import ast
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


def guide(testing):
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
    title="SEO Studio user guide"+(" and testing workbook" if testing else "")
    doc.core_properties.title=title
    p=section.header.paragraphs[0]
    r=p.add_run("SEO STUDIO     /     "+("TESTING COPY" if testing else "QUICK START"))
    r.bold=True
    r.font.color.rgb=RGBColor.from_string("1853A4")
    foot=section.footer.paragraphs[0]
    foot.alignment=1
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    foot._p.append(field)
    doc.add_heading(title,0)
    doc.add_paragraph("Try the sample first. You can see a working traffic report without connecting Google or scanning a real website.")
    doc.add_heading("Open Studio",2)
    step(doc,"1. Start the app.","In the software folder, double-click Start SEO Studio.bat. Keep the window open. On the first run, let setup finish.")
    step(doc,"2. Open your browser.","Go to http://127.0.0.1:8766/ on this computer. If the page will not open, check the address in the startup window.")
    step(doc,"3. Create a practice project.","Open Projects, name it QA and leave Website blank. Choose Create project. Dashboard opens for QA.")
    doc.add_heading("Make your first report",2)
    step(doc,"4. Find the samples.","Open docs, then seo-workspace in the software folder. The example files contain fictional data.")
    step(doc,"5. Import two files.","In Dashboard, open Import Google Search Console data. Enter sc-domain:example.test and select January 1–28, 2026. Hold Ctrl to select example-chart.csv and example-pages.csv together. Choose Import snapshot.")
    step(doc,"6. Check your results.","Look for 207 clicks over 27 measured days. In the daily chart, January 8 has a gap because the file contains no reading for that day. Open a row under Pages to see its source.")
    step(doc,"7. Try rankings.","Open Data providers in the top bar. Import example-serpapi.json for example.test with IR, fa and mobile. Confirm the sample settings. Open Position Changes to see a keyword move from 2 to 1.")
    step(doc,"8. Find a decline.","In Dashboard, import the three w2- files for January 1–4, 2026. Open /cars, select a query and save it to a new list.")
    step(doc,"9. Track a phrase.","Create a campaign in Position Tracking. In Saved Keywords, choose a phrase and click Track selected.")
    doc.add_heading("Find your way around",2)
    doc.add_paragraph("Projects lists your websites. Dashboard shows one project. Use the selector at the top and choose Switch. Hover over a ? beside any tool, tap it or reach it with Tab. Press Escape to close the tip.")
    doc.add_paragraph("A dash means no reading. Zero is a measured value. To stop Studio, return to its startup window and press Ctrl+C. Your saved reports stay on this computer.")
    if testing:
        doc.paragraphs[-1].add_run(" Practice checks start on page 5.")
    for title,lead,tools in [
        ("Check a site and compare competitors","Open SEO in the left menu. Start with a project, then pick the report that answers your question.",labels[:10]),
        ("Find keywords and plan content","A keyword is a search phrase. A search result records what appeared for that phrase on a specific date and device.",labels[10:20]),
        ("Review links and other signals","A backlink is a link from another site to yours. Imported samples show only what those files contain.",labels[20:])]:
        page(doc,title,lead)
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
    doc.save(HERE/("SEO-Studio-Testing-Guide.docx" if testing else "SEO-Studio-Guide.docx"))

def checks(doc):
    records=(HERE/"practice-checks.txt").read_text("utf8").strip().splitlines()
    ids=set()
    for raw in records:
        parts=raw.split("|")
        if len(parts)==2:
            page(doc,*parts)
            continue
        case,where,steps=parts
        ids.update(re.findall(r"\d+",case))
        p=doc.add_paragraph()
        p.paragraph_format.keep_with_next=True
        r=p.add_run("□  "+case+"   "+where)
        r.bold=True
        r.font.color.rgb=RGBColor.from_string("174C87")
        p=doc.add_paragraph(steps)
        p.paragraph_format.keep_together=True
        p.paragraph_format.space_after=Pt(11)
    assert ids=={f"{n:02}" for n in range(1,51)}


if __name__=="__main__":
    guide(False)
    guide(True)
