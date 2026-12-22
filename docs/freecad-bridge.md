# FreeCAD bridge

The bridge turns a parametric specification into real geometry through
[FreeCAD](https://www.freecad.org/), in two steps that also work
separately:

1. **Spec + macro generation** (no FreeCAD needed) — `export_freecad_macro`
   validates the design and returns a JSON spec
   (`designforge.freecad-spec/1`, dimensions in millimetres, analytic
   volume and bounding box) plus a self-contained FreeCAD Python macro.
2. **Build + export** (FreeCAD installed) — `build_with_freecad` writes
   `<model>_spec.json` and `<model>_freecad.py`, runs the macro through
   the FreeCAD command-line binary, and reports `status: exported` only
   after the binary exits 0 and the STEP/STL/FCStd file exists non-empty.
   Without a binary it reports `status: freecad_not_found` and claims no
   geometry file.

## Supported geometry

| Shape | Dimensions (mm) | Notes |
| --- | --- | --- |
| `box` | `length`, `width`, `height` | Optional vertical through-`holes`: `{"diameter", "x", "y"}` from the corner; holes must fit inside the footprint and not overlap |
| `cylinder` | `radius`, `height` | Axis along Z |
| `sphere` | `radius` | Centred at the origin |
| `cone` | `radius1`, `radius2`, `height` | Frustum when `radius2 > 0` |

Aliases are accepted (`l`/`w`/`h`, `r`, `thickness`, `depth`, …) and any
name may carry an `_mm` suffix. Unknown or missing dimensions, duplicate
dimensions via aliases, non-positive values, and anything over a
10,000 mm sanity cap (usually a metres/millimetres mix-up) are rejected.
Warnings flag sub-0.4 mm dimensions, extreme aspect ratios, and holes
that leave less than one diameter of material to the nearest edge.

Export formats: `step` (default), `stl`, `fcstd`.

## Install FreeCAD

FreeCAD is a separate application; it is not a pip dependency of this
project and the MCP server works without it (macro generation only).

- **Ubuntu/Debian:** `sudo apt install freecad` — provides `freecadcmd`.
- **conda-forge:** `conda install -c conda-forge freecad` — provides
  `freecadcmd` in the environment.
- **Windows:** install from <https://www.freecad.org/downloads.php>; the
  command-line binary is `FreeCADCmd.exe` in the install folder's `bin`
  directory.
- **macOS:** `brew install --cask freecad`, or the download page above.

Verify the install:

```bash
freecadcmd --version
```

If the binary is not on `PATH`, point the bridge at it:

```bash
export DESIGNFORGE_FREECAD_CMD=/path/to/freecadcmd   # or FreeCADCmd.exe
```

## Run it

From Python (or the equivalent MCP tool calls):

```python
from design_forge.server import build_with_freecad, export_freecad_macro

# Macro + spec only — works without FreeCAD installed:
result = export_freecad_macro(
    "wall_bracket",
    {"length": 120.0, "width": 80.0, "height": 10.0},
    holes=[{"diameter": 6.0, "x": 15.0, "y": 15.0},
           {"diameter": 6.0, "x": 105.0, "y": 65.0}],
)
open(result["macro_filename"], "w").write(result["macro"])

# Build + export here (needs the FreeCAD binary):
result = build_with_freecad(
    "wall_bracket",
    {"length": 120.0, "width": 80.0, "height": 10.0},
    holes=[{"diameter": 6.0, "x": 15.0, "y": 15.0},
           {"diameter": 6.0, "x": 105.0, "y": 65.0}],
    output_dir="exports",
)
print(result["status"], result["output_path"])
```

Or run a generated macro standalone on any machine with FreeCAD:

```bash
freecadcmd wall_bracket_freecad.py
# writes ./wall_bracket.step and prints one JSON summary line
# (model, output path, FreeCAD-measured volume, validity flags)
DESIGNFORGE_OUTPUT=/tmp/bracket.step freecadcmd wall_bracket_freecad.py
```

A runnable version of the bracket example is in
`examples/freecad_bracket.py`.

The macro itself is plain FreeCAD Python: it builds the solid with the
`Part` workbench (`makeBox` / `makeCylinder` / `makeSphere` /
`makeCone`, holes cut with cylinders), refuses to export unless the
shape `isValid()` and `isClosed()` with positive volume, then exports
STEP via `shape.exportStep`, STL via `MeshPart.meshFromShape`, or the
native document via `doc.saveAs` for FCStd.

## Limits

- Four primitives plus box through-holes only. No sketches, fillets,
  chamfers, threads, assemblies, drawings, or FEM.
- Dimensions are millimetres, always. There is no unit conversion.
- `build_with_freecad` only writes under a relative `output_dir`
  (default `exports/`); absolute paths and `..` are rejected.
- The bridge was developed and tested **without FreeCAD installed** on
  the development machine: the generated macro is executed in the test
  suite against mocked `FreeCAD`/`Part`/`MeshPart` modules that record
  every call, and `run_bridge` is exercised against a fake `freecadcmd`
  executable (success, failure, and exit-0-without-output cases). That
  verifies the macro's logic and the plumbing — it does not verify
  FreeCAD's geometry kernel, and the first real `freecadcmd` run on your
  machine is the true end-to-end check. If it fails, the tool returns
  `freecad_failed` with FreeCAD's captured output instead of a claimed
  export.
