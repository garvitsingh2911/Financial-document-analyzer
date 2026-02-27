"""
Background queue worker for the Financial Document Analyzer.

Provides an in-process async queue for handling concurrent analysis requests.
Uses asyncio.Queue for task management and a configurable number of workers.
For production scale, swap this with Redis Queue / Celery.
"""

import asyncio
import os

from config import logger, FINANCIAL_DISCLAIMER, UPLOAD_DIR
from crew import run_crew
from database import save_pending_job, save_completed_result, save_failed_result


class AnalysisQueue:
    """In-process async queue for financial document analysis jobs.

    Manages a pool of background workers that process analysis requests
    concurrently without blocking the FastAPI event loop.
    """

    def __init__(self, num_workers: int = 2):
        """Initialize the queue with a configurable number of workers.

        Args:
            num_workers: Number of concurrent worker tasks (default: 2).
        """
        self.queue: asyncio.Queue = asyncio.Queue()
        self.num_workers = num_workers
        self.workers: list[asyncio.Task] = []

    async def start(self) -> None:
        """Start the background worker tasks."""
        for i in range(self.num_workers):
            worker = asyncio.create_task(self._worker(f"worker-{i}"))
            self.workers.append(worker)
        logger.info("Started %d analysis queue workers", self.num_workers)

    async def stop(self) -> None:
        """Gracefully stop all workers after draining pending jobs."""
        # Wait for all enqueued jobs to finish before shutting down
        if not self.queue.empty():
            logger.info("Draining %d pending jobs before shutdown...", self.queue.qsize())
            await self.queue.join()
        for worker in self.workers:
            worker.cancel()
        await asyncio.gather(*self.workers, return_exceptions=True)
        logger.info("All analysis queue workers stopped")

    async def submit(self, job_id: str, query: str, file_path: str, filename: str) -> None:
        """Submit an analysis job to the queue.

        Args:
            job_id: Unique job identifier.
            query: User's analysis query.
            file_path: Path to the saved PDF file.
            filename: Original uploaded filename.
        """
        await asyncio.to_thread(save_pending_job, job_id, filename, query)
        await self.queue.put({
            "job_id": job_id,
            "query": query,
            "file_path": file_path,
            "filename": filename,
        })
        logger.info("Job %s submitted to queue (queue size: %d)", job_id, self.queue.qsize())

    async def _worker(self, name: str) -> None:
        """Background worker that processes jobs from the queue.

        Args:
            name: Worker identifier for logging.
        """
        logger.info("Queue %s started", name)
        while True:
            try:
                job = await self.queue.get()
                job_id = job["job_id"]

                logger.info("%s processing job %s", name, job_id)

                try:
                    # Run crew analysis in a thread to avoid blocking
                    result = await asyncio.to_thread(
                        run_crew,
                        query=job["query"],
                        file_path=job["file_path"],
                    )

                    save_completed_result(job_id, str(result), FINANCIAL_DISCLAIMER)
                    logger.info("%s completed job %s", name, job_id)

                except Exception as e:
                    logger.error("%s job %s failed: %s", name, job_id, str(e))
                    save_failed_result(job_id, str(e))

                finally:
                    # Clean up uploaded file
                    file_path = job["file_path"]
                    if file_path and os.path.exists(file_path):
                        try:
                            os.remove(file_path)
                            logger.info("Cleaned up file: %s", file_path)
                        except OSError as e:
                            logger.warning("Cleanup failed for '%s': %s", file_path, str(e))

                    self.queue.task_done()

            except asyncio.CancelledError:
                logger.info("Queue %s shutting down", name)
                break
            except Exception as e:
                logger.error("Unexpected error in %s: %s", name, str(e))


# Singleton queue instance
analysis_queue = AnalysisQueue(num_workers=2)
