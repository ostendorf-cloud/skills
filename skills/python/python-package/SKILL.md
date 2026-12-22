---
name: python-package
description: "How a Python command line tool is laid out, built and installed with uv: pyproject.toml, src layout, entry point, lockfile. Use when creating a Python tool or changing its pyproject.toml."
paths: "**/pyproject.toml, **/uv.lock"
license: Apache-2.0
---

# python-package

The code itself: skill `python`.

## Layout

- Start with `uv init --package <name>`.
- `src/<package>/` with `cli.py` for arguments and output. The logic is in other modules.
- `src/<package>/py.typed` when others import the package.
- `tests/` beside `src/`, never inside it.

## pyproject.toml

- `[project]`: `name`, `version`, `description`, `readme`, `license`, `requires-python`, `dependencies`.
- `requires-python` is the oldest version the tests run on.
- `[project.scripts]`: `<command> = "<package>.cli:main"`.
- `[build-system]`: `uv_build` with a lower and an upper bound, as `uv init` writes it.
- Development tools (`mypy`, `pytest`, `ruff`) in `[dependency-groups]`, group `dev`.
- The configuration of `ruff`, `mypy` and `pytest` is in this file.
- `uv.lock` is committed.

## Dependencies

- Standard library when it does the job. One library per job.
- Add with `uv add`, development tools with `uv add --dev`.
- Arguments stay with `argparse`.

## Use

- `--version` prints the version from `importlib.metadata`.
- Run in the repository: `uv run <command>`.
- Build: `uv build`.
- Install for users: `uv tool install <name>`. The README names this command.

## Never

- `setup.py`, `setup.cfg`, `requirements.txt`.
- The version in a second place.
- `pip install` into the system Python.

## Check

- `uv lock --check`, `uv build` and `uv run pytest` pass.
- The built wheel starts: `uvx --from dist/<wheel> <command> --version`.
