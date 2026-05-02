# app/ingestion/ingestor.py

from app.ingestion.pdf_parser import parse_pdf
from app.ingestion.web_parser import parse_web_url
from app.ingestion.youtube_parser import parse_youtube_url
from app.ingestion.chunker import chunk_text
from app.ingestion.embedder import embed_texts
from app.ingestion.vector_store import store_chunks
from app.core.notebook_store import add_source_to_notebook
from loguru import logger


def ingest_pdf(
    file_path: str,
    notebook_id: str,          # ← NEW
) -> dict:
    logger.info(f"Ingesting PDF: {file_path}")
    parsed = parse_pdf(file_path)
    return _run_pipeline(parsed, notebook_id)


def ingest_web_url(
    url: str,
    notebook_id: str,          # ← NEW
) -> dict:
    logger.info(f"Ingesting URL: {url}")
    parsed = parse_web_url(url)
    return _run_pipeline(parsed, notebook_id)


def ingest_youtube(
    url: str,
    notebook_id: str,          # ← NEW
) -> dict:
    logger.info(f"Ingesting YouTube: {url}")
    parsed = parse_youtube_url(url)
    return _run_pipeline(parsed, notebook_id)


def _run_pipeline(parsed, notebook_id: str) -> dict:

    # chunk
    logger.info("Chunking text...")
    chunks = chunk_text(
        text=parsed.content,
        metadata=parsed.metadata,
    )

    # embed
    logger.info("Creating embeddings...")
    chunk_texts = [chunk.text for chunk in chunks]
    embeddings = embed_texts(chunk_texts)
    metadatas = [chunk.metadata for chunk in chunks]

    # store with notebook_id
    logger.info("Storing in Qdrant...")
    store_chunks(
        chunks_texts=chunk_texts,
        embeddings=embeddings,
        metadatas=metadatas,
        notebook_id=notebook_id,   # ← PASS IT THROUGH
    )

    # update notebook metadata
    add_source_to_notebook(
        notebook_id=notebook_id,
        filename=parsed.metadata.get("filename", "unknown"),
        source_type=parsed.source_type,
        chunks=len(chunks),
    )

    return {
        "status": "success",
        "notebook_id": notebook_id,
        "source_type": parsed.source_type,
        "filename": parsed.metadata.get("filename", "unknown"),
        "total_chunks": len(chunks),
        "message": f"Successfully ingested {len(chunks)} chunks",
    }