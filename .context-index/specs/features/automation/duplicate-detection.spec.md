# Live Spec: Duplicate Detection

<!-- Live Spec within the automation charter.
     Parent Charter: .context-index/specs/features/automation/charter.md -->

---
charter: automation
status: review-pending
risk_level: low
milestone: v2
revision: 1
charter-revision: 1
created: 2026-05-06
updated: 2026-05-06
charter-extension: true
---

## Behavioral Contract

### Preconditions

- The CSV processing pipeline is operational.
- The archive directory may contain previously processed files.

### Behaviors

1. **When** a CSV file in the inbox has identical content (by hash) to a file already in the archive **then** the file is flagged as a duplicate and skipped (not processed).
2. **When** a CSV file in the inbox has identical content to another file in the same inbox batch **then** only the first occurrence is processed; subsequent duplicates are flagged.
3. **When** a duplicate is detected **then** a warning is printed and the file is moved to an `errors/` directory with a reason log indicating it is a duplicate.
4. **When** no duplicates exist **then** all files are processed normally (no performance impact).
5. **When** duplicate detection is disabled in config (`duplicate_detection: false`) **then** all files are processed without checking.

### Postconditions

- Duplicate files are not processed, reported, or archived.
- A hash manifest (`.archive_hashes`) is maintained alongside the archive directory for fast lookups.
- The hash manifest is updated after each successful archival.

### Error Cases

| Condition | Expected Behavior | Error Code |
|-----------|-------------------|------------|
| Hash manifest file corrupted | Rebuild from archive directory contents | N/A |
| Hash manifest missing | Rebuild from archive directory contents | N/A |
| Identical filenames but different content | Both processed (content hash differs) | N/A |
| Empty CSV files | Hash computed on empty content, deduplication still works | N/A |

## System Constitution Reference

- **Principle:** "Zero external dependencies" -- Uses stdlib hashlib for SHA-256. Compliant.
- **Principle:** "File-based processing" -- Hash manifest is a simple JSON file. Compliant.
- **Principle:** "Deterministic output" -- Same files produce same hashes. Compliant.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| T1 | Create `processor/dedup.py` with hash computation and manifest management | small |
| T2 | Add `check_duplicate(filepath, manifest)` function | small |
| T3 | Add `update_manifest(filepath, manifest_path)` function | small |
| T4 | Integrate duplicate checking into `run_processor.py` before processing | small |
| T5 | Write unit tests for dedup module | small |

## Acceptance Criteria

- [ ] `processor/dedup.py` exists with duplicate detection functions
- [ ] Files with identical content to archived files are skipped
- [ ] Files with identical content within the same batch are deduplicated
- [ ] Hash manifest is created and maintained in `.archive_hashes`
- [ ] Missing/corrupted manifest is rebuilt from archive contents
- [ ] Duplicate detection can be disabled via config
- [ ] All quality gates pass
- [ ] No constitutional violations introduced
