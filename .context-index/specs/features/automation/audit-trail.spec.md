# Live Spec: Audit Trail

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
- An `audit/` directory is created on first use.

### Behaviors

1. **When** a CSV file is processed successfully **then** an audit record is appended to `audit/audit.log` with timestamp, filename, status "processed", file type, and row count.
2. **When** a CSV file fails validation **then** an audit record is appended with timestamp, filename, status "failed", and the failure reason.
3. **When** a CSV file is detected as a duplicate **then** an audit record is appended with timestamp, filename, status "duplicate", and the content hash.
4. **When** the pipeline starts a run **then** a "run_start" audit record is appended with timestamp and the number of files found.
5. **When** the pipeline completes a run **then** a "run_end" audit record is appended with timestamp, processed count, failed count, and duplicate count.
6. **When** the audit log file does not exist **then** it is created with a header line.
7. **When** writing to the audit log fails **then** a warning is printed to stderr and the pipeline continues.

### Postconditions

- Every pipeline run leaves a complete trace in the audit log.
- The audit log is append-only (never truncated or overwritten).
- Each record is a single JSON line (JSONL format) for easy parsing.

### Error Cases

| Condition | Expected Behavior | Error Code |
|-----------|-------------------|------------|
| `audit/` directory not writable | Warning to stderr, pipeline continues | N/A |
| Audit log file locked by another process | Warning to stderr, pipeline continues | N/A |
| Disk full | Warning to stderr, pipeline continues | N/A |

## System Constitution Reference

- **Principle:** "Zero external dependencies" -- Uses stdlib json and datetime. Compliant.
- **Principle:** "File-based processing" -- Audit log is a local JSONL file. Compliant.
- **Principle:** "Modular pipeline" -- Audit trail is a separate module `processor/audit.py`. Compliant.
- **Principle:** "Reliability" -- Audit failures never crash the pipeline. Compliant.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| T1 | Create `processor/audit.py` with `log_event(event_type, details)` function | small |
| T2 | Integrate audit logging into `run_processor.py` at all pipeline stages | small |
| T3 | Write unit tests for audit module | small |

## Acceptance Criteria

- [ ] `processor/audit.py` exists with `log_event` function
- [ ] Audit log is created at `audit/audit.log` in JSONL format
- [ ] Successful processing, failures, and duplicates are all logged
- [ ] Run start and end events are logged
- [ ] Audit log failures do not crash the pipeline
- [ ] All quality gates pass
- [ ] No constitutional violations introduced
