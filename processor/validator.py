"""CSV structure and schema validation module.

Validates CSV files by checking structure (non-empty, consistent column counts)
and schema (required columns present based on detected file type).
Supports configurable validation rules via config.json.
"""

import csv
import sys
from pathlib import Path


# Required columns per file type (built-in defaults)
DEFAULT_SCHEMAS = {
    "expense_reports": {"amount", "date", "category", "employee"},
    "timesheets": {"hours", "date", "project", "employee"},
}

# Backward-compatible alias
SCHEMAS = DEFAULT_SCHEMAS


def load_validation_rules(config):
    """Load custom validation rules from config dict.

    Merges custom schemas with built-in defaults. Custom schemas override
    built-in ones for the same file type.

    Args:
        config: dict from config.json (or empty dict).

    Returns:
        dict with keys:
            - schemas: merged schema dict (file_type -> set of required columns)
            - max_rows: int or None
            - require_headers: list of header names or None
    """
    rules = config.get("validation_rules")
    if rules is None:
        return {
            "schemas": dict(DEFAULT_SCHEMAS),
            "max_rows": None,
            "require_headers": None,
        }

    if not isinstance(rules, dict):
        print("Warning: validation_rules is not a dict, using defaults", file=sys.stderr)
        return {
            "schemas": dict(DEFAULT_SCHEMAS),
            "max_rows": None,
            "require_headers": None,
        }

    # Merge custom schemas with defaults
    schemas = dict(DEFAULT_SCHEMAS)
    custom_schemas = rules.get("schemas", {})
    if isinstance(custom_schemas, dict):
        for file_type, columns in custom_schemas.items():
            if isinstance(columns, list):
                schemas[file_type] = set(columns)

    # Optional max_rows limit
    max_rows = rules.get("max_rows")
    if max_rows is not None:
        try:
            max_rows = int(max_rows)
        except (ValueError, TypeError):
            max_rows = None

    # Optional required headers across all file types
    require_headers = rules.get("require_headers")
    if require_headers is not None and not isinstance(require_headers, list):
        require_headers = None

    return {
        "schemas": schemas,
        "max_rows": max_rows,
        "require_headers": require_headers,
    }


def _detect_file_type(headers, schemas=None):
    """Detect file type based on header columns.

    Args:
        headers: list of header column names.
        schemas: dict of file_type -> set of required columns. Defaults to DEFAULT_SCHEMAS.

    Returns the file type string or 'unknown' if no schema matches.
    """
    if schemas is None:
        schemas = DEFAULT_SCHEMAS
    header_set = set(headers)
    for file_type, required in schemas.items():
        if required.issubset(header_set):
            return file_type
    return "unknown"


def validate_csv(filepath, validation_rules=None):
    """Validate a CSV file for structure and schema compliance.

    Args:
        filepath: Path to the CSV file to validate.
        validation_rules: Optional dict from load_validation_rules(). If None,
                         uses built-in defaults.

    Returns:
        dict with keys:
            - valid (bool): Whether the file passed all checks.
            - errors (list[str]): List of error descriptions.
            - file_type (str): Detected file type or 'unknown'.
    """
    filepath = Path(filepath)
    errors = []

    # Resolve schemas and rules
    if validation_rules is None:
        schemas = DEFAULT_SCHEMAS
        max_rows = None
        require_headers = None
    else:
        schemas = validation_rules.get("schemas", DEFAULT_SCHEMAS)
        max_rows = validation_rules.get("max_rows")
        require_headers = validation_rules.get("require_headers")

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

    # Check required headers (across all file types)
    if require_headers:
        header_set = set(headers)
        for rh in require_headers:
            if rh not in header_set:
                errors.append(f"Required header missing: {rh}")

    # Check max_rows limit (data rows only, excluding header)
    data_row_count = len(rows) - 1
    if max_rows is not None and data_row_count > max_rows:
        errors.append(
            f"File has {data_row_count} data rows, exceeds max_rows limit of {max_rows}"
        )

    # Detect file type and check required columns
    file_type = _detect_file_type(headers, schemas)

    if file_type == "unknown":
        # Check which required columns are missing for known schemas
        missing_cols = []
        for schema_name, required in schemas.items():
            missing = required - set(headers)
            if missing:
                missing_cols.append(
                    f"Missing columns for {schema_name}: {', '.join(sorted(missing))}"
                )
        if missing_cols:
            errors.extend(missing_cols)

    valid = len(errors) == 0
    return {"valid": valid, "errors": errors, "file_type": file_type}
