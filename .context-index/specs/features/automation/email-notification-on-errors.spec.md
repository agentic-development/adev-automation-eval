# Live Spec: Email Notification on Errors

<!-- Live Spec within the automation charter.
     This defines a specific behavioral contract that drives implementation and testing.
     Parent Charter: .context-index/specs/features/automation/charter.md -->
<!-- Charter extension: "Email notification on errors" is not in the current capability map.
     This spec extends the charter scope. -->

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
constitutional-exception: "No network calls -- exception granted for the optional email notification subsystem. Core pipeline remains network-free. Notifications are silently skipped when unconfigured."
infra_requirements:
  systems:
    - name: "SMTP Server"
      env_vars: []
      notes: "Configuration via config.json (smtp_host, smtp_port, sender, recipients). Entirely optional -- pipeline functions without it."
  ci_tag: "integration"
---

## Behavioral Contract

### Preconditions

- The CSV processing pipeline is operational (validate, transform, report, archive stages work).
- A `config.json` file MAY exist in the project root with an `email` section.
- If `config.json` is absent or the `email` key is missing, the notification subsystem is inactive.

### Behaviors

1. **When** a CSV file fails validation and `config.json` contains a valid `email` configuration **then** an email is sent to all configured recipients with the filename and failure reason.
2. **When** a CSV file fails validation and `config.json` is missing or has no `email` key **then** no email is sent and no error is raised.
3. **When** a CSV file fails validation and the SMTP connection fails **then** the failure is logged to stderr but the pipeline continues without interruption.
4. **When** `config.json` exists but has incomplete email configuration (missing host, port, sender, or recipients) **then** the notification is silently skipped.
5. **When** multiple CSV files fail in a single run **then** each failure triggers a separate notification.

### Postconditions

- The pipeline's exit code and processing behavior are unchanged regardless of notification success or failure.
- Failed files are still moved to `errors/` with reason logs (existing behavior preserved).
- If email was sent successfully, SMTP connection is closed cleanly.

### Error Cases

| Condition | Expected Behavior | Error Code |
|-----------|-------------------|------------|
| `config.json` missing | Notifications silently skipped | N/A |
| `email` key missing from config | Notifications silently skipped | N/A |
| Incomplete email config (missing required fields) | Notifications silently skipped | N/A |
| SMTP connection refused | Warning printed to stderr, pipeline continues | N/A |
| SMTP authentication failure | Warning printed to stderr, pipeline continues | N/A |
| Invalid recipient address | Warning printed to stderr, pipeline continues | N/A |
| `config.json` is malformed JSON | Warning printed to stderr, notifications skipped | N/A |

## System Constitution Reference

- **Principle:** "Zero external dependencies" -- Applies because smtplib is Python stdlib, so no pip install is needed. Compliant.
- **Principle:** "No network calls" -- Email sending is a network call. Exception granted because it is optional and the core pipeline remains network-free.
- **Principle:** "Modular pipeline" -- The notifier is a separate module (`processor/notifier.py`), following the existing pattern.
- **Principle:** "Reliability" -- Notification failures never crash the pipeline; they are handled gracefully.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| T1 | Create `processor/notifier.py` with `send_error_notification(filename, reason, config)` | small |
| T2 | Add `load_config()` helper to read and validate `config.json` | small |
| T3 | Integrate notification call into `run_processor.py` error path | small |
| T4 | Write unit tests for notifier module (mock SMTP) | small |
| T5 | Write unit tests for config loading (missing, malformed, incomplete) | small |

## Acceptance Criteria

- [ ] `processor/notifier.py` exists with `send_error_notification` function
- [ ] `load_config()` reads `config.json` and returns config dict or empty dict
- [ ] Email is sent when config is valid and a file fails validation
- [ ] No error raised when `config.json` is missing
- [ ] No error raised when `email` key is missing from config
- [ ] No error raised when SMTP connection fails
- [ ] Pipeline exit code and behavior unchanged by notification feature
- [ ] All quality gates pass (tests, lint)
- [ ] No constitutional violations introduced (beyond the noted exception)
