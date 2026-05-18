"""Report export helpers for Markdown, DOCX, and PDF downloads."""

from __future__ import annotations

from io import BytesIO
from typing import Iterable, List
from xml.sax.saxutils import escape

from docx import Document
from docx.shared import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def build_docx_report(report_markdown: str) -> bytes:
    buffer = BytesIO()
    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.55)
    section.bottom_margin = Inches(0.55)
    section.left_margin = Inches(0.65)
    section.right_margin = Inches(0.65)

    styles = document.styles
    styles["Normal"].font.name = "Arial"
    styles["Normal"].font.size = Pt(10)

    for raw_line in report_markdown.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            document.add_heading(_plain(line[2:]), level=0)
        elif line.startswith("## "):
            document.add_heading(_plain(line[3:]), level=1)
        elif line.startswith("- "):
            document.add_paragraph(_plain(line[2:]), style="List Bullet")
        else:
            document.add_paragraph(_plain(line))

    document.save(buffer)
    return buffer.getvalue()


def build_pdf_report(report_markdown: str) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.55 * inch,
        leftMargin=0.55 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title="Phase 1 OOS Investigation Report",
    )
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=colors.HexColor("#10201c"),
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=12,
            leading=15,
            textColor=colors.HexColor("#0f766e"),
            spaceBefore=10,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BodyTight",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            name="BulletTight",
            parent=styles["BodyTight"],
            leftIndent=14,
            firstLineIndent=-8,
        )
    )

    story: List[object] = []
    for raw_line in report_markdown.splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
        elif line.startswith("# "):
            story.append(Paragraph(escape(_plain(line[2:])), styles["ReportTitle"]))
        elif line.startswith("## "):
            story.append(Paragraph(escape(_plain(line[3:])), styles["SectionHeading"]))
        elif line.startswith("- "):
            story.append(Paragraph(escape(_plain(line[2:])), styles["BulletTight"], bulletText="-"))
        else:
            story.append(Paragraph(escape(_plain(line)), styles["BodyTight"]))

    doc.build(story)
    return buffer.getvalue()


def build_printable_html_report(report_markdown: str) -> bytes:
    body = "\n".join(_html_line(line) for line in report_markdown.splitlines())
    html = f"""<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Phase 1 OOS Investigation Report</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 32px; color: #16211f; line-height: 1.45; }}
    h1 {{ font-size: 24px; margin-bottom: 18px; }}
    h2 {{ font-size: 16px; color: #0f766e; margin-top: 22px; border-bottom: 1px solid #d6e5e1; padding-bottom: 4px; }}
    li {{ margin-bottom: 5px; }}
    .note {{ margin-top: 24px; font-size: 12px; color: #5f6f6a; }}
  </style>
</head>
<body>
{body}
</body>
</html>
"""
    return html.encode("utf-8")


def _html_line(line: str) -> str:
    stripped = line.strip()
    if not stripped:
        return ""
    if stripped.startswith("# "):
        return f"<h1>{escape(_plain(stripped[2:]))}</h1>"
    if stripped.startswith("## "):
        return f"<h2>{escape(_plain(stripped[3:]))}</h2>"
    if stripped.startswith("- "):
        return f"<ul><li>{escape(_plain(stripped[2:]))}</li></ul>"
    return f"<p>{escape(_plain(stripped))}</p>"


def _plain(text: str) -> str:
    return text.replace("**", "").replace("__", "").strip()


def markdown_file_bytes(text: str) -> bytes:
    return text.encode("utf-8")


def combined_markdown_pack(documents: Iterable[tuple[str, str]]) -> bytes:
    parts = []
    for title, content in documents:
        parts.append(f"# {title}\n\n{content.strip()}\n")
    return "\n\n".join(parts).encode("utf-8")

