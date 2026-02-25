"""Stage 3 — Document Insight Extraction."""

from typing import Any

import structlog

from backend.processing.bedrock_client import invoke_claude_sonnet, parse_json_response

logger = structlog.get_logger(__name__)


INSIGHT_EXTRACTION_PROMPT = """You are an expert document analyst.

Given the following cross-document synthesis, extract specific insights.

**Key Themes:** What are the main themes and topics across all documents? List the top 5 themes.

**Important Statistics:** Extract key numbers, metrics, and statistics mentioned across documents.

**Notable Entities:** List important people, organizations, products, or locations mentioned.

**Data Quality Assessment:** Where is information most reliable? What areas have gaps or uncertainties?

**Recommendations:** 3-5 specific, actionable recommendations or next steps based on the analysis.

Format the output as Markdown with these EXACT sections:
## Key Themes
## Important Statistics
## Notable Entities
## Data Quality Assessment
## Recommendations

Cross-document synthesis:
---
{synthesis}
---"""


STRUCTURED_INSIGHTS_PROMPT = """You are a document data extraction specialist.

From the following document analysis text, extract structured data as JSON:

{{
    "key_themes": ["<theme1>", "<theme2>", ...],
    "key_findings": [
        {{"finding": "<description>", "source": "<filename or null>", "confidence": "<high|medium|low>"}}
    ],
    "entities": [
        {{"name": "<name>", "type": "<person|organization|product|location|other>", "mentions": <count or null>}}
    ],
    "statistics": [
        {{"metric": "<name>", "value": "<value>", "context": "<description>"}}
    ],
    "data_quality": "<Excellent|Good|Fair|Poor>",
    "completeness": <0.0-1.0>,
    "recommendations": ["<string>", ...]
}}

Be precise with values. If data is not available, use null.
Extract as many findings and entities as possible from the text.

Analysis text:
---
{content}
---"""


async def extract_insights(synthesis_text: str) -> str:
    """Extract document insights from the cross-document synthesis (Markdown output)."""
    prompt = INSIGHT_EXTRACTION_PROMPT.format(synthesis=synthesis_text)

    try:
        insights = await invoke_claude_sonnet(
            prompt=prompt,
            system=(
                "You are a document insight extraction expert. "
                "Produce detailed, specific insights in Markdown format. "
                "Include actual data and specifics wherever possible."
            ),
            max_tokens=4096,
        )

        logger.info("insight_extraction_complete", insights_length=len(insights))
        return insights.strip()

    except Exception as e:
        logger.error("insight_extraction_error", error=str(e))
        return (
            "## Document Insights\n\n"
            f"*Insight extraction failed: {str(e)}*"
        )


async def extract_structured_insights(
    synthesis_text: str, insights_text: str
) -> dict[str, Any]:
    """Extract structured JSON data from the synthesis and insights."""
    combined = f"{synthesis_text}\n\n---\n\n{insights_text}"
    prompt = STRUCTURED_INSIGHTS_PROMPT.format(content=combined[:25000])

    try:
        raw = await invoke_claude_sonnet(
            prompt=prompt,
            system="You are a document data extractor. Respond only with valid JSON.",
            max_tokens=4096,
        )

        result = parse_json_response(raw)

        if result is None:
            logger.warning("structured_insights_parse_failed", raw_length=len(raw))
            return _default_structured_insights()

        # Ensure required keys
        result.setdefault("key_themes", [])
        result.setdefault("key_findings", [])
        result.setdefault("entities", [])
        result.setdefault("statistics", [])
        result.setdefault("data_quality", "Fair")
        result.setdefault("completeness", 0.5)
        result.setdefault("recommendations", [])

        logger.info(
            "structured_insights_complete",
            themes_count=len(result["key_themes"]),
            findings_count=len(result["key_findings"]),
        )

        return result

    except Exception as e:
        logger.error("structured_insights_error", error=str(e))
        return _default_structured_insights()


def _default_structured_insights() -> dict[str, Any]:
    """Return default structured insights when extraction fails."""
    return {
        "key_themes": [],
        "key_findings": [],
        "entities": [],
        "statistics": [],
        "data_quality": "Unknown",
        "completeness": 0.0,
        "recommendations": [],
    }
