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

## What does not execute yet

There is no CAD generation, FEM solving, background job queue, or file export in this repository. `generate_parametric_model` records a specification, `inspect_model` reports metadata only, and `export_design` records a request. A future CAD bridge (for example FreeCAD) is where real execution would plug in, behind the same tool signatures.
