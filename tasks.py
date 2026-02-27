"""
CrewAI task definitions for the Financial Document Analyzer.

Only Task 1 reads the PDF. Tasks 2–4 consume context from the sequential pipeline.
All expected_output fields use JSON schemas to enforce structured, deterministic output.
"""

from crewai import Task
from agents import financial_analyst, verifier, investment_advisor, risk_assessor
from tools import read_pdf_tool


# --- Task 1: Document Verification ---
verify_document = Task(
    description=(
        "Read the document at: {file_path}\n"
        "Verify it is a financial document and extract ALL data points.\n\n"
        "Extract: document type, issuing entity, reporting period, "
        "sections present, and every financial figure (revenue, net income, "
        "EPS, margins, cash flow, debt, etc.).\n\n"
        "If not a financial document, state what it actually is.\n"
        "RULES: Only report data present in the document. Use 'N/A' for missing fields."
    ),
    expected_output=(
        "Return a JSON object:\n"
        "{\n"
        '  "document_type": "e.g. 10-K, 10-Q, earnings release",\n'
        '  "entity": "company name",\n'
        '  "reporting_period": "e.g. Q2 2025",\n'
        '  "sections_found": ["list of sections"],\n'
        '  "financial_data": {\n'
        '    "revenue": "value or N/A",\n'
        '    "net_income": "value or N/A",\n'
        '    "eps": "value or N/A",\n'
        '    "operating_margin": "value or N/A",\n'
        '    "free_cash_flow": "value or N/A",\n'
        '    "total_debt": "value or N/A",\n'
        '    "other_metrics": {}\n'
        "  },\n"
        '  "quality_issues": ["list any issues or empty array"]\n'
        "}"
    ),
    agent=verifier,
    tools=[read_pdf_tool],
    async_execution=False,
)

# --- Task 2: Financial Analysis ---
analyze_financial_document = Task(
    description=(
        "Using the verification report above, analyze the financial data.\n"
        "User query: {query}\n\n"
        "Analyze: revenue/income/EPS, financial ratios/margins, "
        "YoY or QoQ trends, management commentary, cash flow and balance sheet.\n\n"
        "RULES:\n"
        "- Do NOT re-read the PDF.\n"
        "- Only cite numbers from the verification report.\n"
        "- Use 'N/A' for unavailable metrics.\n"
        "- Do NOT fabricate figures, URLs, or data sources."
    ),
    expected_output=(
        "Return a JSON object:\n"
        "{\n"
        '  "executive_summary": "2-3 sentence overview",\n'
        '  "key_metrics": [\n'
        '    {"metric": "name", "value": "number", "context": "brief note"}\n'
        "  ],\n"
        '  "trends": [\n'
        '    {"trend": "description", "direction": "up|down|flat", "evidence": "data point"}\n'
        "  ],\n"
        '  "notable_items": ["significant disclosures or commentary"]\n'
        "}"
    ),
    agent=financial_analyst,
    async_execution=False,
)

# --- Task 3: Investment Outlook ---
investment_analysis = Task(
    description=(
        "Based on the financial analysis above, provide a SWOT-based outlook.\n"
        "User query: {query}\n\n"
        "RULES:\n"
        "- Base analysis ONLY on prior agents' findings.\n"
        "- Do NOT recommend buy/sell/hold actions or specific products.\n"
        "- Do NOT fabricate market data, URLs, or research.\n"
        "- End with informational-only disclaimer."
    ),
    expected_output=(
        "Return a JSON object:\n"
        "{\n"
        '  "strengths": ["positive indicators from document"],\n'
        '  "weaknesses": ["concerns or negative trends"],\n'
        '  "opportunities": ["growth areas mentioned or implied"],\n'
        '  "threats": ["risks that could impact the company"],\n'
        '  "disclaimer": "This analysis is for informational purposes only and does not constitute financial advice."\n'
        "}"
    ),
    agent=investment_advisor,
    async_execution=False,
)

# --- Task 4: Risk Assessment ---
risk_assessment = Task(
    description=(
        "Using prior agents' findings, perform a risk assessment.\n"
        "User query: {query}\n\n"
        "Evaluate: financial risks (debt, liquidity, concentration), "
        "operational risks, market/competitive risks, regulatory risks.\n\n"
        "RULES:\n"
        "- Only identify risks stated in or inferable from the data.\n"
        "- Label each risk as 'stated' or 'inferred'.\n"
        "- Assign severity: Low, Medium, or High.\n"
        "- Do NOT invent unsupported risk scenarios.\n"
        "- Do NOT fabricate statistics, research, or URLs."
    ),
    expected_output=(
        "Return a JSON object:\n"
        "{\n"
        '  "risk_summary": "1-2 sentence overview of risk profile",\n'
        '  "risks": [\n'
        "    {\n"
        '      "category": "financial|operational|market|regulatory",\n'
        '      "description": "risk description",\n'
        '      "severity": "Low|Medium|High",\n'
        '      "source": "stated|inferred",\n'
        '      "evidence": "supporting data point"\n'
        "    }\n"
        "  ],\n"
        '  "disclaimer": "This risk assessment is for informational purposes only and does not constitute financial advice."\n'
        "}"
    ),
    agent=risk_assessor,
    async_execution=False,
)

