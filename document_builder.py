"""
document_builder.py — Assemble the SDS .docx from generated section results.

Applies fonts and styles per CORPFT-010522 Rev 009 Section 3:
  - Headings:   Arial, 14/12/11 pt bold
  - Body text:  Times New Roman 11 pt
  - Identifiers (backtick-wrapped): Courier New inline runs
"""
from __future__ import annotations

import re
from datetime import date
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor, Inches

from generator import SectionResult
from spec import (
    FONT_BODY,
    FONT_CODE,
    FONT_HEADING,
    MARGIN_CM,
    SIZE_BODY,
    SIZE_HEADING_1,
    SIZE_HEADING_2,
    SIZE_HEADING_3,
)



# Style setup
def _set_run_font(run, font_name: str, size_pt: int, bold: bool = False) -> None:
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    run.font.bold = bold


def _configure_heading_style(doc: Document, name: str, level: int) -> None:
    """Ensure the built-in Heading style uses Arial at the correct size."""
    style = doc.styles[name]
    font = style.font
    font.name = FONT_HEADING
    font.bold = True
    if level == 1:
        font.size = Pt(SIZE_HEADING_1)
    elif level == 2:
        font.size = Pt(SIZE_HEADING_2)
    else:
        font.size = Pt(SIZE_HEADING_3)
    # Remove automatic blue colour from built-in heading styles
    font.color.rgb = RGBColor(0, 0, 0)


def _configure_styles(doc: Document) -> None:
    _configure_heading_style(doc, "Heading 1", 1)
    _configure_heading_style(doc, "Heading 2", 2)
    _configure_heading_style(doc, "Heading 3", 3)

    # Body text style (create if absent)
    styles = doc.styles
    if "Body Text" not in [s.name for s in styles]:
        body_style = styles.add_style("Body Text", 1)  # 1 = paragraph style
    else:
        body_style = styles["Body Text"]
    body_style.font.name = FONT_BODY
    body_style.font.size = Pt(SIZE_BODY)
    body_style.font.bold = False


# Page margins
def _set_margins(doc: Document) -> None:
    for section in doc.sections:
        section.top_margin    = Cm(MARGIN_CM)
        section.bottom_margin = Cm(MARGIN_CM)
        section.left_margin   = Cm(MARGIN_CM)
        section.right_margin  = Cm(MARGIN_CM)


# Title block
def _add_title_block(
    doc: Document,
    sw_number: str,
    sw_name: str,
    doc_number: str = "[TBD]",
    revision: str = "001",
) -> None:
    title_para = doc.add_paragraph()
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = title_para.add_run(f"{sw_name}\nSoftware Design Specification")
    run.font.name = FONT_HEADING
    run.font.size = Pt(16)
    run.font.bold = True

    doc.add_paragraph()  # spacer

    meta_lines = [
        f"Document Number: {doc_number}",
        f"Revision: {revision}",
        f"Software Item: {sw_number}",
        f"Date: {date.today().strftime('%B %d, %Y')}",
        "Status: Draft",
    ]
    for line in meta_lines:
        p = doc.add_paragraph(line)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        for run in p.runs:
            run.font.name = FONT_BODY
            run.font.size = Pt(SIZE_BODY)

    doc.add_page_break()


# Inline identifier rendering (backtick → Courier New)

# Segment a text string into alternating (is_code, text) tuples
_BACKTICK_RE = re.compile(r"`([^`]+)`")
_BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")


def _add_rich_paragraph(doc: Document, text: str, style_name: str = "Body Text") -> None:
    """
    Add a paragraph with inline **bold** and `code` formatting.
    Uses Body Text style by default.
    """
    para = doc.add_paragraph(style=style_name)
    # Tokenise: split on **bold** and `code` markers
    # We process bold first, then inside each bold segment check for code
    tokens = _tokenise(text)
    for token_type, token_text in tokens:
        run = para.add_run(token_text)
        run.font.name = FONT_BODY
        run.font.size = Pt(SIZE_BODY)
        if token_type == "code":
            run.font.name = FONT_CODE
            run.font.size = Pt(SIZE_BODY)
        elif token_type == "bold":
            run.font.bold = True
        # else plain text — defaults already set above


def _tokenise(text: str) -> list[tuple[str, str]]:
    """
    Split text into tokens of type: "plain", "bold", "code".
    Handles **bold** and `code` markers. They do not nest.
    """
    combined = re.compile(r"\*\*([^*]+)\*\*|`([^`]+)`")
    tokens = []
    last = 0
    for m in combined.finditer(text):
        if m.start() > last:
            tokens.append(("plain", text[last:m.start()]))
        if m.group(1) is not None:
            tokens.append(("bold", m.group(1)))
        else:
            tokens.append(("code", m.group(2)))
        last = m.end()
    if last < len(text):
        tokens.append(("plain", text[last:]))
    return tokens


