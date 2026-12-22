# Execution model

## MCP tool execution

An MCP client launches `python -m design_forge.server` and talks to it over stdin/stdout using the Model Context Protocol. Each tool call runs in-process, validates its arguments, and returns a JSON payload. Invalid arguments come back as tool errors.

The tools can also be called as plain Python functions, which is how the tests and examples use them:

```python
from design_forge.server import generate_parametric_model

result = generate_parametric_model(
    model_name="bearing_support",
    dimensions={"length": 45.0, "radius": 18.0},
)
print(result)
```

## Java task API execution

The Spring Boot service is a separate process with an in-memory task store:

```http
GET  /api/design
POST /api/design          { "id": "t1", "projectName": "bracket", "designType": "mechanical" }
GET  /api/design/{id}
```

`POST` returns `201` with the stored task (`status` defaults to `created`), `409` if the `id` already exists, and `400` if required fields are blank or `exportFormat` is not one of `step`/`stl`/`obj`/`png`. The Python and Java processes do not call each other.

## FreeCAD bridge execution

`export_freecad_macro` validates a parametric spec (millimetres) and returns the JSON spec plus a FreeCAD macro, without running anything. `build_with_freecad` writes `<model>_spec.json` and `<model>_freecad.py` under a relative `output_dir`, then — if a FreeCAD command-line binary is found (`DESIGNFORGE_FREECAD_CMD`, else `freecadcmd`/`FreeCADCmd` on PATH) — runs it as a subprocess with a 120-second timeout and the output path in `DESIGNFORGE_OUTPUT`. It reports `exported` only when the binary exits 0 and the STEP/STL/FCStd file exists non-empty; otherwise `freecad_not_found` or `freecad_failed` with the captured output. See [freecad-bridge.md](freecad-bridge.md) for install steps.

## What does not execute yet

There is no FEM solving, background job queue, sketch-based modelling, or geometry inspection in this repository. `generate_parametric_model` records a specification, `inspect_model` reports metadata only, and `export_design` records a request.
