"""
Database module for the Financial Document Analyzer.

Provides SQLite-based storage for analysis results and query history.
Uses the built-in sqlite3 module — no external database dependencies needed.
"""

import sqlite3
from datetime import datetime, timezone
from typing import Optional
from config import DATABASE_PATH, logger


def get_connection() -> sqlite3.Connection:
    """Get a database connection with row factory enabled.

    Returns:
        A sqlite3 Connection object.
    """
    conn = sqlite3.connect(DATABASE_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_database() -> None:
    """Create the database tables if they don't exist."""
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS analysis_results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id TEXT UNIQUE NOT NULL,
                filename TEXT NOT NULL,
                query TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                analysis TEXT,
                disclaimer TEXT,
                error_message TEXT,
                created_at TEXT NOT NULL,
                completed_at TEXT
            )
        """)
        conn.commit()
        logger.info("Database initialized at %s", DATABASE_PATH)
    finally:
        conn.close()


def save_pending_job(job_id: str, filename: str, query: str) -> None:
    """Save a new pending analysis job to the database.

    Args:
        job_id: Unique job identifier.
        filename: Original uploaded filename.
        query: User's analysis query.
    """
    conn = get_connection()
    try:
        conn.execute(
            """INSERT INTO analysis_results (job_id, filename, query, status, created_at)
               VALUES (?, ?, ?, 'pending', ?)""",
            (job_id, filename, query, datetime.now(timezone.utc).isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def save_completed_result(job_id: str, analysis: str, disclaimer: str) -> None:
    """Update a job with the completed analysis result.

    Args:
        job_id: Unique job identifier.
        analysis: The completed analysis text.
        disclaimer: Financial disclaimer text.
    """
    conn = get_connection()
    try:
        conn.execute(
            """UPDATE analysis_results
               SET status = 'completed', analysis = ?, disclaimer = ?,
                   completed_at = ?
               WHERE job_id = ?""",
            (analysis, disclaimer, datetime.now(timezone.utc).isoformat(), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def save_failed_result(job_id: str, error_message: str) -> None:
    """Update a job with a failure status and error message.

    Args:
        job_id: Unique job identifier.
        error_message: Description of what went wrong.
    """
    conn = get_connection()
    try:
        conn.execute(
            """UPDATE analysis_results
               SET status = 'failed', error_message = ?,
                   completed_at = ?
               WHERE job_id = ?""",
            (error_message, datetime.now(timezone.utc).isoformat(), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def get_result_by_job_id(job_id: str) -> Optional[dict]:
    """Retrieve an analysis result by job ID.

    Args:
        job_id: Unique job identifier.

    Returns:
        A dict with the result data, or None if not found.
    """
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM analysis_results WHERE job_id = ?", (job_id,)
        ).fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


def get_recent_results(limit: int = 20) -> list[dict]:
    """Retrieve the most recent analysis results.

    Args:
        limit: Maximum number of results to return.

    Returns:
        A list of result dicts, newest first.
    """
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM analysis_results ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
