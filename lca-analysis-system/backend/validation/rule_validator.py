"""Rule-based validation for document data quality."""

import re
from typing import Any

import structlog

from backend.validation.document_taxonomy import is_recognized_unit

logger = structlog.get_logger(__name__)


class RuleValidationResult:
    """Result of a single rule check."""

    def __init__(
        self,
        rule_name: str,
        passed: bool,
        severity: str = "warning",
        message: str = "",
        details: dict[str, Any] | None = None,
    ):
        self.rule_name = rule_name
        self.passed = passed
        self.severity = severity  # "info", "warning", "error"
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule_name,
            "passed": self.passed,
            "severity": self.severity,
            "message": self.message,
            "details": self.details,
        }


class RuleValidator:
    """Applies deterministic rule-based validation checks to parsed document data."""

    # ─── 1. Content Length Check ───
    @staticmethod
    def check_content_length(markdown_content: str) -> list[RuleValidationResult]:
        """Check if content has sufficient length for meaningful analysis."""
        results: list[RuleValidationResult] = []
        word_count = len(markdown_content.split())

        if word_count < 10:
            results.append(
                RuleValidationResult(
                    rule_name="content_length_check",
                    passed=False,
                    severity="error",
                    message=f"Content too short ({word_count} words). Minimum 10 words required.",
                    details={"word_count": word_count},
                )
            )
        elif word_count < 50:
            results.append(
                RuleValidationResult(
                    rule_name="content_length_check",
                    passed=True,
                    severity="warning",
                    message=f"Content relatively short ({word_count} words). Analysis may be limited.",
                    details={"word_count": word_count},
                )
            )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="content_length_check",
                    passed=True,
                    severity="info",
                    message=f"Content length adequate ({word_count} words).",
                    details={"word_count": word_count},
                )
            )

        return results

    # ─── 2. Structure Check ───
    @staticmethod
    def check_structure(markdown_content: str) -> list[RuleValidationResult]:
        """Check if document has recognizable structure (headers, tables, lists)."""
        results: list[RuleValidationResult] = []

        # Check for headers
        header_pattern = re.compile(r'^#{1,6}\s+.+', re.MULTILINE)
        headers = header_pattern.findall(markdown_content)

        # Check for tables
        table_pattern = re.compile(r'\|.*\|')
        tables = table_pattern.findall(markdown_content)

        # Check for lists
        list_pattern = re.compile(r'^[\*\-\d]+[.\)]\s+.+', re.MULTILINE)
        lists = list_pattern.findall(markdown_content)

        structure_elements = {
            "headers": len(headers),
            "table_rows": len(tables),
            "list_items": len(lists),
        }

        total_structure = sum(structure_elements.values())

        if total_structure == 0:
            results.append(
                RuleValidationResult(
                    rule_name="structure_check",
                    passed=True,
                    severity="warning",
                    message="No structured elements detected (headers, tables, lists).",
                    details=structure_elements,
                )
            )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="structure_check",
                    passed=True,
                    severity="info",
                    message=f"Structured elements found: {total_structure} total.",
                    details=structure_elements,
                )
            )

        return results

    # ─── 3. Numeric Data Check ───
    @staticmethod
    def check_numeric_data(markdown_content: str) -> list[RuleValidationResult]:
        """Check for presence of numeric data."""
        results: list[RuleValidationResult] = []

        # Find numbers (including decimals, percentages, currency)
        number_pattern = re.compile(r'\b\d+([.,]\d+)?\s*(%|[A-Za-z]+)?\b')
        numbers = number_pattern.findall(markdown_content)

        if len(numbers) == 0:
            results.append(
                RuleValidationResult(
                    rule_name="numeric_data_check",
                    passed=True,
                    severity="info",
                    message="No numeric data detected in document.",
                    details={"numeric_values_count": 0},
                )
            )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="numeric_data_check",
                    passed=True,
                    severity="info",
                    message=f"Found {len(numbers)} numeric values.",
                    details={"numeric_values_count": len(numbers)},
                )
            )

        return results

    # ─── 4. Date Check ───
    @staticmethod
    def check_dates(markdown_content: str) -> list[RuleValidationResult]:
        """Check for date references in the document."""
        results: list[RuleValidationResult] = []

        # Common date patterns
        date_patterns = [
            r'\b\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}\b',  # DD/MM/YYYY or MM/DD/YYYY
            r'\b\d{4}[/\-\.]\d{1,2}[/\-\.]\d{1,2}\b',  # YYYY/MM/DD
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2},?\s+\d{4}\b',  # Month DD, YYYY
            r'\b\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\b',  # DD Month YYYY
        ]

        all_dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, markdown_content, re.IGNORECASE)
            all_dates.extend(matches)

        if all_dates:
            results.append(
                RuleValidationResult(
                    rule_name="date_check",
                    passed=True,
                    severity="info",
                    message=f"Found {len(all_dates)} date references.",
                    details={"dates_found": len(all_dates)},
                )
            )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="date_check",
                    passed=True,
                    severity="info",
                    message="No date references detected.",
                    details={"dates_found": 0},
                )
            )

        return results

    # ─── 5. Language Quality Check ───
    @staticmethod
    def check_language_quality(markdown_content: str) -> list[RuleValidationResult]:
        """Basic check for language quality indicators."""
        results: list[RuleValidationResult] = []

        # Check for gibberish/OCR errors (high proportion of unusual characters)
        non_ascii = sum(1 for c in markdown_content if ord(c) > 127)
        total_chars = len(markdown_content)

        if total_chars > 0:
            non_ascii_ratio = non_ascii / total_chars
            if non_ascii_ratio > 0.3:
                results.append(
                    RuleValidationResult(
                        rule_name="language_quality_check",
                        passed=False,
                        severity="warning",
                        message=f"High proportion of non-ASCII characters ({non_ascii_ratio:.1%}). Possible OCR errors.",
                        details={"non_ascii_ratio": non_ascii_ratio},
                    )
                )
            else:
                results.append(
                    RuleValidationResult(
                        rule_name="language_quality_check",
                        passed=True,
                        severity="info",
                        message="Language quality check passed.",
                        details={"non_ascii_ratio": non_ascii_ratio},
                    )
                )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="language_quality_check",
                    passed=False,
                    severity="error",
                    message="Empty content.",
                )
            )

        return results

    # ─── 6. Completeness Check ───
    @staticmethod
    def check_completeness(markdown_content: str) -> list[RuleValidationResult]:
        """Check for signs of incomplete extraction."""
        results: list[RuleValidationResult] = []

        # Check for truncation indicators
        truncation_indicators = [
            r'\.\.\.$',
            r'\[continued\]',
            r'\[truncated\]',
            r'page \d+ of \d+',
        ]

        truncated = False
        for pattern in truncation_indicators:
            if re.search(pattern, markdown_content, re.IGNORECASE):
                truncated = True
                break

        if truncated:
            results.append(
                RuleValidationResult(
                    rule_name="completeness_check",
                    passed=True,
                    severity="warning",
                    message="Document may be incomplete or truncated.",
                    details={"truncated": True},
                )
            )
        else:
            results.append(
                RuleValidationResult(
                    rule_name="completeness_check",
                    passed=True,
                    severity="info",
                    message="No truncation indicators detected.",
                    details={"truncated": False},
                )
            )

        return results

    # ─── Run All Rules ───
    def validate(
        self, markdown_content: str, metadata: dict[str, Any] | None = None
    ) -> list[dict[str, Any]]:
        """Run all rule-based validation checks and return results."""
        all_results: list[RuleValidationResult] = []

        all_results.extend(self.check_content_length(markdown_content))
        all_results.extend(self.check_structure(markdown_content))
        all_results.extend(self.check_numeric_data(markdown_content))
        all_results.extend(self.check_dates(markdown_content))
        all_results.extend(self.check_language_quality(markdown_content))
        all_results.extend(self.check_completeness(markdown_content))

        logger.info(
            "rule_validation_complete",
            total_checks=len(all_results),
            passed=sum(1 for r in all_results if r.passed),
            failed=sum(1 for r in all_results if not r.passed),
        )

        return [r.to_dict() for r in all_results]
