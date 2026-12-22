# Example workflows

Runnable examples in this directory: `cantilever_fem.py` (parametric specification plus closed-form beam sizing; no FEM solver) and `freecad_bracket.py` (FreeCAD bridge: writes the JSON spec and a runnable FreeCAD macro, and builds a STEP file when FreeCAD is installed). See `docs/examples.md` and `docs/freecad-bridge.md`.

CAD workflow with the bridge:

1. `create_design_session` for the project.
2. `generate_parametric_model` with named dimensions.
3. `export_freecad_macro` with the same dimensions in millimetres (box/cylinder/sphere/cone, optional box through-holes) for a spec + macro, or `build_with_freecad` to build and export STEP/STL/FCStd through an installed FreeCAD binary.
4. Without FreeCAD, run the generated macro on a machine that has it: `freecadcmd <model>_freecad.py`.

`inspect_model` and `export_design` still return metadata-only results that say so explicitly.
