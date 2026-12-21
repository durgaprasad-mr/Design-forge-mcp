# Examples

## Parametric specification example

`examples/cantilever_fem.py` builds a validated parametric specification and an export request for a cantilever-style part. Despite the filename, it runs no FEM solver — there is no solver in this repository yet.

```bash
pip install -e ./python
python examples/cantilever_fem.py
```

Expected output (values, not a rendered model):

```text
{'model_name': 'cantilever_demo', 'dimensions': {'length': 200.0, 'width': 30.0, 'thickness': 8.0, 'load': 1000.0}, 'status': 'ready_for_generation', 'summary': "Specification for 'cantilever_demo' recorded with 4 parameter(s); no geometry generated yet"}
{'model_name': 'cantilever_demo', 'format': 'step', 'output_path': 'exports/cantilever_demo.step', 'status': 'export_requested', 'note': 'No file was written; a connected CAD backend performs the export.'}
```

## Calling the tools from Python

```python
from design_forge.server import create_design_session, export_design, generate_parametric_model

session = create_design_session(project_name="pump_mount", design_type="mechanical")
model = generate_parametric_model(
    model_name="wall_bracket",
    dimensions={"length": 120.0, "width": 80.0, "height": 30.0, "thickness": 5.0},
)
export = export_design("wall_bracket", format_name="step")
print(session, model, export)
```

## Calling the tools from an MCP client

Configure the client as shown in the README, then ask it to create a session, generate a parametric model with named dimensions, and request an export. The client will show the same JSON payloads as above.
