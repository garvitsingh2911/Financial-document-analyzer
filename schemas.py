"""
Pydantic response models for the Financial Document Analyzer API.

Defines structured output schemas for analysis results and job management.
"""

from pydantic import BaseModel, ConfigDict, Field
from typing import Optional


class AnalysisResponse(BaseModel):
    """Structured response for a completed synchronous analysis."""

    status: str = Field(description="Status of the analysis: 'success' or 'error'")
    query: str = Field(description="The user's original query")
    file_processed: str = Field(description="Name of the uploaded file")
    analysis: str = Field(description="Full AI-generated analysis text")
    disclaimer: str = Field(description="Financial disclaimer")


class JobSubmittedResponse(BaseModel):
    """Response returned when a job is submitted to the async queue."""

    status: str = Field(default="queued", description="Always 'queued'")
    job_id: str = Field(description="Unique job identifier for polling")
    message: str = Field(description="Human-readable status message")


class JobStatusResponse(BaseModel):
    """Response returned when checking the status of a queued job."""

    job_id: str = Field(description="Unique job identifier")
    status: str = Field(description="Job status: 'pending', 'completed', or 'failed'")
    filename: Optional[str] = Field(default=None, description="Original filename")
    query: Optional[str] = Field(default=None, description="Analysis query")
    analysis: Optional[str] = Field(default=None, description="Analysis result (if completed)")
    disclaimer: Optional[str] = Field(default=None, description="Financial disclaimer")
    error_message: Optional[str] = Field(default=None, description="Error details (if failed)")
    created_at: Optional[str] = Field(default=None, description="Job creation timestamp")
    completed_at: Optional[str] = Field(default=None, description="Job completion timestamp")


class ErrorResponse(BaseModel):
    """Structured error response."""

    status: str = Field(default="error", description="Always 'error'")
    detail: str = Field(description="Human-readable error description")