# Heading insertion

def _add_heading(doc: Document, section_id: str, heading: str, level: int) -> None:
    heading_text = f"{section_id}  {heading}"
    style_name = f"Heading {min(level, 3)}"
    h = doc.add_heading(heading_text, level=min(level, 3))
    # Re-apply fonts because Word inherits can override
    for run in h.runs:
        run.font.name = FONT_HEADING
        run.font.bold = True
        run.font.color.rgb = RGBColor(0, 0, 0)
        if level == 1:
            run.font.size = Pt(SIZE_HEADING_1)
        elif level == 2:
            run.font.size = Pt(SIZE_HEADING_2)
        else:
            run.font.size = Pt(SIZE_HEADING_3)


# Prose section rendering
def _add_prose(doc: Document, text: str) -> None:
    """
    Render prose text. Handles:
    - Blank-line-separated paragraphs
    - Numbered list items (lines starting with "1.", "2.", etc.)
    - Section labels like "INPUT GUARDRAILS:" as minor headings
    """
    paragraphs = text.split("\n\n")
    for block in paragraphs:
        block = block.strip()
        if not block:
            continue

        lines = block.splitlines()

        # Check if this block is a single ALL-CAPS label (sub-heading in prose)
        if len(lines) == 1 and lines[0].isupper() and lines[0].endswith(":"):
            p = doc.add_paragraph(lines[0])
            for run in p.runs:
                run.font.name = FONT_BODY
                run.font.size = Pt(SIZE_BODY)
                run.font.bold = True
            continue

        # Render line-by-line for numbered lists; otherwise as a single paragraph
        all_numbered = all(re.match(r"^\d+\.", l.strip()) for l in lines if l.strip())

        if all_numbered:
            for line in lines:
                line = line.strip()
                if line:
                    _add_rich_paragraph(doc, line)
        else:
            _add_rich_paragraph(doc, block)


# Table rendering
def _add_table(doc: Document, columns: list[str], rows: list[dict]) -> None:
    if not rows:
        doc.add_paragraph("N/A")
        return

    table = doc.add_table(rows=1 + len(rows), cols=len(columns))
    table.style = "Table Grid"

    # Header row
    hdr_cells = table.rows[0].cells
    for col_idx, col_name in enumerate(columns):
        cell = hdr_cells[col_idx]
        cell.text = col_name
        para = cell.paragraphs[0]
        for run in para.runs:
            run.font.name = FONT_BODY
            run.font.size = Pt(SIZE_BODY)
            run.font.bold = True

    # Data rows
    for row_idx, row_data in enumerate(rows):
        row_cells = table.rows[row_idx + 1].cells
        for col_idx, col_name in enumerate(columns):
            cell_value = str(row_data.get(col_name, ""))
            cell = row_cells[col_idx]
            # Clear auto-added empty paragraph
            for para in cell.paragraphs:
                for run in para.runs:
                    run.clear()
            # Render with inline code/bold support
            para = cell.paragraphs[0]
            para.clear()
            tokens = _tokenise(cell_value)
            for token_type, token_text in tokens:
                run = para.add_run(token_text)
                run.font.name = FONT_BODY
                run.font.size = Pt(SIZE_BODY)
                if token_type == "code":
                    run.font.name = FONT_CODE
                elif token_type == "bold":
                    run.font.bold = True

    doc.add_paragraph()  # spacing after table


# Main builder
def build_document(
    results: list[SectionResult],
    sw_number: str,
    sw_name: str,
    output_path: str,
    doc_number: str = "[TBD]",
    revision: str = "001",
) -> None:
    """
    Assemble all SectionResults into a .docx file at output_path.
    """
    doc = Document()
    _set_margins(doc)
    _configure_styles(doc)
    _add_title_block(doc, sw_number, sw_name, doc_number, revision)

    for result in results:
        _add_heading(doc, result.section_id, result.heading, result.level)

        if result.is_table and result.rows is not None:
            columns = result.columns or list(result.rows[0].keys()) if result.rows else []
            _add_table(doc, columns, result.rows)
        elif result.prose:
            _add_prose(doc, result.prose)
        else:
            doc.add_paragraph("N/A")

    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    print(f"[document_builder] Saved: {path.resolve()}")
