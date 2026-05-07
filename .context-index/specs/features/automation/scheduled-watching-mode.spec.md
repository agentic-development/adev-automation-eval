# Live Spec: Scheduled Watching Mode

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
- The `run_processor.py` entry point exists and handles single-run processing.

### Behaviors

1. **When** the user runs `python3 run_processor.py --watch` **then** the pipeline enters watching mode, polling the inbox every N seconds (default 30) for new CSV files.
2. **When** the user runs `python3 run_processor.py --watch --interval 60` **then** the polling interval is set to 60 seconds.
3. **When** new CSV files appear in the inbox during watching mode **then** they are processed through the normal pipeline stages.
4. **When** no new files appear during a poll cycle **then** a heartbeat message is printed and the watcher sleeps until the next cycle.
5. **When** the user sends SIGINT (Ctrl+C) during watching mode **then** the watcher exits gracefully with a summary of total files processed.
6. **When** the user runs without `--watch` **then** the pipeline runs once and exits (existing behavior unchanged).
7. **When** `--watch` is used with `--interval` set to a value less than 5 **then** the interval is clamped to 5 seconds minimum.

### Postconditions

- Watching mode processes files in the same way as single-run mode.
- Each poll cycle independently handles its own batch of files.
- Graceful shutdown on SIGINT preserves all already-processed results.

### Error Cases

| Condition | Expected Behavior | Error Code |
|-----------|-------------------|------------|
| Invalid interval value (not a number) | Error message and exit with code 1 | N/A |
| Inbox directory deleted during watch | Error printed, watcher continues polling | N/A |
| Processing error during watch cycle | Error logged, watcher continues to next cycle | N/A |

## System Constitution Reference

- **Principle:** "Zero external dependencies" -- Uses stdlib `time`, `signal`, `argparse`. Compliant.
- **Principle:** "File-based processing" -- Watching mode polls the filesystem. Compliant.
- **Principle:** "Modular pipeline" -- Watcher is implemented as a new module `processor/watcher.py`. Compliant.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| T1 | Create `processor/watcher.py` with polling loop and signal handling | small |
| T2 | Add `argparse` to `run_processor.py` for `--watch` and `--interval` flags | small |
| T3 | Refactor `main()` to support both single-run and watch modes | small |
| T4 | Write unit tests for watcher module | small |

## Acceptance Criteria

- [ ] `--watch` flag enters polling mode
- [ ] `--interval` configures poll interval (default 30s, min 5s)
- [ ] New files in inbox are processed each cycle
- [ ] SIGINT exits gracefully with summary
- [ ] No `--watch` flag preserves existing single-run behavior
- [ ] All quality gates pass
- [ ] No constitutional violations introduced
