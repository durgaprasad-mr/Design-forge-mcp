# Example workflows

The runnable example in this directory is `cantilever_fem.py`: it records a validated parametric specification and an export request (no FEM solver or CAD backend runs yet). See `docs/examples.md` for the expected output and for calling the tools from Python or an MCP client.

Intended workflow once a CAD bridge exists:

1. `create_design_session` for the project.
2. `generate_parametric_model` with named dimensions.
3. Bridge generates geometry; `inspect_model` reports real components.
4. `export_design` writes STEP/STL/OBJ/PNG files.

Steps 3-4 currently return metadata-only results that say so explicitly.
