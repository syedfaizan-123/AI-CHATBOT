"""Generates the course-activity report for the VTU Assistant project.

Run from ai-chatbot/:
    .venv\\Scripts\\python.exe report/build_report.py

The layout follows the supplied "Health assistant" report: cover page, then an
introduction with two figures.
"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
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
    """Cover page copied from the supplied report: same order, fonts and spacing."""
    prev = [None]

    def put(text, size, gap, bold=False, italic=False):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        # Compensate for the previous line so the gap is text-top to text-top.
        p.paragraph_format.space_before = Pt(0 if prev[0] is None else max(0, gap - prev[0]))
        p.paragraph_format.line_spacing = 1.0
        set_font(p.add_run(text), size, bold, italic)
        prev[0] = size * 1.15

    def pic(name, width_pt, height_pt, gap):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.space_before = Pt(0 if prev[0] is None else max(0, gap - prev[0]))
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(HERE / "img" / name), width=Pt(width_pt), height=Pt(height_pt))
        # Inline picture sits on the baseline; the 12 pt paragraph mark adds ~3 pt below it.
        prev[0] = height_pt + 3

    put("VISVESVARAYA TECHNOLOGICAL UNIVERSITY", 19, 0, bold=True, italic=True)
    put("\u201cJNANASANGAMA\u201d BELAGAVI - 590018", 12, 24, italic=True)
    pic("vtu_logo.png", 78, 78, 25)
    put("Course activity report on", 16, 91, bold=True, italic=True)
    put(f"\u201c{TITLE}\u201d", 20, 49, bold=True, italic=True)
    put(
        "Submitted in the partial fulfillment of the requirements for the award of the degree of",
        13.5,
        53,
    )
    put("BACHELOR OF ENGINEERING", 16, 34, bold=True, italic=True)
    put("IN", 14, 18, bold=True, italic=True)
    put("COMPUTER SCIENCE AND ENGINEERING", 16, 16, bold=True, italic=True)
    put("SUBMITTED BY", 15, 36, bold=True, italic=True)
    put(STUDENT, 14, 35, bold=True)
    put(USN, 14, 16, bold=True, italic=True)
    put(SEM, 12, 15, bold=True, italic=True)
    put("SUBMITTED TO", 15, 33, bold=True, italic=True)
    put("Prof. Ms. G C Divya", 14, 27, bold=True, italic=True)
    put("Course Coordinator", 14, 16, bold=True, italic=True)
    put("Dept. of CS&E,", 14, 16, bold=True, italic=True)
    put("Jain Institute of Technology, Davanagere", 14, 16, bold=True, italic=True)
    pic("jit_logo.png", 59.1, 60.6, 54)
    put("DEPARTMENT OF COMPUTER SCIENCE AND ENGINEERING", 14, 86, bold=True, italic=True)
    put("JAIN INSTITUTE OF TECHNOLOGY", 13, 23)
    put("DAVANGERE \u2013 577003", 13, 22)
    put(YEAR, 14, 28)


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
    # Cover: small top margin so the first line sits near the page top like the original.
    section.top_margin = Pt(30)
    section.bottom_margin = Pt(20)
    section.left_margin = Cm(1.8)
    section.right_margin = Cm(1.8)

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

    cover(doc)

    # New section: normal report margins and the running header, starting on a fresh page.
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    body_section.top_margin = Cm(1.9)
    body_section.bottom_margin = Cm(1.9)
    body_section.left_margin = Cm(2.8)
    body_section.right_margin = Cm(2.0)
    # add_section() copies the cover's sectPr, so the page numbering override was
    # cloned too; force the body to start at 1.
    for node in body_section._sectPr.findall(qn("w:pgNumType")):
        node.set(qn("w:start"), "1")
    body_section.header.is_linked_to_previous = False
    header(body_section)

    body(doc)
    figures(doc)

    doc.save(OUT)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
