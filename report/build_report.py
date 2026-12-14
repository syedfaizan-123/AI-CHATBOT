"""Generates the course-activity report for the VTU Assistant project.

Run from ai-chatbot/:
    .venv\\Scripts\\python.exe report/build_report.py

The layout follows the supplied "Health assistant" report: cover page, then an
introduction with two figures.
"""

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt

HERE = Path(__file__).resolve().parent
OUT = HERE / "VTU_Assistant_Report.docx"

TITLE = "VTU ASSISTANT"
STUDENT = "MUHAMMAD SUFIYAN"
USN = "4JD24CS126"
SEM = "5th Sem"
YEAR = "2026 - 2027"
FONT = "Times New Roman"


def set_font(run, size, bold=False, italic=False, caps=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.all_caps = caps
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)


def line(doc, text, size=12, bold=False, italic=False, space=0, caps=False, align="center"):
    p = doc.add_paragraph()
    p.alignment = {
        "center": WD_ALIGN_PARAGRAPH.CENTER,
        "left": WD_ALIGN_PARAGRAPH.LEFT,
        "justify": WD_ALIGN_PARAGRAPH.JUSTIFY,
    }[align]
    p.paragraph_format.space_after = Pt(space)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.line_spacing = 1.15
    set_font(p.add_run(text), size, bold, italic, caps)
    return p


def page_field(paragraph):
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE \\* MERGEFORMAT")
    run = OxmlElement("w:r")
    text = OxmlElement("w:t")
    text.text = "1"
    run.append(text)
    fld.append(run)
    paragraph._p.append(fld)


def bottom_border(paragraph):
    borders = OxmlElement("w:pBdr")
    border = OxmlElement("w:bottom")
    border.set(qn("w:val"), "single")
    border.set(qn("w:sz"), "6")
    border.set(qn("w:space"), "1")
    border.set(qn("w:color"), "808080")
    borders.append(border)
    paragraph._p.get_or_add_pPr().append(borders)


def header(section):
    section.different_first_page_header_footer = True
    head = section.header.paragraphs[0]
    # The built-in Header style puts tab stops at 3.25" (centre) and 6.5" (right);
    # clear them so the right-side label lines up with the year and page number.
    stops = head.paragraph_format.tab_stops
    stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)
    stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.CLEAR)
    stops.add_tab_stop(Inches(6.3), WD_TAB_ALIGNMENT.RIGHT)
    head.paragraph_format.space_after = Pt(0)
    set_font(head.add_run("Department of CS&E, JIT, Davanagere"), 10)
    set_font(head.add_run("\tVTU Assistant"), 10)

    p2 = section.header.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p2.paragraph_format.space_after = Pt(0)
    set_font(p2.add_run(YEAR), 10, italic=True)

    p3 = section.header.add_paragraph()
    p3.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p3.paragraph_format.space_after = Pt(6)
    set_font(p3.add_run("Page | "), 10)
    page_field(p3)
    bottom_border(p3)


