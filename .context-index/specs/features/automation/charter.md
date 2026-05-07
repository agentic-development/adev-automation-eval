---
status: draft
revision: 1
---

# Feature Charter: automation

## Business Intent

Provide a CSV processing pipeline that automates inbox file handling: validate structure, transform data, generate summary reports, and archive processed files.

## Scope and Boundaries

### In Scope

- CSV validation with schema detection (expense reports, timesheets)
- Data transformation: date normalization, currency parsing, row categorization
- Markdown report generation with category breakdowns
- File archiving with timestamp prefixes
- Error handling: invalid files moved to errors/ with reason logs

### Out of Scope

- Real-time file watching (see TODO: Scheduled watching mode)
- Email notifications (see TODO: Email notification on errors)
- Database storage
- Network operations

## Capability Map

| Capability | Description | Priority | Status |
|-----------|-------------|----------|--------|
| CSV Validation | Structure and schema checks per file type | must-have | implemented |
| Data Transformation | Date normalization, currency parsing, categorization | must-have | implemented |
| Report Generation | Markdown summary reports with category breakdowns | must-have | implemented |
| File Archiving | Timestamp-prefixed archival of processed files | must-have | implemented |
| Pipeline Orchestration | End-to-end processing with error handling | must-have | implemented |

| Email Notification | Send email alerts when files fail validation | should-have | specified |
| Configurable Validation | Custom validation rules via config.json | should-have | specified |
| Duplicate Detection | Detect and skip duplicate CSV files by content hash | should-have | specified |
| Scheduled Watching | Poll inbox for new files on a configurable interval | should-have | specified |
| Audit Trail | Log all pipeline events to JSONL audit log | should-have | specified |

## Quality Attributes

| Attribute | Requirement |
|-----------|-------------|
| Portability | Runs on any system with Python 3.11+ |
| Simplicity | Zero external dependencies |
| Reliability | Validation failures are handled gracefully |
| Determinism | Same input produces same output |
