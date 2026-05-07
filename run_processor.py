#!/usr/bin/env python3
"""CSV Processing Pipeline Orchestrator.

Scans the inbox/ directory for CSV files, processes each through four stages:
validate -> transform -> report -> archive, and prints a processing summary.
"""

import argparse
import csv
import sys
from pathlib import Path

from processor.validator import validate_csv, load_validation_rules
from processor.transformer import transform_rows
from processor.reporter import generate_report, build_categories
from processor.archiver import archive_file
from processor.notifier import load_config, send_error_notification
from processor.dedup import load_manifest, rebuild_manifest, check_duplicate, update_manifest
from processor.watcher import Watcher, parse_interval
from processor.audit import log_event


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


def run_once():
    """Run the pipeline once, processing all CSV files in the inbox.

    Returns:
        dict with 'processed', 'failed', and 'duplicates' counts.
    """
    inbox = Path("inbox")

    # Check inbox exists
    if not inbox.is_dir():
        print("Inbox directory not found")
        return {"processed": 0, "failed": 0, "duplicates": 0}

    # Scan for CSV files
    csv_files = sorted(inbox.glob("*.csv"))

    # Check for non-CSV files and warn
    all_files = sorted(inbox.iterdir())
    for f in all_files:
        if f.is_file() and f.suffix.lower() != ".csv":
            print(f"Warning: Skipping non-CSV file: {f.name}")

    if not csv_files:
        print("No files to process")
        log_event("run_start", {"files_found": 0})
        log_event("run_end", {"processed": 0, "failed": 0, "duplicates": 0})
        return {"processed": 0, "failed": 0, "duplicates": 0}

    # Log run start
    log_event("run_start", {"files_found": len(csv_files)})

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
        return {"processed": 0, "failed": 0, "duplicates": 0}

    # Load configuration for optional email notifications and validation rules
    config = load_config()
    validation_rules = load_validation_rules(config)

    # Load or rebuild duplicate detection manifest
    dedup_enabled = config.get("duplicate_detection", True)
    manifest = {}
    if dedup_enabled:
        manifest = load_manifest()
        if not manifest:
            manifest = rebuild_manifest()

    # Track hashes seen in this batch for intra-batch dedup
    batch_hashes = set()

    # Process each file
    processed = []
    failed = []
    duplicates = []

    for filepath in csv_files:
        print(f"Processing: {filepath.name}...")

        # Duplicate detection
        if dedup_enabled:
            is_dup, file_hash = check_duplicate(filepath, manifest)
            if is_dup or file_hash in batch_hashes:
                print(f"  -> DUPLICATE: skipped (content matches archived file)")
                duplicates.append({"filename": filepath.name, "hash": file_hash})
                log_event("duplicate", {"filename": filepath.name, "hash": file_hash})
                move_to_errors(filepath, "Duplicate file (content hash matches archived file)")
                continue
            batch_hashes.add(file_hash)
        else:
            file_hash = None

        result = process_file(filepath, validation_rules=validation_rules)

        if result["status"] == "processed":
            processed.append(result)
            print(f"  -> {result['file_type']}: {result['rows']} rows, report: {result['report']}")
            log_event("processed", {
                "filename": result["filename"],
                "file_type": result["file_type"],
                "rows": result["rows"],
            })
            # Update manifest after successful archival
            if dedup_enabled and file_hash:
                update_manifest(filepath.name, file_hash, manifest)
        else:
            failed.append(result)
            move_to_errors(filepath, result["reason"])
            print(f"  -> FAILED: {result['reason']}")
            log_event("failed", {
                "filename": result["filename"],
                "reason": result["reason"],
            })
            send_error_notification(result["filename"], result["reason"], config)

    # Print summary
    print()
    print("=" * 50)
    print("Processing Summary")
    print("=" * 50)
    print(f"Files processed: {len(processed)}")
    print(f"Files failed:    {len(failed)}")
    print(f"Files duplicate: {len(duplicates)}")
    print(f"Total files:     {len(processed) + len(failed) + len(duplicates)}")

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

    # Log run completion
    log_event("run_end", {
        "processed": len(processed),
        "failed": len(failed),
        "duplicates": len(duplicates),
    })

    return {
        "processed": len(processed),
        "failed": len(failed),
        "duplicates": len(duplicates),
    }


def main():
    """Main entry point for the CSV processing pipeline."""
    parser = argparse.ArgumentParser(description="CSV Processing Pipeline")
    parser.add_argument(
        "--watch", action="store_true",
        help="Enter watching mode, polling inbox for new files"
    )
    parser.add_argument(
        "--interval", type=str, default="30",
        help="Polling interval in seconds for watch mode (default: 30, min: 5)"
    )
    args = parser.parse_args()

    if args.watch:
        try:
            interval = parse_interval(args.interval)
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)

        watcher = Watcher(inbox="inbox", interval=interval, process_fn=run_once)
        watcher.run()
    else:
        result = run_once()
        if result["processed"] == 0 and result["failed"] == 0 and result["duplicates"] == 0:
            # Check if inbox exists for backward-compatible exit behavior
            inbox = Path("inbox")
            if not inbox.is_dir():
                sys.exit(1)


if __name__ == "__main__":
    main()
