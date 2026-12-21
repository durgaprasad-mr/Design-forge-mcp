# Tools

The Python MCP server (`designforge`, stdio) exposes exactly five tools. Four validate inputs and return structured metadata; `analyze_cantilever_beam` computes real closed-form beam mechanics. None drives a CAD kernel yet, and the metadata tools' results say so.

| Tool | Arguments | Returns |
| --- | --- | --- |
| `create_design_session` | `project_name: str`, `design_type: str` | `session_id` (unique, slugified), `status: created` |
| `generate_parametric_model` | `model_name: str`, `dimensions: {name: positive number}` | The validated specification, `status: ready_for_generation` |
| `inspect_model` | `model_name: str` | `status: metadata_only`, empty `components`, and a warning that no geometry was inspected |
| `export_design` | `model_name: str`, `format_name: str = "step"` | `status: export_requested` and the intended `output_path`; no file is written |
| `analyze_cantilever_beam` | `length_m`, `width_m`, `height_m`, `tip_load_n` (SI), `material = "structural_steel"`, `include_self_weight = true` | Peak bending/shear stress, tip deflection/slope, safety factor vs yield, section properties, assumptions, and validity warnings (short/deep beam, deflection > L/10, stress > yield, safety factor < 1.5) |

## Validation rules

- Names must be non-empty strings.
- `dimensions` must be a non-empty object; every value must be a positive, finite number (booleans and numeric strings are rejected).
- `format_name` must be one of `step`, `stl`, `obj`, `png` (case-insensitive).
- `model_name` for export may only contain letters, digits, `.`, `_`, `-` — path separators and `..` are rejected.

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

A CAD bridge would add tools such as `create_document`, `create_object`, `edit_object`, `execute_code`, and `run_fem_analysis`. They do not exist in the server today; do not configure a client expecting them.
