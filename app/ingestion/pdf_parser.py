
# app/ingestion/pdf_parser.py

import fitz                        
from pathlib import Path           
from loguru import logger          
from dataclasses import dataclass  


@dataclass
class ParsedDocument:
    content: str        # the full extracted text
    metadata: dict      # info ABOUT the document
    source_type: str    # "pdf", "web", "youtube" later
    total_pages: int    # how many pages were extracted


def parse_pdf(file_path: str) -> ParsedDocument:
    
    # ── Guard Clauses ──────────────────────────
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(
            f"PDF not found at: {file_path}"
        )
    
    if path.suffix.lower() != ".pdf":
        raise ValueError(
            f"This is not a PDF file: {file_path}"
        )
    
    # ── Open and Read ──────────────────────────
    logger.info(f"Opening PDF: {path.name}")
    doc = fitz.open(file_path)
    
    full_text = []
    
    for page_num, page in enumerate(doc, start=1):
        text = page.get_text()
        if text.strip():
            full_text.append(
                f"[Page {page_num}]\n{text}"
            )
    
    # ── Close and Return ───────────────────────
    total_pages = len(doc)
    doc.close()
    
    combined_text = "\n\n".join(full_text)
    
    logger.info(
        f"Done! Extracted {total_pages} pages from {path.name}"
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