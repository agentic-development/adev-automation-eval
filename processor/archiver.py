"""File archiving module.

Moves processed files to an archive directory with a timestamp prefix.
"""

import shutil
from datetime import datetime
from pathlib import Path


def archive_file(filepath, archive_dir="archive"):
    """Move a file to the archive directory with a timestamp prefix.

    The archived file is named: YYYYMMDD_HHMMSS_<original_filename>

    Args:
        filepath: Path to the file to archive.
        archive_dir: Path to the archive directory (created if needed).

    Returns:
        Path to the archived file as a string.
    """
    filepath = Path(filepath)
    archive_dir = Path(archive_dir)
    archive_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    dest = archive_dir / f"{timestamp}_{filepath.name}"

    shutil.move(str(filepath), str(dest))
    return str(dest)
