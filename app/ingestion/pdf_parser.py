# app/ingestion/pdf_parser.py

import fitz
from pathlib import Path
from loguru import logger
from dataclasses import dataclass
from typing import List


@dataclass
class ParsedDocument:
    content: str
    metadata: dict
    source_type: str
    total_pages: int


def extract_table_as_markdown(table) -> str:
    rows = table.extract()

    if not rows:
        return ""

    def clean_cell(cell) -> str:
        if cell is None:
            return ""
        text = str(cell).strip()
        text = text.replace("\n", " ")
        return text

    lines = []

    # header row
    header = rows[0]
    header_cells = [clean_cell(c) for c in header]
    lines.append("| " + " | ".join(header_cells) + " |")
    lines.append("|" + "|".join(["---"] * len(header)) + "|")

    # data rows
    for row in rows[1:]:
        cells = [clean_cell(c) for c in row]
        if any(c for c in cells):
            lines.append("| " + " | ".join(cells) + " |")

    return "\n".join(lines)


def is_heading(block_text: str) -> bool:
    text = block_text.strip()

    if not text:
        return False

    if text.isupper() and len(text.split()) <= 6:
        return True

    headings = [
        "abstract", "introduction", "conclusion",
        "references", "methodology", "results",
        "discussion", "related work", "background",
        "experiments", "evaluation", "acknowledgements",
        "appendix", "summary", "overview",
    ]

    first_line = text.split("\n")[0].lower().strip()
    for heading in headings:
        if first_line == heading or \
           first_line.startswith(heading):
            return True

    return False


def parse_pdf(file_path: str) -> ParsedDocument:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"PDF not found at: {file_path}"
        )

    if path.suffix.lower() != ".pdf":
        raise ValueError(
            f"Not a PDF file: {file_path}"
        )

    logger.info(f"Parsing PDF: {path.name}")

    doc = fitz.open(file_path)
    all_pages_text = []

    for page_num, page in enumerate(doc, start=1):
        page_parts = []
        page_parts.append(f"[Page {page_num}]")

        table_rects = []

        # Step 1 — extract tables
        tables = page.find_tables()

        if tables.tables:
            logger.info(
                f"Page {page_num}: "
                f"Found {len(tables.tables)} table(s)"
            )

        for table in tables.tables:
            try:
                markdown = extract_table_as_markdown(table)
                if markdown and len(markdown) > 20:
                    page_parts.append(
                        f"\n[TABLE]\n{markdown}\n[/TABLE]"
                    )
                    table_rects.append(table.bbox)
            except Exception as e:
                logger.warning(f"Could not parse table: {e}")

        # Step 2 — extract text blocks
        blocks = page.get_text("blocks")

        for block in blocks:
            block_type = block[6]
            block_text = block[4].strip()
            block_rect = fitz.Rect(block[:4])

            # skip image blocks
            if block_type == 1:
                page_parts.append("[FIGURE]")
                continue

            # skip empty blocks
            if not block_text:
                continue

            # skip blocks inside tables
            in_table = False
            for table_rect in table_rects:
                t_rect = fitz.Rect(table_rect)
                if t_rect.contains(block_rect):
                    in_table = True
                    break

            if in_table:
                continue

            # label headings
            if is_heading(block_text):
                page_parts.append(
                    f"\n=== {block_text.strip()} ==="
                )
            else:
                page_parts.append(block_text)

        page_text = "\n".join(page_parts)
        all_pages_text.append(page_text)

    total_pages = len(doc)
    doc.close()

    combined_text = "\n\n".join(all_pages_text)

    logger.info(
        f"Parsed {total_pages} pages from {path.name}"
    )

    return ParsedDocument(
        content=combined_text,
        metadata={
            "filename": path.name,
            "file_path": str(path),
            "total_pages": total_pages,
        },
        source_type="pdf",
        total_pages=total_pages,
    )