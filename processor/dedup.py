"""Duplicate detection module.

Detects duplicate CSV files by comparing SHA-256 content hashes against
a manifest of previously archived files. Maintains a JSON hash manifest
alongside the archive directory.
"""

import hashlib
import json
import sys
from pathlib import Path


def compute_hash(filepath):
    """Compute SHA-256 hash of a file's content.

    Args:
        filepath: Path to the file.

    Returns:
        Hex digest string of the SHA-256 hash.
    """
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def load_manifest(manifest_path=".archive_hashes"):
    """Load the hash manifest from disk.

    Args:
        manifest_path: Path to the manifest JSON file.

    Returns:
        dict mapping hash -> list of filenames with that hash.
    """
    path = Path(manifest_path)
    if not path.exists():
        return {}
    try:
        content = path.read_text()
        data = json.loads(content)
        if isinstance(data, dict):
            return data
        return {}
    except (json.JSONDecodeError, OSError) as e:
        print(f"Warning: Could not read hash manifest, rebuilding: {e}", file=sys.stderr)
        return {}


def save_manifest(manifest, manifest_path=".archive_hashes"):
    """Save the hash manifest to disk.

    Args:
        manifest: dict mapping hash -> list of filenames.
        manifest_path: Path to the manifest JSON file.
    """
    path = Path(manifest_path)
    path.write_text(json.dumps(manifest, indent=2) + "\n")


def rebuild_manifest(archive_dir="archive", manifest_path=".archive_hashes"):
    """Rebuild the hash manifest from archive directory contents.

    Args:
        archive_dir: Path to the archive directory.
        manifest_path: Path to the manifest JSON file.

    Returns:
        The rebuilt manifest dict.
    """
    manifest = {}
    archive = Path(archive_dir)
    if not archive.is_dir():
        return manifest

    for filepath in sorted(archive.glob("*.csv")):
        file_hash = compute_hash(str(filepath))
        if file_hash not in manifest:
            manifest[file_hash] = []
        manifest[file_hash].append(filepath.name)

    save_manifest(manifest, manifest_path)
    return manifest


def check_duplicate(filepath, manifest):
    """Check if a file is a duplicate based on its content hash.

    Args:
        filepath: Path to the file to check.
        manifest: dict mapping hash -> list of filenames.

    Returns:
        tuple of (is_duplicate: bool, file_hash: str).
    """
    file_hash = compute_hash(str(filepath))
    is_dup = file_hash in manifest and len(manifest[file_hash]) > 0
    return is_dup, file_hash


def update_manifest(filepath, file_hash, manifest, manifest_path=".archive_hashes"):
    """Add a file's hash to the manifest after successful archival.

    Args:
        filepath: Path to the archived file.
        file_hash: SHA-256 hash of the file content.
        manifest: dict mapping hash -> list of filenames (modified in place).
        manifest_path: Path to the manifest JSON file.
    """
    filename = Path(filepath).name
    if file_hash not in manifest:
        manifest[file_hash] = []
    manifest[file_hash].append(filename)
    save_manifest(manifest, manifest_path)
