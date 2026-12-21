"""Cantilever sizing example: parametric spec + real closed-form check.

Despite the historical filename this is not FEM. It records a parametric
specification through the MCP tool, then runs the Euler-Bernoulli beam
analysis on the same dimensions and prints the numbers an engineer would
check first: peak stress, tip deflection, and safety factor.
"""

from design_forge.server import analyze_cantilever_beam, generate_parametric_model

model = generate_parametric_model(
    model_name="cantilever_demo",
    dimensions={"length_mm": 1000.0, "width_mm": 50.0, "height_mm": 100.0},
)
print(model["summary"])

analysis = analyze_cantilever_beam(
    length_m=1.0, width_m=0.05, height_m=0.10, tip_load_n=1000.0,
    material="structural_steel",
)
r = analysis["results"]
print(f"peak bending stress : {r['max_bending_stress_mpa']:.2f} MPa")
print(f"tip deflection      : {r['tip_deflection_mm']:.3f} mm")
print(f"safety factor (yield): {r['safety_factor_yield']:.1f}")
for warning in analysis["warnings"]:
    print(f"warning: {warning}")
