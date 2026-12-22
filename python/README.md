# DesignForge MCP — Python package

The Python MCP server for DesignForge MCP. It exposes seven tools over stdio: four validated metadata tools (`create_design_session`, `generate_parametric_model`, `inspect_model`, `export_design`), `analyze_cantilever_beam` (closed-form beam mechanics), and the FreeCAD bridge tools `export_freecad_macro` / `build_with_freecad` (parametric spec in millimetres → FreeCAD macro → STEP/STL/FCStd when FreeCAD is installed).

Install and run (Python 3.10+):

```bash
python -m venv .venv
source .venv/bin/activate
pip install -U pip
pip install -e .
python -m design_forge.server
```

See the repository README for MCP client configuration, the tool reference, and limitations; `docs/freecad-bridge.md` covers FreeCAD installation and bridge limits.
