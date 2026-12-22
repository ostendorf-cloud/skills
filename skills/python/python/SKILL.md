---
name: python
description: "Rules for Python code: layout, types, errors, subprocesses, ruff, mypy, tests. Use when writing or changing a Python script or module."
paths: "**/*.py"
license: Apache-2.0
---

# python

A tool that is installed: also skill `python-package`.

## Shape

- `main(argv: Sequence[str] | None = None) -> int`, called by `sys.exit(main())` behind `if __name__ == "__main__":`.
- No work at import.
- Pure functions do the work. `main` only reads arguments and prints.
- Arguments: `argparse`, in scripts and in tools.
- A single-file script uses the standard library only. It needs a package: make it a tool.
- `pathlib` for paths. `encoding="utf-8"` when reading or writing text.

## Types

- Type hints on every function, tests included.
- `mypy` with `strict = true`.
- Data from outside (`json.loads`, environment) is checked and turned into a dataclass at the edge. No `Any` beyond it.

## Errors

- Catch the narrowest exception, at the place that can act on it.
- `main` turns an expected error into one line on stderr and an exit code. No traceback for it.

## Other programs

- `subprocess.run` with an argument list and `check=True`, or a handled return code.
- `timeout` where the program can hang, such as network access.

## Tools

- `ruff check` and `ruff format`. Rules: `E`, `F`, `W`, `I`, `B`, `UP`, `SIM`, `A`, `C4`, `N`, `PTH`, `RET`, `RUF`, `S`. With `pytest` also `PT`.
- Ignored: `S603` and `S607` everywhere, `S101` in `pytest` tests.
- Tests in `tests/`: `unittest` for scripts, `pytest` for tools.

## Never

- `shell=True`. A command built by string concatenation.
- Bare `except`. An exception that is swallowed.
- `assert` for validation outside tests.
- A mutable default argument.
- `# noqa` or `# type: ignore` without code and reason.

## Check

- `ruff check`, `ruff format --check`, `mypy` and the tests pass.
