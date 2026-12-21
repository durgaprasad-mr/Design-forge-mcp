# Examples

## Cantilever sizing example

`examples/cantilever_fem.py` records a parametric specification, then runs
the closed-form Euler–Bernoulli beam analysis on the same part. Despite the
historical filename it runs no FEM solver — there is no solver in this
repository yet; the numbers are analytic.

```bash
pip install -e ./python
python examples/cantilever_fem.py
```

Expected output:

```text
Specification for 'cantilever_demo' recorded with 3 parameter(s); no geometry generated yet
peak bending stress : 14.31 MPa
tip deflection      : 0.458 mm
safety factor (yield): 17.5
```

(1 m structural-steel cantilever, 50×100 mm section, 1 kN tip load,
self-weight included.)

## Calling the tools from Python

```python
from design_forge.server import (
    analyze_cantilever_beam,
    create_design_session,
    export_design,
    generate_parametric_model,
)

session = create_design_session(project_name="pump_mount", design_type="mechanical")
model = generate_parametric_model(
    model_name="wall_bracket",
    dimensions={"length": 120.0, "width": 80.0, "height": 30.0, "thickness": 5.0},
)
check = analyze_cantilever_beam(
    length_m=0.12, width_m=0.08, height_m=0.03, tip_load_n=250.0,
    material="aluminium_6061_t6",
)
export = export_design("wall_bracket", format_name="step")
print(session, model, check["results"], export)
```

## Calling the tools from an MCP client

Configure the client as shown in the README, then ask it to create a
session, generate a parametric model with named dimensions, check the beam
sizing, and request an export. The client will show the same JSON payloads
as above.
