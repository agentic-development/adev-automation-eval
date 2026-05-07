#!/usr/bin/env python3
"""CSV Processing Pipeline Orchestrator.

Scans the inbox/ directory for CSV files, processes each through four stages:
validate -> transform -> report -> archive, and prints a processing summary.
"""

import csv
import sys
from pathlib import Path

from processor.validator import validate_csv, load_validation_rules
from processor.transformer import transform_rows
from processor.reporter import generate_report, build_categories
from processor.archiver import archive_file
from processor.notifier import load_config, send_error_notification


def process_file(filepath, validation_rules=None):
    """Process a single CSV file through all pipeline stages.

    Args:
        filepath: Path to the CSV file.
        validation_rules: Optional validation rules from load_validation_rules().

    Returns:
        dict with 'status' ('processed' or 'failed') and details.
    """
    filename = Path(filepath).name

    # Stage 1: Validate
    result = validate_csv(str(filepath), validation_rules=validation_rules)
    if not result["valid"]:
        return {
            "status": "failed",
            "filename": filename,
            "reason": "; ".join(result["errors"]),
        }

    # Stage 2: Transform
    rows = []
    with open(filepath, newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            rows.append(row)

    transformed = transform_rows(rows, result["file_type"])

    # Stage 3: Report
    categories = build_categories(transformed)
    report_path = generate_report(filename, transformed, categories)

    # Stage 4: Archive
    archive_path = archive_file(str(filepath))

    return {
        "status": "processed",
        "filename": filename,
        "file_type": result["file_type"],
        "rows": len(transformed),
        "report": str(report_path),
        "archive": str(archive_path),
    }


def move_to_errors(filepath, reason):
    """Move a failed file to the errors/ directory with a reason log.

    Args:
        filepath: Path to the failed file.
        reason: String describing why validation failed.
    """
    errors_dir = Path("errors")
    errors_dir.mkdir(exist_ok=True)

    filename = Path(filepath).name
    dest = errors_dir / filename

    import shutil
    shutil.move(str(filepath), str(dest))

    # Write reason log
    log_path = errors_dir / f"{filename}.log"
    log_path.write_text(f"Validation failed: {reason}\n")


def main():
    """Main entry point for the CSV processing pipeline."""
    inbox = Path("inbox")

    # Check inbox exists
    if not inbox.is_dir():
        print("Inbox directory not found")
        sys.exit(1)

    # Scan for CSV files
    csv_files = sorted(inbox.glob("*.csv"))

    # Check for non-CSV files and warn
    all_files = sorted(inbox.iterdir())
    for f in all_files:
        if f.is_file() and f.suffix.lower() != ".csv":
            print(f"Warning: Skipping non-CSV file: {f.name}")

    if not csv_files:
        print("No files to process")
        sys.exit(0)

    # Ensure archive directory is writable
    archive_dir = Path("archive")
    try:
        archive_dir.mkdir(exist_ok=True)
        # Test writability
        test_file = archive_dir / ".write_test"
        test_file.write_text("")
        test_file.unlink()
    except PermissionError:
        print(f"Error: Cannot write to archive directory: {archive_dir}")
        sys.exit(1)

    # Load configuration for optional email notifications and validation rules
    config = load_config()
    validation_rules = load_validation_rules(config)

    # Process each file
    processed = []
    failed = []

    for filepath in csv_files:
        print(f"Processing: {filepath.name}...")
        result = process_file(filepath, validation_rules=validation_rules)

        if result["status"] == "processed":
            processed.append(result)
            print(f"  -> {result['file_type']}: {result['rows']} rows, report: {result['report']}")
        else:
            failed.append(result)
            move_to_errors(filepath, result["reason"])
            print(f"  -> FAILED: {result['reason']}")
            send_error_notification(result["filename"], result["reason"], config)

    # Print summary
    print()
    print("=" * 50)
    print("Processing Summary")
    print("=" * 50)
    print(f"Files processed: {len(processed)}")
    print(f"Files failed:    {len(failed)}")
    print(f"Total files:     {len(processed) + len(failed)}")

    if processed:
        print()
        print("Processed files:")
        for r in processed:
            print(f"  - {r['filename']} ({r['file_type']}, {r['rows']} rows)")

    if failed:
        print()
        print("Failed files:")
        for r in failed:
            print(f"  - {r['filename']}: {r['reason']}")


if __name__ == "__main__":
    main()
