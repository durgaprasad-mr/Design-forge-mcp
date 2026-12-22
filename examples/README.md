# Examples

- `cantilever_fem.py` — records a parametric specification, then runs the
  closed-form beam analysis (stress, deflection, safety factor) on the same
  part. Analytic, not FEM: no solver runs. Run it after
  `pip install -e ./python` with `python examples/cantilever_fem.py`.
- `freecad_bracket.py` — FreeCAD bridge: a 120×80×10 mm bracket with two
  6 mm holes. Writes `exports/wall_bracket_spec.json` and
  `exports/wall_bracket_freecad.py`, and exports STEP when a FreeCAD
  binary is installed (otherwise reports `freecad_not_found`). Run with
  `python examples/freecad_bracket.py`; see `docs/freecad-bridge.md`.
