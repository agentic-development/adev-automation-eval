# Constitution: adev-automation-eval

## Identity

adev-automation-eval is a Python CSV processing pipeline that scans an inbox directory, validates file structure, transforms data (normalizing dates, parsing currencies, categorizing rows), generates markdown summary reports, and archives processed files.

## Non-Negotiable Principles

1. **Zero external dependencies** -- use only Python stdlib (`csv`, `datetime`, `pathlib`, `shutil`, `json`, `re`). No pip installs.
2. **File-based processing** -- no databases, no network calls, no Docker. All I/O is local filesystem.
3. **Modular pipeline** -- each processing stage (validate, transform, report, archive) is a separate module in `processor/`.
4. **PEP 8 compliance** -- follow standard Python style conventions.
5. **Deterministic output** -- given the same input CSV files, the pipeline produces the same reports (aside from timestamps).

## Coding Standards

### Language and Runtime

- **Language:** Python 3.11+
- **Test runner:** unittest (stdlib)
- **No external packages** -- not even pytest

### Conventions

- **Naming:** snake_case for functions/variables, PascalCase for classes
- **File structure:** pipeline modules in `processor/`, tests in `tests/`, entry point at `run_processor.py`
- **Import ordering:** stdlib first, then local imports
- **Error handling:** validation failures move files to `errors/` with reason logs; fatal errors exit with code 1

## Quality Gates

```bash
python3 -m unittest discover -s tests -v
```
