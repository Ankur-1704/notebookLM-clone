# app/ingestion/chunker.py

from langchain_text_splitters import RecursiveCharacterTextSplitter
from loguru import logger
from dataclasses import dataclass
from typing import List
from app.core.config import get_settings

settings = get_settings()


@dataclass
class TextChunk:
    text: str
    chunk_index: int
    metadata: dict


def chunk_text(
    text: str,
    metadata: dict,
) -> List[TextChunk]:

    # Step 1 — create the smart splitter
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ".", " ", ""],
    )

    # Step 2 — actually split the text
    raw_chunks = splitter.split_text(text)

    logger.info(f"Split document into {len(raw_chunks)} chunks")

    # Step 3 — wrap each chunk in TextChunk dataclass
    chunks = []

    for index, chunk_content in enumerate(raw_chunks):
        chunk = TextChunk(
            text=chunk_content,
            chunk_index=index,
            metadata={
                **metadata,
                "chunk_index": index,
                "total_chunks": len(raw_chunks),
            }
        )
        chunks.append(chunk)
# test
    return chunks
