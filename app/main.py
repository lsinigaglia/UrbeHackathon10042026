"""FastAPI application — routes and static file serving."""
from __future__ import annotations
import os
import tempfile
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .pipeline import process_case
from .document_parser import ingest_file

app = FastAPI(title="IstruttorIA", description="Pre-istruttoria copilot per OSP Eventi")

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEST_CASES_DIR = BASE_DIR / "test_cases"


@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = STATIC_DIR / "index.html"
    return html_path.read_text(encoding="utf-8")


@app.get("/api/test-cases")
async def list_test_cases():
    """List available test cases."""
    cases = []
    if TEST_CASES_DIR.is_dir():
        for d in sorted(TEST_CASES_DIR.iterdir()):
            if d.is_dir() and not d.name.startswith("."):
                files = [f.name for f in sorted(d.iterdir()) if f.is_file() and not f.name.startswith(".") and f.name != "_meta.txt"]
                # Read description from _meta.txt if present
                meta_path = d / "_meta.txt"
                description = ""
                if meta_path.exists():
                    description = meta_path.read_text(encoding="utf-8").strip()
                cases.append({
                    "id": d.name,
                    "name": d.name.replace("_", " ").title(),
                    "description": description,
                    "files": files,
                    "file_count": len(files),
                })
    return {"cases": cases}


@app.post("/api/process-test-case/{case_id}")
async def process_test_case(case_id: str):
    """Process a pre-loaded test case."""
    case_path = TEST_CASES_DIR / case_id
    if not case_path.is_dir():
        raise HTTPException(status_code=404, detail=f"Test case not found: {case_id}")

    try:
        result = await process_case(case_folder=str(case_path))
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/process-upload")
async def process_uploaded_files(files: list[UploadFile] = File(...)):
    """Process uploaded files as a case."""
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded")

    ingested = []
    with tempfile.TemporaryDirectory() as tmpdir:
        for upload in files:
            tmp_path = Path(tmpdir) / upload.filename
            content = await upload.read()
            tmp_path.write_bytes(content)
            ingested.append(ingest_file(tmp_path))

    try:
        result = await process_case(files=ingested)
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# Mount static files last so routes take priority
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
