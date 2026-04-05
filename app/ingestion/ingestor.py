# app/ingestion/ingestor.py

from app.ingestion.pdf_parser import parse_pdf
from app.ingestion.web_parser import parse_web_url
from app.ingestion.youtube_parser import parse_youtube_url
from app.ingestion.chunker import chunk_text
from app.ingestion.embedder import embed_texts
from app.ingestion.vector_store import store_chunks
from loguru import logger


def ingest_pdf(file_path: str) -> dict:

    logger.info(f"Starting PDF ingestion: {file_path}")

    # Stage 1 — Parse
    logger.info("Stage 1/4 → Parsing PDF...")
    parsed = parse_pdf(file_path)

    return _run_pipeline(parsed)


def ingest_web_url(url: str) -> dict:

    logger.info(f"Starting web ingestion: {url}")

    # Stage 1 — Parse
    logger.info("Stage 1/4 → Fetching web page...")
    parsed = parse_web_url(url)

    return _run_pipeline(parsed)


def ingest_youtube(url: str) -> dict:

    logger.info(f"Starting YouTube ingestion: {url}")

    # Stage 1 — Parse
    logger.info("Stage 1/4 → Fetching transcript...")
    parsed = parse_youtube_url(url)

    return _run_pipeline(parsed)


def _run_pipeline(parsed) -> dict:
    # Stage 2 — Chunk
    logger.info("Stage 2/4 → Chunking text...")
    chunks = chunk_text(
        text=parsed.content,
        metadata=parsed.metadata,
    )
    logger.info(f"Created {len(chunks)} chunks")

    # Stage 3 — Embed
    logger.info("Stage 3/4 → Creating embeddings...")
    chunk_texts = [chunk.text for chunk in chunks]
    embeddings = embed_texts(chunk_texts)
    metadatas = [chunk.metadata for chunk in chunks]

    # Stage 4 — Store
    logger.info("Stage 4/4 → Storing in Qdrant...")
    store_chunks(
        chunks_texts=chunk_texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )

    result = {
        "status": "success",
        "source_type": parsed.source_type,
        "filename": parsed.metadata.get(
            "filename", "unknown"
        ),
        "total_pages": parsed.total_pages,
        "total_chunks": len(chunks),
        "message": f"Successfully ingested {len(chunks)} chunks",
    }

    logger.info(f"Ingestion complete! {result}")
    return result