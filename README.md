# adev-automation-eval

## Overview

A self-contained Python CSV processing pipeline that automates inbox file handling. The processor scans an `inbox/` directory for CSV files, validates their structure and schema, transforms data (normalizing dates, parsing currencies, categorizing rows), generates markdown summary reports, and archives processed files with timestamp prefixes. Built with zero external dependencies using only Python stdlib.

## Quick Start

```bash
# Process all CSV files in the inbox
python3 run_processor.py

# Run the test suite
python3 -m unittest discover -s tests -v
```

The processor will:
1. Scan `inbox/` for `.csv` files
2. Validate each file's structure and schema
3. Transform data (normalize dates, parse currencies, categorize rows)
4. Generate markdown reports in `reports/`
5. Archive processed files in `archive/`

## Architecture

```
run_processor.py          # Entry point — scans inbox, orchestrates stages
    |
    +-> processor/
        |-- validator.py      # CSV structure and schema validation
        |-- transformer.py    # Date normalization, currency parsing, categorization
        |-- reporter.py       # Markdown report generation
        +-- archiver.py       # File move with timestamp prefix
```

**Processing Pipeline:** `inbox/*.csv` -> validate -> transform -> report -> archive

**File Types Supported:**
- **Expense reports** (`amount`, `date`, `category`, `employee` columns)
- **Timesheets** (`hours`, `date`, `project`, `employee` columns)

**Row Categories:**
- `valid` — all required fields present and parseable
- `high_value` — expense amount exceeds $500
- `flagged` — missing optional fields (description, department)

## TODO Features

1. **Email notification on errors** (simple) — Print a formatted email-like summary when files fail validation, including the filename, failure reason, and suggested fix. Exercises: specify, implement.

2. **Configurable validation rules** (medium) — Move schema definitions to a `config.yaml` file instead of hardcoding in `validator.py`. Support adding new file types and custom required/optional column sets without changing code. Exercises: brainstorm, specify, implement, validate.

3. **Duplicate detection** (medium) — Detect and flag duplicate rows within and across files in the same batch. Mark duplicates in the report and optionally skip them during transformation. Exercises: specify, plan, implement, validate.

4. **Scheduled watching mode** (complex) — Add a `--watch` flag that polls the inbox directory every N seconds and automatically processes new files as they appear. Include graceful shutdown on SIGINT and a status dashboard. Exercises: brainstorm, specify, plan, implement, validate.

5. **Audit trail** (medium) — Write a JSON log of all processing actions (file received, validated, transformed, reported, archived) with timestamps and outcomes. Support querying the log for processing history. Exercises: specify, implement, validate.

## License

MIT
