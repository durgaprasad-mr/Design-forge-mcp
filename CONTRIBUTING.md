# Contributing to DesignForge MCP

Thanks for your interest. This is a small project, so the process is light.

## Setup

Python MCP server (Python 3.10+):

```bash
cd python
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e . pytest
```

Java task API (JDK 21, Maven 3.6.3+):

```bash
cd java
mvn clean package
```

## Before you open a pull request

- Run the Python tests from the repository root: `python -m pytest -q tests python/tests`
- Add or update tests for any behaviour you change. Tool input validation and honest result statuses are covered in `python/tests/test_server_tools.py` — keep that coverage.
- Keep tool results honest: if a tool does not actually generate, inspect, or export geometry, its result must not claim it did.
- If you add or change an MCP tool, update the tools table in `README.md` and `docs/tools.md` in the same pull request.
- Keep changes focused; unrelated reformatting makes review harder.

## Good first contributions

- A FreeCAD (or other CAD) bridge behind the existing four tools.
- Migrating the server from the mcp 1.x `FastMCP` API to the mcp 2.x `MCPServer` API, then relaxing the version cap in `python/pyproject.toml`.
- Persistence for the Java task API.

## Reporting bugs

Open an issue with your OS, Python/Java versions, the exact command or MCP client config you used, and the full error output.
