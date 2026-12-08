"""Example: parametric model workflow for a simple bracket or cantilever style design."""

from design_forge.server import generate_parametric_model, export_design

model = generate_parametric_model(
    model_name="cantilever_demo",
    dimensions={
        "length": 200.0,
        "width": 30.0,
        "thickness": 8.0,
        "load": 1000.0,
    },
)

print(model)
print(export_design("cantilever_demo", format_name="step"))
