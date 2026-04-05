# app/ingestion/web_parser.py

import trafilatura
from loguru import logger
from app.ingestion.pdf_parser import ParsedDocument


def parse_web_url(url: str) -> ParsedDocument:

    # ── Guard Clause ────────────────────────
    if not url.startswith(("http://", "https://")):
        raise ValueError(
            f"Invalid URL. Must start with http:// or https://"
        )

    logger.info(f"Fetching URL: {url}")

    # ── Download the webpage ─────────────────
    downloaded = trafilatura.fetch_url(url)

    if not downloaded:
        raise ValueError(
            f"Could not download content from: {url}"
        )

    # ── Extract clean text ───────────────────
    text = trafilatura.extract(
        downloaded,
        include_headings=True,
        include_links=False,
        include_images=False,
    )

    if not text or not text.strip():
        raise ValueError(
            f"No readable content found at: {url}"
        )

    logger.info(
        f"Extracted {len(text)} characters from {url}"
    )

    # ── Return same structure as pdf_parser ──
    return ParsedDocument(
        content=text,
        metadata={
            "url": url,
            "filename": url,
            "total_pages": 1,
            "source_type": "web",
        },
        source_type="web",
        total_pages=1,
    )