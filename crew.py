"""
CrewAI Crew assembly and execution for the Financial Document Analyzer.

Assembles all agents and tasks into a sequential crew and provides
a function to run the full analysis pipeline.
"""

from crewai import Crew, Process
from config import logger, LLM_PROVIDER
from agents import verifier, financial_analyst, investment_advisor, risk_assessor
from tasks import (
    verify_document,
    analyze_financial_document,
    investment_analysis,
    risk_assessment,
)


def run_crew(query: str, file_path: str) -> str:
    """Assemble and run the financial analysis crew.

    Args:
        query: The user's analysis query.
        file_path: Path to the uploaded PDF file.

    Returns:
        The full analysis result as a string.

    Raises:
        RuntimeError: If the LLM provider fails or the crew execution errors out.
    """
    logger.info("Starting crew analysis for query='%s', file='%s'", query, file_path)

    financial_crew = Crew(
        agents=[verifier, financial_analyst, investment_advisor, risk_assessor],
        tasks=[
            verify_document,
            analyze_financial_document,
            investment_analysis,
            risk_assessment,
        ],
        process=Process.sequential,
        verbose=True,
    )

    try:
        result = financial_crew.kickoff(inputs={"query": query, "file_path": file_path})
    except Exception as e:
        error_msg = str(e).lower()
        # Detect common LLM provider failures for clearer error reporting
        if any(kw in error_msg for kw in ("api key", "rate limit", "quota", "auth", "401", "429", "503")):
            logger.error(
                "LLM provider '%s' error: %s", LLM_PROVIDER, str(e), exc_info=True
            )
            raise RuntimeError(
                f"LLM provider ({LLM_PROVIDER}) failed: {e}. "
                "Check your API key and rate limits."
            ) from e
        logger.error("Crew execution failed: %s", str(e), exc_info=True)
        raise RuntimeError(f"Analysis failed: {e}") from e

    logger.info("Crew analysis completed successfully")
    return str(result)

