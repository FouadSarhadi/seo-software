"""Editable Word brief assembled from the same snapshot as the template preview."""
from io import BytesIO
import re

from docx import Document
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor


def build_brief(target, evidence, suggestions):
    doc = Document()
    doc.core_properties.title = "SEO content brief"
    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.font.color.rgb = RGBColor.from_string("263850")

    def line(value, style="Normal"):
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(value))
        paragraph = doc.add_paragraph(text,style)
        if re.match(r"^[\u0600-\u06ff]",text):
            paragraph._p.get_or_add_pPr().append(OxmlElement("w:bidi"))

    line("SEO content brief","Title")
    line(target)
    line(evidence["label"],"Subtitle")
    line("Target phrases","Heading 1")
    for term in evidence["terms"]:
        line(term,"List Bullet")
    line("Writing plan","Heading 1")
    for label,prompt in (("Reader","Who needs this page and what decision do they face?"),
                         ("Opening","What should readers understand first?"),
                         ("Outline","Add a heading for each question the page should answer."),
                         ("Next step","What should readers do after reading?")):
        line(label,"Heading 2")
        line(prompt)
    if suggestions:
        line("Terms shared by reference excerpts","Heading 1")
        for word,refs in suggestions:
            line(f"{word} / {len(refs)} pages","List Bullet")
    profile = evidence["profiles"]
    line("Reference comparison","Heading 1")
    if evidence["crawl"]:
        line(f"Crawl {evidence['crawl_date']} / {evidence['crawl']}")
    if profile["measured"]:
        line(f"Distinct pages with text / {profile['measured']}. Median length {profile['median_words']} tokens. "
             f"Median of page averages {profile['median_length']:.1f} tokens per sentence.")
        line("Review sentences over 30 tokens for clarity. The sample does not establish an ideal length.")
    else:
        line("No matching reference text was available.")
    pages = profile["pages"]
    if len(pages)>30:
        line("Showing the first 30 reference profiles. Open the template for the rest.")
    for p in ([profile["target"]] if profile["target"] else []) + pages[:30]:
        line("Target page" if p is profile["target"] else "Reference page","Heading 2")
        line(p["url"])
        line(p["title"] or "No title recorded")
        line(p["meta"] or "No description recorded")
        line(f"Evidence {p['evidence']}")
        if p["words"]:
            line(f"{p['words']} tokens / {p['average']} per sentence / {p['long']} sentences over 30 tokens")
        if p["outline"] is None:
            line("Heading order unavailable. First H1 / "+(p["h1"] or "Not recorded"))
        else:
            line(f"{p['total']} headings. First 100 shown, up to 240 characters each.")
            for tag,heading in p["outline"]:
                line(f"{tag.upper()} / {heading or 'Empty heading'}","List Bullet")
    line("Search evidence","Heading 1")
    if evidence["dataset"]:
        line(evidence["dataset"])
    for term in evidence["terms"]:
        line(term,"Heading 2")
        rows = [r for r in evidence["refs"] if r["term"]==term]
        if not rows:
            line("No matching reference results.")
        for r in rows[:10]:
            line(f"#{r['rank']} / {r['date']} / {r['capture']} / {r['url']}")
        if len(rows)>10:
            line("First 10 references shown. Export the evidence CSV for all positions.")
    output = BytesIO()
    doc.save(output)
    return output.getvalue()
