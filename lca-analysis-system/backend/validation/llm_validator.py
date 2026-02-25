"""LLM-based validation for document data quality."""

import json
from typing import Any

import structlog

from backend.processing.bedrock_client import invoke_claude_sonnet, parse_json_response

logger = structlog.get_logger(__name__)


QUALITY_VALIDATION_PROMPT = """You are an expert document quality analyst.

Analyse the following extracted document content and validate its quality.

For each issue, provide:
- "category": one of "extraction_error", "formatting_issue", "content_gap", "data_quality", "consistency"
- "severity": one of "info", "warning", "error"
- "description": clear description of the issue
- "location": approximate location in the text (quote relevant portion)
- "suggestion": recommended fix or action

Also evaluate overall:
- "extraction_quality_score": 0-100 (how well the content was extracted)
- "data_quality_score": 0-100 (quality and reliability of the content)
- "completeness_score": 0-100 (completeness of the document extraction)

Return a JSON object:
{{
    "issues": [...],
    "extraction_quality_score": <int>,
    "data_quality_score": <int>,
    "completeness_score": <int>,
    "summary": "<brief overall assessment>"
}}

Content to validate:
---
{content}
---"""


CONTENT_VALIDATION_PROMPT = """You are an expert document analyst.

Review the following document content and assess its quality and reliability.

Check for:
1. Clarity and coherence of the content
2. Presence of useful information
3. Data consistency within the document
4. Signs of extraction errors (garbled text, missing sections)
5. Overall document quality

For each issue found, provide:
- "issue": description of the problem
- "severity": "warning" or "error"
- "explanation": why this is problematic

Return a JSON object:
{{
    "flags": [...],
    "overall_quality": "excellent" | "good" | "fair" | "poor",
    "confidence": 0.0-1.0
}}

Content to validate:
---
{content}
---"""


class LLMValidator:
    """Uses LLM for advanced document validation beyond rule-based checks."""

    async def validate_quality(
        self, markdown_content: str, max_content_length: int = 15000
    ) -> dict[str, Any]:
        """Validate document quality using LLM."""
        # Truncate if needed to stay within context
        content = markdown_content[:max_content_length]

        prompt = QUALITY_VALIDATION_PROMPT.format(content=content)

        try:
            raw = await invoke_claude_sonnet(
                prompt=prompt,
                system="You are a document quality analyst. Respond only with valid JSON.",
                max_tokens=4096,
            )

            result = parse_json_response(raw)

            if result is None:
                logger.warning("llm_quality_validation_parse_failed", raw_length=len(raw))
                return {
                    "issues": [],
                    "extraction_quality_score": 0,
                    "data_quality_score": 0,
                    "completeness_score": 0,
                    "summary": "LLM validation response could not be parsed.",
                    "raw_response": raw[:500],
                }

            logger.info(
                "llm_quality_validation_complete",
                issues_count=len(result.get("issues", [])),
                extraction_quality_score=result.get("extraction_quality_score"),
            )

            return result

        except Exception as e:
            logger.error("llm_quality_validation_error", error=str(e))
            return {
                "issues": [],
                "extraction_quality_score": 0,
                "data_quality_score": 0,
                "completeness_score": 0,
                "summary": f"LLM validation failed: {str(e)}",
            }

    async def validate_content(
        self, markdown_content: str, max_content_length: int = 15000
    ) -> dict[str, Any]:
        """Check content quality using LLM."""
        content = markdown_content[:max_content_length]

        prompt = CONTENT_VALIDATION_PROMPT.format(content=content)

        try:
            raw = await invoke_claude_sonnet(
                prompt=prompt,
                system="You are a document analyst. Respond only with valid JSON.",
                max_tokens=4096,
            )

            result = parse_json_response(raw)

            if result is None:
                logger.warning("llm_content_validation_parse_failed", raw_length=len(raw))
                return {
                    "flags": [],
                    "overall_quality": "unknown",
                    "confidence": 0.0,
                    "raw_response": raw[:500],
                }

            logger.info(
                "llm_content_validation_complete",
                flags_count=len(result.get("flags", [])),
                overall_quality=result.get("overall_quality"),
            )

            return result

        except Exception as e:
            logger.error("llm_content_validation_error", error=str(e))
            return {
                "flags": [],
                "overall_quality": "unknown",
                "confidence": 0.0,
                "error": str(e),
            }

    async def validate_all(
        self, markdown_content: str
    ) -> dict[str, Any]:
        """Run all LLM-based validations and combine results."""
        quality_result = await self.validate_quality(markdown_content)
        content_result = await self.validate_content(markdown_content)

        combined = {
            "quality": quality_result,
            "content": content_result,
            "overall_scores": {
                "extraction_quality": quality_result.get("extraction_quality_score", 0),
                "data_quality": quality_result.get("data_quality_score", 0),
                "completeness": quality_result.get("completeness_score", 0),
                "overall_quality": content_result.get("overall_quality", "unknown"),
            },
            "total_issues": len(quality_result.get("issues", []))
            + len(content_result.get("flags", [])),
        }

        logger.info(
            "llm_validation_all_complete",
            total_issues=combined["total_issues"],
            overall_scores=combined["overall_scores"],
        )

        return combined
