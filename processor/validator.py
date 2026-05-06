"""CSV structure and schema validation module.

Validates CSV files by checking structure (non-empty, consistent column counts)
and schema (required columns present based on detected file type).
"""

import csv
from pathlib import Path


# Required columns per file type
SCHEMAS = {
    "expense_reports": {"amount", "date", "category", "employee"},
    "timesheets": {"hours", "date", "project", "employee"},
}


def _detect_file_type(headers):
    """Detect file type based on header columns.

    Returns the file type string or 'unknown' if no schema matches.
    """
    header_set = set(headers)
    for file_type, required in SCHEMAS.items():
        if required.issubset(header_set):
            return file_type
    return "unknown"


def validate_csv(filepath):
    """Validate a CSV file for structure and schema compliance.

    Args:
        filepath: Path to the CSV file to validate.

    Returns:
        dict with keys:
            - valid (bool): Whether the file passed all checks.
            - errors (list[str]): List of error descriptions.
            - file_type (str): Detected file type or 'unknown'.
    """
    filepath = Path(filepath)
    errors = []

    # Check file exists and is non-empty
    if not filepath.exists():
        return {"valid": False, "errors": ["File does not exist"], "file_type": "unknown"}

    content = filepath.read_text().strip()
    if not content:
        return {"valid": False, "errors": ["File is empty (no headers)"], "file_type": "unknown"}

    # Parse CSV
    lines = content.splitlines()
    reader = csv.reader(lines)
    rows = list(reader)

    if len(rows) == 0:
        return {"valid": False, "errors": ["File is empty (no headers)"], "file_type": "unknown"}

    headers = [h.strip() for h in rows[0]]
    header_count = len(headers)

    # Check consistent column counts
    for i, row in enumerate(rows[1:], start=2):
        if len(row) != header_count:
            errors.append(
                f"Row {i} has {len(row)} columns, expected {header_count}"
            )

    # Detect file type and check required columns
    file_type = _detect_file_type(headers)

    if file_type == "unknown":
        # Check which required columns are missing for known schemas
        missing_cols = []
        for schema_name, required in SCHEMAS.items():
            missing = required - set(headers)
            if missing:
                missing_cols.append(
                    f"Missing columns for {schema_name}: {', '.join(sorted(missing))}"
                )
        if missing_cols:
            errors.extend(missing_cols)

    valid = len(errors) == 0
    return {"valid": valid, "errors": errors, "file_type": file_type}
