# app/ingestion/vector_store.py

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
)
from loguru import logger
from typing import List
from app.core.config import get_settings
import uuid

settings = get_settings()

# holds our connection after first connect
# None means not connected yet
_client = None


def get_qdrant_client() -> QdrantClient:
    global _client

    if _client is None:
        logger.info(
            f"Connecting to Qdrant at "
            f"{settings.qdrant_host}:{settings.qdrant_port}"
        )
        _client = QdrantClient(
            host=settings.qdrant_host,
            port=settings.qdrant_port,
        )
        logger.info("Connected to Qdrant!")

    return _client


def ensure_collection_exists():
    client = get_qdrant_client()

    # get names of all existing collections
    existing = client.get_collections().collections
    existing_names = [c.name for c in existing]

    if settings.qdrant_collection_name not in existing_names:
        logger.info(
            f"Creating collection: {settings.qdrant_collection_name}"
        )
        client.create_collection(
            collection_name=settings.qdrant_collection_name,
            vectors_config=VectorParams(
                size=settings.embedding_dimension,
                distance=Distance.COSINE,
            ),
        )
        logger.info("Collection created!")

    else:
        logger.info(
            f"Collection already exists: {settings.qdrant_collection_name}"
        )


def store_chunks(
    chunks_texts: List[str],
    embeddings: List[List[float]],
    metadatas: List[dict],
):
    client = get_qdrant_client()

    # make sure collection exists first
    ensure_collection_exists()

    # build list of points to store
    points = []

    for text, embedding, metadata in zip(
        chunks_texts, embeddings, metadatas
    ):
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "text": text,
                **metadata,
            }
        )
        points.append(point)

    # store everything in one batch
    client.upsert(
        collection_name=settings.qdrant_collection_name,
        points=points,
    )

    logger.info(f"Stored {len(points)} chunks in Qdrant")