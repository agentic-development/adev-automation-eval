"""Audit trail module.

Appends structured JSONL records to an audit log for every pipeline event.
Audit failures never crash the pipeline.
"""

import json
import sys
from datetime import datetime
from pathlib import Path


# Default audit log location
DEFAULT_AUDIT_DIR = "audit"
DEFAULT_AUDIT_FILE = "audit.log"


def _ensure_audit_dir(audit_dir=DEFAULT_AUDIT_DIR):
    """Create the audit directory if it does not exist.

    Args:
        audit_dir: Path to the audit directory.

    Returns:
        Path object for the audit directory, or None if creation failed.
    """
    try:
        path = Path(audit_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path
    except OSError as e:
        print(f"Warning: Could not create audit directory: {e}", file=sys.stderr)
        return None


def log_event(event_type, details=None, audit_dir=DEFAULT_AUDIT_DIR, audit_file=DEFAULT_AUDIT_FILE):
    """Append an audit record to the audit log.

    Each record is a single JSON line with timestamp, event_type, and details.

    Args:
        event_type: String identifying the event (e.g., 'processed', 'failed',
                   'duplicate', 'run_start', 'run_end').
        details: Optional dict with event-specific data.
        audit_dir: Path to the audit directory.
        audit_file: Name of the audit log file.

    Returns:
        True if the record was written, False otherwise.
    """
    dir_path = _ensure_audit_dir(audit_dir)
    if dir_path is None:
        return False

    record = {
        "timestamp": datetime.now().isoformat(),
        "event": event_type,
    }
    if details:
        record["details"] = details

    try:
        log_path = dir_path / audit_file
        with open(log_path, "a") as f:
            f.write(json.dumps(record) + "\n")
        return True
    except OSError as e:
        print(f"Warning: Could not write audit record: {e}", file=sys.stderr)
        return False


def read_audit_log(audit_dir=DEFAULT_AUDIT_DIR, audit_file=DEFAULT_AUDIT_FILE):
    """Read all audit records from the log.

    Args:
        audit_dir: Path to the audit directory.
        audit_file: Name of the audit log file.

    Returns:
        List of dicts, one per audit record. Empty list if file is missing or unreadable.
    """
    log_path = Path(audit_dir) / audit_file
    if not log_path.exists():
        return []

    records = []
    try:
        with open(log_path) as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        records.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except OSError:
        pass
    return records
