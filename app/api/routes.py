# app/api/routes.py

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from loguru import logger
from app.ingestion.ingestor import (
    ingest_pdf,
    ingest_web_url,
    ingest_youtube,
)
from app.retrieval.searcher import search, build_context
from app.reasoning.fast_research import fast_research
import shutil
import os

router = APIRouter()

UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── PDF Ingestion ────────────────────────────


@router.post("/ingest/pdf")
async def ingest_pdf_endpoint(
    file: UploadFile = File(...)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    file_path = os.path.join(UPLOAD_DIR, file.filename)
    logger.info(f"Receiving file: {file.filename}")

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    result = ingest_pdf(file_path)
    return result


# ── Web URL Ingestion ────────────────────────


class URLRequest(BaseModel):
    url: str


@router.post("/ingest/url")
async def ingest_url_endpoint(request: URLRequest):

    if not request.url.strip():
        raise HTTPException(
            status_code=400,
            detail="URL cannot be empty"
        )

    logger.info(f"Ingesting URL: {request.url}")
    result = ingest_web_url(request.url)
    return result


# ── YouTube Ingestion ────────────────────────


@router.post("/ingest/youtube")
async def ingest_youtube_endpoint(request: URLRequest):

    if "youtube.com" not in request.url and \
       "youtu.be" not in request.url:
        raise HTTPException(
            status_code=400,
            detail="Must be a valid YouTube URL"
        )

    try:
        logger.info(f"Ingesting YouTube: {request.url}")
        result = ingest_youtube(request.url)
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to process YouTube video: {str(e)}"
        )


# ── Search ───────────────────────────────────


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5


@router.post("/search")
async def search_endpoint(request: SearchRequest):

    if not request.query.strip():
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    results = search(
        query=request.query,
        top_k=request.top_k,
    )

    if not results:
        return {
            "query": request.query,
            "results": [],
            "context": "",
            "message": "No results found"
        }

    context = build_context(results)

    return {
        "query": request.query,
        "total_results": len(results),
        "results": [
            {
                "text": r.text,
                "score": r.score,
                "metadata": r.metadata,
            }
            for r in results
        ],
        "context": context,
    }


# ── Fast Research ────────────────────────────


class ResearchRequest(BaseModel):
    question: str
    top_k: int = 3


@router.post("/research/fast")
async def fast_research_endpoint(
    request: ResearchRequest
):
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )

    result = await fast_research(
        question=request.question,
        top_k=request.top_k,
    )

    return result