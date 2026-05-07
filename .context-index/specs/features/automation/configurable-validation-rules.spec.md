# Live Spec: Configurable Validation Rules

<!-- Live Spec within the automation charter.
     Parent Charter: .context-index/specs/features/automation/charter.md -->
<!-- Charter extension: custom validation rules are not in the current capability map. -->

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
- Validation schemas are currently hardcoded in `processor/validator.py` (SCHEMAS dict).
- A `config.json` file MAY exist with a `validation_rules` section defining custom schemas.

### Behaviors

1. **When** `config.json` contains a `validation_rules` section with custom schemas **then** those schemas are merged with the built-in schemas (custom schemas override built-in ones for the same file type).
2. **When** `config.json` is missing or has no `validation_rules` key **then** the built-in schemas are used unchanged (backward compatible).
3. **When** a custom schema defines a new file type not in the built-in schemas **then** that file type is recognized during validation.
4. **When** a custom schema overrides required columns for an existing file type **then** the custom columns replace the built-in required columns for that type.
5. **When** `config.json` has a `validation_rules` section with `max_rows` set **then** files exceeding that row count fail validation.
6. **When** `config.json` has `validation_rules.require_headers` set to a list **then** those headers must be present in every CSV regardless of file type.

### Postconditions

- All existing tests continue to pass when no `config.json` is present.
- Custom schemas follow the same structure as built-in schemas (set of required column names).

### Error Cases

| Condition | Expected Behavior | Error Code |
|-----------|-------------------|------------|
| `config.json` missing | Built-in schemas used | N/A |
| `validation_rules` key missing | Built-in schemas used | N/A |
| Custom schema with empty required columns | File type is recognized but no column checks | N/A |
| `max_rows` exceeded | Validation fails with descriptive error | N/A |
| Malformed `validation_rules` (not a dict) | Warning to stderr, built-in schemas used | N/A |

## System Constitution Reference

- **Principle:** "Zero external dependencies" -- config.json is read with stdlib json. Compliant.
- **Principle:** "Modular pipeline" -- Validation rules loading is added to the existing validator module. Compliant.
- **Principle:** "Deterministic output" -- Same config + same input = same output. Compliant.

## Actionable Task Map

| Task | Description | Estimated Complexity |
|------|-------------|---------------------|
| T1 | Add `load_validation_rules(config)` to validator module | small |
| T2 | Refactor `validate_csv` to accept optional custom schemas | small |
| T3 | Integrate config loading into `run_processor.py` | small |
| T4 | Add `max_rows` and `require_headers` support | small |
| T5 | Write unit tests for configurable validation | small |

## Acceptance Criteria

- [ ] Custom schemas from `config.json` override built-in schemas
- [ ] New file types can be defined via config
- [ ] `max_rows` limit enforced when configured
- [ ] `require_headers` enforced across all file types when configured
- [ ] Backward compatible: no config = existing behavior
- [ ] All quality gates pass
- [ ] No constitutional violations introduced
