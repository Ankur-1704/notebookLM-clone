# app/api/routes.py

from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from loguru import logger
from app.ingestion.ingestor import (
    ingest_pdf, ingest_web_url, ingest_youtube
)
from app.retrieval.searcher import search, build_context
from app.reasoning.fast_research import fast_research
from app.outputs.report import generate_report
from app.outputs.flashcards import generate_flashcards
from app.outputs.quiz import generate_quiz
from app.core.notebook_store import (
    create_notebook,
    get_all_notebooks,
    get_notebook,
    delete_notebook,
)
import shutil
import os

router = APIRouter()

UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


# ── Notebook Endpoints ───────────────────────


class NotebookCreate(BaseModel):
    name: str


@router.post("/notebooks")
async def create_notebook_endpoint(body: NotebookCreate):
    if not body.name.strip():
        raise HTTPException(
            status_code=400,
            detail="Notebook name cannot be empty"
        )
    notebook = create_notebook(body.name)
    return notebook


@router.get("/notebooks")
async def get_notebooks_endpoint():
    notebooks = get_all_notebooks()
    return {"notebooks": notebooks}


@router.get("/notebooks/{notebook_id}")
async def get_notebook_endpoint(notebook_id: str):
    try:
        notebook = get_notebook(notebook_id)
        return notebook
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.delete("/notebooks/{notebook_id}")
async def delete_notebook_endpoint(notebook_id: str):
    try:
        # delete chunks from Qdrant first
        delete_notebook_chunks(notebook_id)
        # then delete notebook metadata
        delete_notebook(notebook_id)
        return {"message": "Notebook deleted successfully"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ── Ingestion Endpoints ──────────────────────


@router.post("/notebooks/{notebook_id}/ingest/pdf")
async def ingest_pdf_endpoint(
    notebook_id: str,
    file: UploadFile = File(...)
):
    if not file.filename.endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    file_path = os.path.join(UPLOAD_DIR, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        result = ingest_pdf(file_path, notebook_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


class URLRequest(BaseModel):
    url: str


@router.post("/notebooks/{notebook_id}/ingest/url")
async def ingest_url_endpoint(
    notebook_id: str,
    request: URLRequest
):
    try:
        result = ingest_web_url(request.url, notebook_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/notebooks/{notebook_id}/ingest/youtube")
async def ingest_youtube_endpoint(
    notebook_id: str,
    request: URLRequest
):
    if "youtube.com" not in request.url and \
       "youtu.be" not in request.url:
        raise HTTPException(
            status_code=400,
            detail="Must be a valid YouTube URL"
        )
    try:
        result = ingest_youtube(request.url, notebook_id)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ── Research Endpoints ───────────────────────


class ResearchRequest(BaseModel):
    question: str
    top_k: int = 3


@router.post("/notebooks/{notebook_id}/research/fast")
async def fast_research_endpoint(
    notebook_id: str,
    request: ResearchRequest
):
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty"
        )
    result = await fast_research(
        question=request.question,
        notebook_id=notebook_id,
        top_k=request.top_k,
    )
    return result


# ── Output Endpoints ─────────────────────────


class OutputRequest(BaseModel):
    topic: str
    top_k: int = 5


@router.post("/notebooks/{notebook_id}/output/report")
async def report_endpoint(
    notebook_id: str,
    request: OutputRequest
):
    result = await generate_report(
        topic=request.topic,
        notebook_id=notebook_id,
        top_k=request.top_k,
    )
    return result


@router.post("/notebooks/{notebook_id}/output/flashcards")
async def flashcards_endpoint(
    notebook_id: str,
    request: OutputRequest
):
    result = await generate_flashcards(
        topic=request.topic,
        notebook_id=notebook_id,
        top_k=request.top_k,
    )
    return result


@router.post("/notebooks/{notebook_id}/output/quiz")
async def quiz_endpoint(
    notebook_id: str,
    request: OutputRequest
):
    result = await generate_quiz(
        topic=request.topic,
        notebook_id=notebook_id,
        top_k=request.top_k,
    )
    return result