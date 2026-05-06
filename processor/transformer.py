"""Data transformation module.

Normalizes dates to ISO 8601, parses currency strings to floats,
strips whitespace, and categorizes rows into validation categories.
"""

import re
from datetime import datetime


# Month abbreviation mapping for DD-Mon-YYYY format
_MONTH_ABBR = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}

# Required fields per file type (for 'valid' categorization)
_REQUIRED_FIELDS = {
    "expense_reports": ["amount", "date", "category", "employee"],
    "timesheets": ["hours", "date", "project", "employee"],
}

# Optional fields per file type (missing = 'flagged')
_OPTIONAL_FIELDS = {
    "expense_reports": ["description", "department"],
    "timesheets": ["notes"],
}

# High-value threshold for expense reports
HIGH_VALUE_THRESHOLD = 500.0


def normalize_date(date_str):
    """Normalize a date string to ISO 8601 (YYYY-MM-DD).

    Supports formats: MM/DD/YYYY, YYYY-MM-DD, DD-Mon-YYYY.

    Args:
        date_str: Date string in any supported format.

    Returns:
        ISO 8601 date string.
    """
    date_str = date_str.strip()

    # Already ISO: YYYY-MM-DD
    if re.match(r"^\d{4}-\d{2}-\d{2}$", date_str):
        return date_str

    # MM/DD/YYYY
    match = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", date_str)
    if match:
        month, day, year = match.groups()
        return f"{year}-{month}-{day}"

    # DD-Mon-YYYY
    match = re.match(r"^(\d{2})-([A-Za-z]{3})-(\d{4})$", date_str)
    if match:
        day, mon, year = match.groups()
        month_num = _MONTH_ABBR.get(mon.lower())
        if month_num:
            return f"{year}-{month_num:02d}-{day}"

    # Fallback: return as-is
    return date_str


def parse_currency(currency_str):
    """Parse a currency string to a float.

    Handles formats like "$1,234.56", "$245.00", or plain "89.50".

    Args:
        currency_str: Currency string to parse.

    Returns:
        Float value.
    """
    cleaned = currency_str.strip().replace("$", "").replace(",", "")
    return float(cleaned)


def transform_rows(rows, file_type):
    """Transform and categorize rows based on file type.

    Each row is transformed (dates normalized, currency parsed, whitespace
    stripped) and assigned to one or more categories:
    - 'valid': all required fields present and parseable
    - 'high_value': expense amount > $500
    - 'flagged': missing optional fields

    A single row can belong to multiple categories.

    Args:
        rows: List of row dicts from the CSV.
        file_type: File type string ('expense_reports' or 'timesheets').

    Returns:
        List of transformed row dicts, each with a 'categories' list.
    """
    required = _REQUIRED_FIELDS.get(file_type, [])
    optional = _OPTIONAL_FIELDS.get(file_type, [])
    transformed = []

    for row in rows:
        new_row = {}
        categories = []

        # Strip whitespace from all string fields
        for key, value in row.items():
            key = key.strip()
            if isinstance(value, str):
                new_row[key] = value.strip()
            else:
                new_row[key] = value

        # Normalize date
        if "date" in new_row and new_row["date"]:
            new_row["date"] = normalize_date(new_row["date"])

        # Parse currency for expense reports
        if file_type == "expense_reports" and "amount" in new_row and new_row["amount"]:
            try:
                new_row["amount"] = parse_currency(str(new_row["amount"]))
            except (ValueError, TypeError):
                pass

        # Parse hours for timesheets
        if file_type == "timesheets" and "hours" in new_row and new_row["hours"]:
            try:
                new_row["hours"] = float(new_row["hours"])
            except (ValueError, TypeError):
                pass

        # Check if valid (all required fields present and non-empty)
        is_valid = all(
            new_row.get(field) not in (None, "")
            for field in required
        )
        if is_valid:
            categories.append("valid")

        # Check high_value for expense reports
        if file_type == "expense_reports":
            amount = new_row.get("amount")
            if isinstance(amount, (int, float)) and amount > HIGH_VALUE_THRESHOLD:
                categories.append("high_value")

        # Check flagged (missing optional fields)
        has_missing_optional = any(
            new_row.get(field, "") == ""
            for field in optional
        )
        if has_missing_optional:
            categories.append("flagged")

        new_row["categories"] = categories
        transformed.append(new_row)

    return transformed
