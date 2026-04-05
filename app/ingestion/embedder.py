# app/ingestion/embedder.py

from sentence_transformers import SentenceTransformer
from loguru import logger
from typing import List
from app.core.config import get_settings

settings = get_settings()

# holds our model after first load
# None means not loaded yet
_model = None


def get_embedding_model() -> SentenceTransformer:
    global _model

    # only load if not already loaded
    if _model is None:
        logger.info(f"Loading embedding model: {settings.embedding_model}")
        logger.info("First time: downloads ~130MB, please wait...")
        _model = SentenceTransformer(settings.embedding_model)
        logger.info("Embedding model loaded!")

    return _model


def embed_texts(texts: List[str]) -> List[List[float]]:

    # get model (loads it if first time)
    model = get_embedding_model()

    logger.info(f"Creating embeddings for {len(texts)} chunks...")

    # convert all texts to vectors
    embeddings = model.encode(
        texts,
        batch_size=32,
        show_progress_bar=True,
        normalize_embeddings=True,
    )

    # convert numpy array to plain python list
    return embeddings.tolist()