def cover(doc):
    line(doc, "VISVESVARAYA TECHNOLOGICAL UNIVERSITY", 17, bold=True, space=2)
    line(doc, "\u201cJNANASANGAMA\u201d BELAGAVI - 590018", 11, space=20)
    line(doc, "Course activity report on", 12, space=10)
    line(doc, "BACHELOR OF ENGINEERING", 14, bold=True, space=2)
    line(doc, "IN", 12, space=2)
    line(doc, "COMPUTER SCIENCE AND ENGINEERING", 14, bold=True, space=26)

    line(doc, "SUBMITTED BY", 11, bold=True, space=4)
    line(doc, STUDENT, 14, bold=True, space=2)
    line(doc, USN, 12, space=2)
    line(doc, SEM, 12, space=20)

    line(doc, f"\u201c{TITLE}\u201d", 21, bold=True, space=8)
    line(doc, YEAR, 13, bold=True, space=22)

    line(doc, "Prof. Ms. G C Divya", 11, bold=True, space=1)
    line(doc, "Course Coordinator", 11, space=1)
    line(doc, "Dept. of CS&E,", 11, space=1)
    line(doc, "Jain Institute of Technology, Davanagere", 11, space=16)

    line(doc, "DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 12, bold=True, space=2)
    line(doc, "JAIN INSTITUTE OF TECHNOLOGY", 13, bold=True, space=2)
    line(doc, "DAVANGERE \u2013 577003", 12, bold=True, space=10)
    line(
        doc,
        "Submitted in the partial fulfillment of the requirements for the award of the degree of",
        9,
        italic=True,
        space=6,
    )
    line(doc, "SUBMITTED TO", 11, bold=True)


INTRO = [
    "VTU Assistant is an AI-powered university information chatbot that answers "
    "students' questions about Visvesvaraya Technological University (VTU) in ordinary "
    "language. Details such as the credit structure, examination and grading rules, "
    "attendance requirements, admission routes and campus facilities are spread across "
    "regulations, notifications and handbooks, so finding a single fact can take a long "
    "search. VTU Assistant reduces that effort by answering from an organised knowledge base and "
    "by showing which university document each answer came from.",

    "The chatbot provides two main features: document-grounded answers and follow-up "
    "conversation. Its knowledge base covers six official VTU documents, namely overview, "
    "admissions, academics, examinations, campus facilities and contact information, which are "
    "split into 68 passages and indexed locally. Only the most relevant passages prepare an "
    "answer, and the source file names are displayed below the reply so that the student can "
    "verify it. The chat remembers the last few turns, so follow-up questions such as "
    "\u201cwhat about the hostel?\u201d are understood in context.",

    "VTU Assistant uses Artificial Intelligence with retrieval-augmented generation, so "
    "answers stay close to the official material instead of being invented. The frontend uses "
    "HTML, CSS and JavaScript, and the backend uses Python with Flask. When a question is "
    "submitted, the backend retrieves the three most similar passages from a TF-IDF index "
    "computed in pure Python, adds them to the prompt, and sends the request to the Google "
    "Gemini API (gemini-3.5-flash-lite) on its free tier. If Gemini is unavailable, a "
    "Groq-hosted model is used as a fallback, and dropped requests are retried automatically.",

    "The interface is a single conversation screen whose welcome section suggests questions "
    "about credits, attendance, placements and hostel facilities. Users can start a new "
    "conversation, review earlier messages with their timestamps, and see the source of each "
    "answer. The page is responsive, works on a laptop and a mobile phone, and reports the "
    "connection status with the number of indexed passages. The code is on GitHub and the "
    "application is deployed on Vercel, so it opens from a public link.",

    "The main objective of VTU Assistant is to make official university information easier "
    "to find and easier to understand. It is an informational tool, not an official VTU "
    "service: rules and dates change, so students should confirm details with "
    "university notifications or their college office. It does not collect personal data, store "
    "conversations on the server, or give personal, legal or academic advice.",
]


def body(doc):
    doc.add_page_break()
    line(doc, "INTRODUCTION", 14, bold=True, space=12, align="left")
    for text in INTRO:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.line_spacing = 1.4
        set_font(p.add_run(text), 12)


def figures(doc):
    doc.add_page_break()
    for name, caption in (
        (
            "home.png",
            "Figure 1.1: VTU Assistant home page showing the indexed documents, the suggested "
            "questions and the chat input.",
        ),
        (
            "answer.png",
            "Figure 1.2: Example of a response generated by the VTU Assistant, with the source "
            "documents cited below the answer.",
        ),
    ):
        pic = doc.add_paragraph()
        pic.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pic.paragraph_format.space_before = Pt(4)
        pic.paragraph_format.space_after = Pt(4)
        pic.add_run().add_picture(str(HERE / "img" / name), width=Inches(5.3))

        cap = doc.add_paragraph()
        cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cap.paragraph_format.space_after = Pt(16)
        set_font(cap.add_run(caption), 10, italic=True)


def main():
    doc = Document()
    doc.core_properties.title = "VTU Assistant - Course Activity Report"
    doc.core_properties.author = STUDENT
    doc.core_properties.subject = "Bachelor of Engineering in Computer Science and Engineering"

    section = doc.sections[0]
    section.page_height = Cm(29.7)
    section.page_width = Cm(21.0)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.9)
    section.left_margin = Cm(2.8)
    section.right_margin = Cm(2.0)

    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    # Start numbering at 0 so the cover is page 0 and the first content page is "Page | 1".
    pg = OxmlElement("w:pgNumType")
    pg.set(qn("w:start"), "0")
    section._sectPr.insert_element_before(
        pg,
        "w:cols",
        "w:formProt",
        "w:vAlign",
        "w:noEndnote",
        "w:titlePg",
        "w:textDirection",
        "w:bidi",
        "w:rtlGutter",
        "w:docGrid",
        "w:printerSettings",
        "w:sectPrChange",
    )

    header(section)
    cover(doc)
    body(doc)
    figures(doc)

    doc.save(OUT)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
