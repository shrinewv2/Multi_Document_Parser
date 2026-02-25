"""Stage 2 — Cross-Document Synthesis for document analysis."""

from typing import Any

import structlog

from backend.processing.bedrock_client import invoke_claude_sonnet

logger = structlog.get_logger(__name__)


CROSS_DOC_SYNTHESIS_PROMPT = """You are an expert document analyst performing a cross-document synthesis.

You are given per-document summaries from {doc_count} documents that have been individually analysed. Your task is to synthesise a unified analysis.

Identify:
1. Common themes and topics across all documents
2. Complementary information (how documents relate to each other)
3. Any conflicts or discrepancies between documents
4. Key findings that emerge from the collection
5. Write a unified narrative connecting all documents

Return your analysis as a Markdown document with these EXACT sections:
## Overview
## Common Themes
## Key Findings Across Documents
## Complementary Information
## Conflicts and Discrepancies
## Unified Summary

{user_context}

Per-document summaries:
---
{summaries}
---"""


async def synthesize_across_documents(
    doc_summaries: list[dict[str, Any]],
    user_context: str = "",
) -> str:
    """Perform cross-document synthesis using Claude Sonnet."""
    # Build the combined summaries text
    summary_parts = []
    for i, doc in enumerate(doc_summaries, 1):
        summary_parts.append(
            f"### Document {i}: {doc.get('filename', 'Unknown')}\n"
            f"**Type:** {doc.get('file_type', 'unknown')} | "
            f"**Agent:** {doc.get('agent', 'unknown')} | "
            f"**Confidence:** {doc.get('confidence', 0.0):.2f}\n\n"
            f"{doc.get('summary', 'No summary available.')}\n"
        )

    summaries_text = "\n---\n".join(summary_parts)

    context_clause = ""
    if user_context:
        context_clause = f"\nUser-provided context: {user_context}\n"

    prompt = CROSS_DOC_SYNTHESIS_PROMPT.format(
        doc_count=len(doc_summaries),
        summaries=summaries_text,
        user_context=context_clause,
    )

    try:
        synthesis = await invoke_claude_sonnet(
            prompt=prompt,
            system=(
                "You are a document synthesis expert. Produce a thorough cross-document "
                "analysis in Markdown format. Be specific about findings, not generic."
            ),
            max_tokens=4096,
        )

        logger.info(
            "cross_doc_synthesis_complete",
            doc_count=len(doc_summaries),
            synthesis_length=len(synthesis),
        )

        return synthesis.strip()

    except Exception as e:
        logger.error("cross_doc_synthesis_error", error=str(e))
        return (
            "## Cross-Document Synthesis\n\n"
            f"*Synthesis generation failed: {str(e)}*\n\n"
            "Individual document summaries are available in the appendix."
        )
