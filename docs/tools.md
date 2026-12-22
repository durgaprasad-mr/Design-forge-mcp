# Tools

The Python MCP server (`designforge`, stdio) exposes exactly seven tools. Four validate inputs and return structured metadata; `analyze_cantilever_beam` computes real closed-form beam mechanics; the two FreeCAD bridge tools generate a runnable FreeCAD macro from a parametric spec and, when FreeCAD is installed, build and export the part. See [freecad-bridge.md](freecad-bridge.md).

| Tool | Arguments | Returns |
| --- | --- | --- |
| `create_design_session` | `project_name: str`, `design_type: str` | `session_id` (unique, slugified), `status: created` |
| `generate_parametric_model` | `model_name: str`, `dimensions: {name: positive number}` | The validated specification, `status: ready_for_generation` |
| `inspect_model` | `model_name: str` | `status: metadata_only`, empty `components`, and a warning that no geometry was inspected |
| `export_design` | `model_name: str`, `format_name: str = "step"` | `status: export_requested` and the intended `output_path`; no file is written |
| `export_freecad_macro` | `model_name: str`, `dimensions: {name: mm}`, `shape = "box"`, `holes = null`, `format_name = "step"` | `status: macro_generated`, the JSON spec (analytic volume/bounding box, warnings), and the FreeCAD macro source; no geometry built |
| `build_with_freecad` | Same spec, plus `output_dir = "exports"` (relative) | `status: exported` with the STEP/STL/FCStd path and size when a FreeCAD binary ran successfully; `freecad_not_found` (spec + macro written, no geometry claimed) or `freecad_failed` with FreeCAD's captured output |
| `analyze_cantilever_beam` | `length_m`, `width_m`, `height_m`, `tip_load_n` (SI), `material = "structural_steel"`, `include_self_weight = true` | Peak bending/shear stress, tip deflection/slope, safety factor vs yield, section properties, assumptions, and validity warnings (short/deep beam, deflection > L/10, stress > yield, safety factor < 1.5) |

## Validation rules

- Names must be non-empty strings.
- `dimensions` must be a non-empty object; every value must be a positive, finite number (booleans and numeric strings are rejected).
- `format_name` must be one of `step`, `stl`, `obj`, `png` (case-insensitive).
- `model_name` for export may only contain letters, digits, `.`, `_`, `-` — path separators and `..` are rejected.
- Bridge dimensions are millimetres, per shape: box `length`/`width`/`height` (optional through-`holes`), cylinder `radius`/`height`, sphere `radius`, cone `radius1`/`radius2`/`height`. Aliases and an `_mm` suffix are accepted; unknown/missing/duplicate dimensions and values over 10,000 mm are rejected. Bridge `format_name` must be `step`, `stl`, or `fcstd`; `output_dir` must be relative without `..`.

## Examples

```json
{ "project_name": "bracket-assembly", "design_type": "mechanical" }
```

```json
{ "model_name": "mounting_bracket", "dimensions": { "length": 120.0, "width": 80.0, "height": 45.0 } }
```

```json
{ "model_name": "mounting_bracket", "format_name": "stl" }
```

## Planned tools (not implemented)

Sketch-based tools such as `create_document`, `create_object`, `edit_object`, `execute_code`, and `run_fem_analysis` do not exist in the server today; do not configure a client expecting them. The bridge covers primitives plus box through-holes only.
