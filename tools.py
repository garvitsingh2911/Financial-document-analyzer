"""
CrewAI tool definitions for the Financial Document Analyzer.

Provides a PDF reading tool that extracts text from uploaded financial documents.
Text is truncated to fit within LLM context window limits.
"""

from crewai.tools import tool
from langchain_community.document_loaders import PyPDFLoader
from config import logger, MAX_PDF_TEXT_CHARS


@tool("Read PDF Document")
def read_pdf_tool(file_path: str) -> str:
    """Read and extract text content from a PDF financial document.

    Args:
        file_path: Path to the PDF file to read.

    Returns:
        The text content of the PDF document (truncated if very large).
    """
    logger.info("Reading PDF from: %s", file_path)

    try:
        loader = PyPDFLoader(file_path=file_path)
        docs = loader.load()

        if not docs:
            return "Error: The PDF file appears to be empty or could not be parsed."

        full_text = ""
        for page in docs:
            content = page.page_content.strip()
            if content:
                # Collapse excessive blank lines
                while "\n\n\n" in content:
                    content = content.replace("\n\n\n", "\n\n")
                full_text += content + "\n\n"

        if not full_text.strip():
            return "Error: No readable text was extracted from the PDF."

        full_text = full_text.strip()

        # Truncate if text exceeds LLM context window limits
        if len(full_text) > MAX_PDF_TEXT_CHARS:
            logger.warning(
                "PDF text truncated from %d to %d characters",
                len(full_text),
                MAX_PDF_TEXT_CHARS,
            )
            full_text = full_text[:MAX_PDF_TEXT_CHARS] + (
                "\n\n[... Document truncated due to length. "
                "Analysis is based on the first portion of the document.]"
            )

        logger.info(
            "Successfully extracted %d characters from %d pages",
            len(full_text),
            len(docs),
        )
        return full_text

    except FileNotFoundError:
        logger.error("PDF file not found: %s", file_path)
        return f"Error: File not found at path '{file_path}'."
    except Exception as e:
        logger.error("Failed to read PDF: %s", str(e))
        return f"Error reading PDF: {str(e)}"