# app/core/notebook_store.py

import json
import uuid
from datetime import datetime
from pathlib import Path
from loguru import logger


# where we store notebook metadata
NOTEBOOKS_FILE = Path("data/notebooks.json")


def _load_notebooks() -> dict:
    # read notebooks from disk
    if not NOTEBOOKS_FILE.exists():
        return {}
    
    with open(NOTEBOOKS_FILE, "r") as f:
        return json.load(f)


def _save_notebooks(notebooks: dict):
    # save notebooks to disk
    NOTEBOOKS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )
    with open(NOTEBOOKS_FILE, "w") as f:
        json.dump(notebooks, f, indent=2)


def create_notebook(name: str) -> dict:
    notebooks = _load_notebooks()
    
    # generate unique ID
    notebook_id = f"nb_{uuid.uuid4().hex[:8]}"
    
    notebook = {
        "id": notebook_id,
        "name": name,
        "created_at": datetime.now().isoformat(),
        "sources": [],
        "total_chunks": 0,
    }
    
    notebooks[notebook_id] = notebook
    _save_notebooks(notebooks)
    
    logger.info(f"Created notebook: {name} ({notebook_id})")
    return notebook


def get_all_notebooks() -> list:
    notebooks = _load_notebooks()
    # return as list sorted by creation date
    return sorted(
        notebooks.values(),
        key=lambda x: x["created_at"],
        reverse=True,
    )


def get_notebook(notebook_id: str) -> dict:
    notebooks = _load_notebooks()
    
    if notebook_id not in notebooks:
        raise ValueError(f"Notebook not found: {notebook_id}")
    
    return notebooks[notebook_id]


def add_source_to_notebook(
    notebook_id: str,
    filename: str,
    source_type: str,
    chunks: int,
) -> dict:
    notebooks = _load_notebooks()
    
    if notebook_id not in notebooks:
        raise ValueError(f"Notebook not found: {notebook_id}")
    
    source = {
        "filename": filename,
        "source_type": source_type,
        "chunks": chunks,
        "added_at": datetime.now().isoformat(),
    }
    
    notebooks[notebook_id]["sources"].append(source)
    notebooks[notebook_id]["total_chunks"] += chunks
    
    _save_notebooks(notebooks)
    
    logger.info(
        f"Added source {filename} to notebook {notebook_id}"
    )
    return notebooks[notebook_id]


def delete_notebook(notebook_id: str):
    notebooks = _load_notebooks()
    
    if notebook_id not in notebooks:
        raise ValueError(f"Notebook not found: {notebook_id}")
    
    name = notebooks[notebook_id]["name"]
    del notebooks[notebook_id]
    _save_notebooks(notebooks)
    
    logger.info(f"Deleted notebook: {name} ({notebook_id})")