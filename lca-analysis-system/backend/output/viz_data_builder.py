"""Output 3 — Visualization Data Builder."""

from typing import Any
from collections import Counter

import structlog

from backend.config import get_settings
from backend.storage.s3_client import upload_json

logger = structlog.get_logger(__name__)


async def build_viz_data(
    job_id: str,
    synthesis_result: dict[str, Any],
    validation_summaries: list[dict[str, Any]] | None = None,
    file_records: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Build chart-ready data objects for the frontend.

    Outputs:
    - theme_distribution: { labels, values } - distribution of key themes
    - entity_frequency: { labels, values } - most mentioned entities
    - document_types: { labels, values } - breakdown by document type
    - completeness_gauge: { value, label }
    - data_quality_scores: { file_ids, scores, labels }
    """
    structured = synthesis_result.get("structured_insights", {})
    file_records = file_records or []
    validation_summaries = validation_summaries or []

    viz_data: dict[str, Any] = {}

    # ─── Theme Distribution ───
    key_themes = structured.get("key_themes", [])
    viz_data["theme_distribution"] = {
        "labels": key_themes[:10],  # Top 10 themes
        "values": [1] * len(key_themes[:10]),  # Equal weight for now
    }

    # ─── Entity Frequency ───
    entities = structured.get("entities", [])
    # Sort by mentions if available
    sorted_entities = sorted(
        entities, key=lambda e: e.get("mentions", 1) or 1, reverse=True
    )[:10]
    viz_data["entity_frequency"] = {
        "labels": [e.get("name", "Unknown") for e in sorted_entities],
        "values": [e.get("mentions", 1) or 1 for e in sorted_entities],
        "types": [e.get("type", "other") for e in sorted_entities],
    }

    # ─── Document Types Breakdown ───
    doc_types = [fr.get("file_type", "UNKNOWN") for fr in file_records]
    type_counts = Counter(doc_types)
    viz_data["document_types"] = {
        "labels": list(type_counts.keys()),
        "values": list(type_counts.values()),
    }

    # ─── Completeness Gauge ───
    completeness = structured.get("completeness") or 0.0
    viz_data["completeness_gauge"] = {
        "value": completeness,
        "label": f"{int(completeness * 100)}% Complete",
    }

    # ─── Data Quality Scores ───
    quality_map = {"Excellent": 4, "Good": 3, "Fair": 2, "Poor": 1, "Unknown": 0}
    file_ids = []
    scores = []
    labels = []

    for vs in validation_summaries:
        file_ids.append(vs.get("file_id", "unknown"))
        rating = vs.get("data_quality_rating", "Unknown")
        scores.append(quality_map.get(rating, 0))
        labels.append(vs.get("filename", "Unknown"))

    viz_data["data_quality_scores"] = {
        "file_ids": file_ids,
        "scores": scores,
        "labels": labels,
    }

    # Store to S3
    s3_key = f"reports/{job_id}/viz_data.json"
    try:
        cfg = get_settings()
        upload_json(cfg.S3_BUCKET_REPORTS, s3_key, viz_data)
        logger.info("viz_data_uploaded", job_id=job_id, s3_key=s3_key)
    except Exception as e:
        logger.error("viz_data_upload_failed", job_id=job_id, error=str(e))

    return viz_data
