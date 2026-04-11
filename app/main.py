"""FastAPI application — routes and static file serving."""
from __future__ import annotations
import asyncio
import os
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .pipeline import process_case
from .document_parser import ingest_file


BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"
TEST_CASES_DIR = BASE_DIR / "test_cases"


@asynccontextmanager
async def lifespan(app):
    """Start email poller on startup if credentials are configured."""
    from .email_service import is_configured, start_email_poller
    poller_task = None
    if is_configured():
        poller_task = asyncio.create_task(start_email_poller())
    else:
        import sys
        print("[EMAIL] No email credentials configured. Poller disabled.", file=sys.stderr)
        print("[EMAIL] Set EMAIL_ADDRESS and EMAIL_PASSWORD env vars to enable.", file=sys.stderr)
    yield
    if poller_task:
        poller_task.cancel()


app = FastAPI(
    title="IstruttorIA",
    description="Pre-istruttoria copilot per OSP Eventi",
    lifespan=lifespan,
)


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
        from .case_store import save_case
        from .pipeline import send_queued_emails
        pid = save_case(result)
        result["pratica_id"] = pid
        result["pratica_url"] = f"/pratica/{pid}"
        await send_queued_emails(result, f"/pratica/{pid}")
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
        from .case_store import save_case
        from .pipeline import send_queued_emails
        pid = save_case(result)
        result["pratica_id"] = pid
        result["pratica_url"] = f"/pratica/{pid}"
        await send_queued_emails(result, f"/pratica/{pid}")
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# --- Pratica (case) endpoints ---

@app.get("/pratica/{pratica_id}", response_class=HTMLResponse)
async def pratica_page(pratica_id: str):
    """Serve the results page for a specific case."""
    from .case_store import get_case
    case = get_case(pratica_id)
    if not case:
        raise HTTPException(status_code=404, detail="Pratica non trovata")
    html_path = STATIC_DIR / "index.html"
    return html_path.read_text(encoding="utf-8")


@app.get("/api/pratica/{pratica_id}")
async def get_pratica(pratica_id: str):
    """Get the JSON result of a processed case."""
    from .case_store import get_case
    case = get_case(pratica_id)
    if not case:
        raise HTTPException(status_code=404, detail="Pratica non trovata")
    return JSONResponse(content=case)


# --- Email endpoints ---

@app.get("/api/email-status")
async def email_status():
    """Check if email polling is active."""
    from .email_service import is_configured
    from .email_store import get_all
    return {
        "polling_active": is_configured(),
        "emails_processed": len(get_all()),
    }


@app.get("/api/emails")
async def list_emails():
    """List all emails processed by the system."""
    from .email_store import get_all
    return {"emails": get_all()}


@app.get("/api/emails/{email_id:path}")
async def get_email_detail(email_id: str):
    """Get details of a specific processed email."""
    from .email_store import get_by_id
    record = get_by_id(email_id)
    if not record:
        raise HTTPException(status_code=404, detail="Email not found")
    return record


# Mount static files last so routes take priority
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
