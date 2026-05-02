# app/ingestion/vector_store.py

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)
from loguru import logger
from typing import List, Optional
from app.core.config import get_settings
import uuid

settings = get_settings()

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
        logger.info("Collection already exists")


def store_chunks(
    chunks_texts: List[str],
    embeddings: List[List[float]],
    metadatas: List[dict],
    notebook_id: str,
):
    client = get_qdrant_client()
    ensure_collection_exists()

    points = []

    for text, embedding, metadata in zip(
        chunks_texts, embeddings, metadatas
    ):
        point = PointStruct(
            id=str(uuid.uuid4()),
            vector=embedding,
            payload={
                "text": text,
                "notebook_id": notebook_id,
                **metadata,
            }
        )
        points.append(point)

    client.upsert(
        collection_name=settings.qdrant_collection_name,
        points=points,
    )

    logger.info(
        f"Stored {len(points)} chunks "
        f"for notebook {notebook_id}"
    )


def search_chunks(
    query_vector: List[float],
    notebook_id: str,
    top_k: int = 5,
) -> list:
    client = get_qdrant_client()

    notebook_filter = Filter(
        must=[
            FieldCondition(
                key="notebook_id",
                match=MatchValue(value=notebook_id),
            )
        ]
    )

    results = client.search(
        collection_name=settings.qdrant_collection_name,
        query_vector=query_vector,
        query_filter=notebook_filter,
        limit=top_k,
        with_payload=True,
    )

    return results


def delete_notebook_chunks(notebook_id: str):
    client = get_qdrant_client()

    client.delete(
        collection_name=settings.qdrant_collection_name,
        points_selector=Filter(
            must=[
                FieldCondition(
                    key="notebook_id",
                    match=MatchValue(value=notebook_id),
                )
            ]
        ),
    )

    logger.info(
        f"Deleted all chunks for notebook {notebook_id}"
    )

    