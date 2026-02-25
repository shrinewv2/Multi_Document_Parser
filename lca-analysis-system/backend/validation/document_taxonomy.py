"""Reference data for general document validation."""

# ─── Common Document Quality Indicators ───

QUALITY_INDICATORS = {
    "Excellent": "Complete content, well-structured, high confidence",
    "Good": "Mostly complete, readable, good confidence",
    "Fair": "Partial content, some issues, moderate confidence",
    "Poor": "Limited content, significant issues, low confidence",
    "Unknown": "Unable to assess quality",
}


def get_quality_rating(confidence: float) -> str:
    """Convert confidence score to quality rating."""
    if confidence >= 0.9:
        return "Excellent"
    elif confidence >= 0.7:
        return "Good"
    elif confidence >= 0.5:
        return "Fair"
    elif confidence > 0:
        return "Poor"
    return "Unknown"


# ─── Common Document Types ───

DOCUMENT_CATEGORIES = [
    "Report",
    "Spreadsheet",
    "Presentation",
    "Image",
    "Diagram",
    "Table",
    "Form",
    "Letter",
    "Invoice",
    "Contract",
    "Manual",
    "Article",
    "Other",
]


# ─── Common Units ───

COMMON_UNITS = {
    # Currency
    "$", "€", "£", "¥", "USD", "EUR", "GBP",
    # Count
    "#", "count", "units", "pieces", "items",
    # Percentage
    "%", "percent", "pct",
    # Mass
    "kg", "g", "lb", "oz", "t", "ton",
    # Length
    "m", "cm", "mm", "km", "in", "ft", "mi",
    # Area
    "m2", "m²", "sq ft", "sq m", "acres",
    # Volume
    "m3", "m³", "l", "L", "gal", "ml",
    # Time
    "s", "min", "h", "hr", "day", "week", "month", "year",
    # Energy
    "kWh", "MWh", "J", "MJ", "GJ",
    # Temperature
    "°C", "°F", "K",
}


def is_recognized_unit(unit_str: str) -> bool:
    """Check if a unit string is a commonly recognized unit."""
    unit = unit_str.strip()
    if unit in COMMON_UNITS:
        return True
    # Check partial matches
    for cu in COMMON_UNITS:
        if cu.lower() in unit.lower():
            return True
    return False


# ─── Entity Types ───

ENTITY_TYPES = [
    "person",
    "organization",
    "company",
    "product",
    "location",
    "date",
    "amount",
    "other",
]
