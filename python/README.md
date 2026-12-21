# DesignForge MCP — Python package

The Python MCP server for DesignForge MCP. It exposes four validated design-workflow tools (`create_design_session`, `generate_parametric_model`, `inspect_model`, `export_design`) over stdio. The tools handle design metadata and specifications; they do not drive a CAD kernel yet.

Install and run (Python 3.10+):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
python -m design_forge.server
```

See the repository README for MCP client configuration, the tool reference, and honest limitations.
