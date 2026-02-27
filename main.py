"""
FastAPI entrypoint for the Financial Document Analyzer.

Provides a REST API to upload financial PDFs and receive AI-powered analysis.
Supports both synchronous (blocking) and asynchronous (queue-based) processing.
Includes database persistence for all analysis results.
"""

import os
import uuid
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException

from config import (
    logger,
    MAX_FILE_SIZE_BYTES,
    MAX_FILE_SIZE_MB,
    ALLOWED_CONTENT_TYPES,
    PDF_MAGIC_BYTES,
    UPLOAD_DIR,
    FINANCIAL_DISCLAIMER,
)
from schemas import (
    AnalysisResponse,
    JobSubmittedResponse,
    JobStatusResponse,
    ErrorResponse,
)
from crew import run_crew
from database import (
    init_database,
    get_result_by_job_id,
    get_recent_results,
    save_pending_job,
    save_completed_result,
)
from queue_worker import analysis_queue


# --- Application Lifecycle ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage startup and shutdown of background services."""
    # Startup
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    init_database()
    await analysis_queue.start()
    logger.info("Financial Document Analyzer started")
    yield
    # Shutdown
    await analysis_queue.stop()
    logger.info("Financial Document Analyzer stopped")


app = FastAPI(
    title="Financial Document Analyzer",
    description=(
        "AI-powered financial document analysis system. Upload PDF documents "
        "and receive structured investment insights, risk assessments, and "
        "financial metric summaries."
    ),
    version="2.0.0",
    lifespan=lifespan,
)


# --- Utility Functions ---

def validate_pdf_file(content: bytes, content_type: str) -> None:
    """Validate that the uploaded file is a legitimate PDF.

    Args:
        content: Raw file bytes.
        content_type: MIME type from the upload.

    Raises:
        HTTPException: If validation fails.
    """
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid file type '{content_type}'. Only PDF files are accepted.",
        )

    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File size exceeds the maximum limit of {MAX_FILE_SIZE_MB}MB.",
        )

    if not content.startswith(PDF_MAGIC_BYTES):
        raise HTTPException(
            status_code=400,
            detail="File does not appear to be a valid PDF document.",
        )


def save_upload(content: bytes) -> tuple[str, str]:
    """Save uploaded file content to disk.

    Args:
        content: Raw file bytes.

    Returns:
        Tuple of (job_id, file_path).
    """
    job_id = str(uuid.uuid4())
    file_path = os.path.join(UPLOAD_DIR, f"financial_document_{job_id}.pdf")
    with open(file_path, "wb") as f:
        f.write(content)
    return job_id, file_path


# --- API Endpoints ---

@app.get("/")
async def root():
    """Health check endpoint."""
    return {"message": "Financial Document Analyzer API is running"}


@app.post(
    "/analyze",
    response_model=AnalysisResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Analyze a financial document (synchronous)",
    description="Upload a PDF and wait for the full analysis to complete. "
    "Suitable for smaller documents. For large documents, use /analyze/async.",
)
async def analyze_document_endpoint(
    file: UploadFile = File(...),
    query: str = Form(
        default="Analyze this financial document for key financial metrics and insights"
    ),
):
    """Analyze a financial document synchronously and return structured insights."""
    file_path = ""

    try:
        content = await file.read()
        content_type = file.content_type or ""
        validate_pdf_file(content, content_type)

        job_id, file_path = save_upload(content)

        logger.info(
            "Sync analysis: name='%s', size=%d bytes, job=%s",
            file.filename, len(content), job_id,
        )

        # Record the job BEFORE running analysis so crashes still have a DB record
        save_pending_job(job_id, file.filename, query)

        # Run crew analysis in a thread to avoid blocking the event loop
        result = await asyncio.to_thread(
            run_crew, query=query.strip(), file_path=file_path
        )

        save_completed_result(job_id, str(result), FINANCIAL_DISCLAIMER)

        return AnalysisResponse(
            status="success",
            query=query,
            file_processed=file.filename,
            analysis=str(result),
            disclaimer=FINANCIAL_DISCLAIMER,
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error("Error processing document: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the financial document. Please try again.",
        )

    finally:
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info("Cleaned up temp file: %s", file_path)
            except OSError as e:
                logger.warning("Cleanup failed for '%s': %s", file_path, str(e))


@app.post(
    "/analyze/async",
    response_model=JobSubmittedResponse,
    responses={400: {"model": ErrorResponse}},
    summary="Submit a document for async analysis",
    description="Upload a PDF and receive a job_id immediately. "
    "Poll /jobs/{job_id} to check when the analysis is complete.",
)
async def analyze_document_async(
    file: UploadFile = File(...),
    query: str = Form(
        default="Analyze this financial document for key financial metrics and insights"
    ),
):
    """Submit a financial document for asynchronous analysis via the queue."""
    try:
        content = await file.read()
        content_type = file.content_type or ""
        validate_pdf_file(content, content_type)

        job_id, file_path = save_upload(content)

        logger.info(
            "Async analysis: name='%s', size=%d bytes, job=%s",
            file.filename, len(content), job_id,
        )

        # Submit to the background queue — returns immediately
        await analysis_queue.submit(
            job_id=job_id,
            query=query.strip(),
            file_path=file_path,
            filename=file.filename,
        )

        return JobSubmittedResponse(
            status="queued",
            job_id=job_id,
            message=f"Analysis job submitted. Poll GET /jobs/{job_id} for results.",
        )

    except HTTPException:
        raise

    except Exception as e:
        logger.error("Error submitting async job: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="Failed to submit analysis job. Please try again.",
        )


@app.get(
    "/jobs/{job_id}",
    response_model=JobStatusResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Check the status of an analysis job",
)
async def get_job_status(job_id: str):
    """Retrieve the status and results of an analysis job by its ID."""
    result = get_result_by_job_id(job_id)

    if not result:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found.")

    return JobStatusResponse(
        job_id=result["job_id"],
        status=result["status"],
        filename=result["filename"],
        query=result["query"],
        analysis=result.get("analysis"),
        disclaimer=result.get("disclaimer"),
        error_message=result.get("error_message"),
        created_at=result.get("created_at"),
        completed_at=result.get("completed_at"),
    )


@app.get(
    "/jobs",
    response_model=list[JobStatusResponse],
    summary="List recent analysis jobs",
)
async def list_jobs(limit: int = 20):
    """Retrieve the most recent analysis jobs."""
    results = get_recent_results(limit=min(limit, 100))

    return [
        JobStatusResponse(
            job_id=r["job_id"],
            status=r["status"],
            filename=r["filename"],
            query=r["query"],
            analysis=r.get("analysis"),
            disclaimer=r.get("disclaimer"),
            error_message=r.get("error_message"),
            created_at=r.get("created_at"),
            completed_at=r.get("completed_at"),
        )
        for r in results
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)