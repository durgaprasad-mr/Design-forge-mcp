"""FreeCAD bridge: parametric spec -> runnable FreeCAD macro -> STEP/STL.

This module has no FreeCAD dependency at import time. It does three things:

1. ``build_spec`` validates a parametric design (a primitive shape plus
   optional through-holes in a box, all dimensions in millimetres) and
   returns a JSON-serialisable spec with analytic volume / bounding box.
2. ``generate_macro`` turns a spec into a self-contained FreeCAD Python
   script. Run it with ``freecadcmd <macro>.py`` on a machine that has
   FreeCAD and it builds the solid, checks it is a valid closed shape,
   and exports STEP (or STL / FCStd).
3. ``run_bridge`` does the whole loop when a FreeCAD command-line binary
   is actually installed: it writes the spec + macro, runs the binary,
   and verifies the output file exists and is non-empty. When no binary
   is found it returns ``status: freecad_not_found`` with the macro path
   and install instructions instead of pretending an export happened.

Supported geometry is deliberately small: box, cylinder, sphere and cone
primitives, plus vertical through-holes cut into a box. No sketches,
fillets, assemblies or FEM. See ``docs/freecad-bridge.md``.
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

SPEC_SCHEMA = "designforge.freecad-spec/1"
SUPPORTED_SHAPES = ("box", "cylinder", "sphere", "cone")
SUPPORTED_FORMATS = ("step", "stl", "fcstd")
MAX_DIMENSION_MM = 10_000.0  # 10 m sanity cap; catches unit mistakes (m vs mm)
MAX_HOLES = 64
FREECAD_ENV_VAR = "DESIGNFORGE_FREECAD_CMD"
_FREECAD_COMMANDS = ("freecadcmd", "FreeCADCmd", "freecad", "FreeCAD")

# Canonical dimension names per shape, and the aliases accepted for each.
_SHAPE_DIMENSIONS: dict[str, dict[str, tuple[str, ...]]] = {
    "box": {
        "length": ("length", "l"),
        "width": ("width", "w", "depth"),
        "height": ("height", "h", "thickness"),
    },
    "cylinder": {
        "radius": ("radius", "r"),
        "height": ("height", "h", "length"),
    },
    "sphere": {
        "radius": ("radius", "r"),
    },
    "cone": {
        "radius1": ("radius1", "r1", "base_radius"),
        "radius2": ("radius2", "r2", "top_radius"),
        "height": ("height", "h", "length"),
    },
}

_SAFE_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _positive_mm(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number (millimetres)")
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{field} must be a positive, finite number (millimetres)")
    if value > MAX_DIMENSION_MM:
        raise ValueError(
            f"{field}={value} mm exceeds the {MAX_DIMENSION_MM:.0f} mm sanity cap; "
            "dimensions are millimetres — check for a metres/millimetres mix-up"
        )
    return value


def _normalise_dimensions(shape: str, dimensions: Any) -> dict[str, float]:
    if not isinstance(dimensions, dict) or not dimensions:
        raise ValueError("dimensions must be a non-empty object of name -> millimetres")
    alias_to_canonical: dict[str, str] = {}
    for canonical, aliases in _SHAPE_DIMENSIONS[shape].items():
        for alias in aliases:
            alias_to_canonical[alias] = canonical
            alias_to_canonical[f"{alias}_mm"] = canonical
    cleaned: dict[str, float] = {}
    for key, value in dimensions.items():
        if not isinstance(key, str) or not key.strip():
            raise ValueError("dimension names must be non-empty strings")
        name = key.strip().lower()
        canonical = alias_to_canonical.get(name)
        if canonical is None:
            expected = ", ".join(sorted(_SHAPE_DIMENSIONS[shape]))
            raise ValueError(
                f"unknown dimension '{key}' for shape '{shape}'; expected: {expected} "
                "(aliases and an optional _mm suffix are accepted)"
            )
        if canonical in cleaned:
            raise ValueError(f"dimension '{canonical}' given more than once (via '{key}')")
        cleaned[canonical] = _positive_mm(value, f"dimension '{canonical}'")
    missing = [name for name in _SHAPE_DIMENSIONS[shape] if name not in cleaned]
    if missing:
        raise ValueError(
            f"shape '{shape}' is missing dimension(s): {', '.join(missing)} "
            "(all dimensions are millimetres)"
        )
    # Diameter is a common way to spec round parts; radius is canonical here,
    # so a diameter key is rejected above with the expected names listed.
    return cleaned


def _normalise_holes(
    shape: str, dims: dict[str, float], holes: Any
) -> list[dict[str, float]]:
    if holes is None:
        return []
    if shape != "box":
        raise ValueError("through-holes are only supported on shape 'box'")
    if not isinstance(holes, list) or len(holes) > MAX_HOLES:
        raise ValueError(f"holes must be a list of at most {MAX_HOLES} objects")
    cleaned: list[dict[str, float]] = []
    for index, hole in enumerate(holes):
        if not isinstance(hole, dict):
            raise ValueError(f"holes[{index}] must be an object with diameter, x, y (mm)")
        unknown = set(hole) - {"diameter", "diameter_mm", "x", "x_mm", "y", "y_mm"}
        if unknown:
            raise ValueError(f"holes[{index}] has unknown key(s): {', '.join(sorted(unknown))}")
        try:
            diameter = _positive_mm(
                hole.get("diameter", hole.get("diameter_mm")), f"holes[{index}].diameter"
            )
            x = hole.get("x", hole.get("x_mm"))
            y = hole.get("y", hole.get("y_mm"))
        except ValueError:
            raise
        for axis, value in (("x", x), ("y", y)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"holes[{index}].{axis} must be a finite number (mm from the box corner)")
        x, y = float(x), float(y)
        radius = diameter / 2.0
        if x - radius < 0 or x + radius > dims["length"] or y - radius < 0 or y + radius > dims["width"]:
            raise ValueError(
                f"holes[{index}] (diameter {diameter} mm at x={x}, y={y}) does not fit "
                f"inside the {dims['length']} x {dims['width']} mm footprint"
            )
        for other in cleaned:
            distance = math.hypot(x - other["x"], y - other["y"])
            if distance < radius + other["diameter"] / 2.0:
                raise ValueError(f"holes[{index}] overlaps an earlier hole")
        cleaned.append({"diameter": diameter, "x": x, "y": y})
    return cleaned


def _analytic_volume(shape: str, dims: dict[str, float], holes: list[dict[str, float]]) -> float:
    if shape == "box":
        volume = dims["length"] * dims["width"] * dims["height"]
        for hole in holes:
            volume -= math.pi * (hole["diameter"] / 2.0) ** 2 * dims["height"]
        return volume
    if shape == "cylinder":
        return math.pi * dims["radius"] ** 2 * dims["height"]
    if shape == "sphere":
        return 4.0 / 3.0 * math.pi * dims["radius"] ** 3
    # cone (frustum when radius2 > 0)
    r1, r2, h = dims["radius1"], dims["radius2"], dims["height"]
    return math.pi * h / 3.0 * (r1**2 + r1 * r2 + r2**2)


def _bounding_box(shape: str, dims: dict[str, float]) -> dict[str, float]:
    if shape == "box":
        return {"x": dims["length"], "y": dims["width"], "z": dims["height"]}
    if shape == "cylinder":
        return {"x": 2 * dims["radius"], "y": 2 * dims["radius"], "z": dims["height"]}
    if shape == "sphere":
        d = 2 * dims["radius"]
        return {"x": d, "y": d, "z": d}
    d = 2 * max(dims["radius1"], dims["radius2"])
    return {"x": d, "y": d, "z": dims["height"]}


def build_spec(
    model_name: str,
    dimensions: dict[str, float],
    shape: str = "box",
    holes: list[dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Validate a parametric design and return its STEP-ready JSON spec.

    All dimensions are millimetres. ``shape`` is one of box / cylinder /
    sphere / cone; a box may also take vertical through-``holes``
    (``{"diameter", "x", "y"}`` measured from the box's corner).
    """
    if not isinstance(model_name, str) or not model_name.strip():
        raise ValueError("model_name must be a non-empty string")
    model_name = model_name.strip()
    if not _SAFE_MODEL_NAME.match(model_name) or ".." in model_name:
        raise ValueError(
            "model_name may only contain letters, digits, '.', '_' and '-', "
            "and must not contain path separators"
        )
    if not isinstance(shape, str) or shape.strip().lower() not in SUPPORTED_SHAPES:
        raise ValueError(f"shape must be one of: {', '.join(SUPPORTED_SHAPES)}")
    shape = shape.strip().lower()
    dims = _normalise_dimensions(shape, dimensions)
    clean_holes = _normalise_holes(shape, dims, holes)

    warnings: list[str] = []
    smallest = min(dims.values())
    largest = max(dims.values())
    if smallest < 0.4:
        warnings.append(
            f"smallest dimension is {smallest} mm — below typical FDM printing / "
            "machining minimums; check the units are really millimetres"
        )
    if largest / smallest > 50:
        warnings.append(
            f"aspect ratio {largest / smallest:.0f}:1 is extreme; the part may be "
            "impractical to manufacture or mesh"
        )
    for index, hole in enumerate(clean_holes):
        edge = min(
            hole["x"] - hole["diameter"] / 2.0,
            dims["length"] - hole["x"] - hole["diameter"] / 2.0,
            hole["y"] - hole["diameter"] / 2.0,
            dims["width"] - hole["y"] - hole["diameter"] / 2.0,
        )
        if edge < hole["diameter"]:
            warnings.append(
                f"holes[{index}] leaves only {edge:.2f} mm of material to the nearest "
                "edge (less than its diameter) — check tear-out strength"
            )

    return {
        "schema": SPEC_SCHEMA,
        "model_name": model_name,
        "shape": shape,
        "units": "mm",
        "dimensions_mm": dims,
        "holes": clean_holes,
        "derived": {
            "volume_mm3": _analytic_volume(shape, dims, clean_holes),
            "bounding_box_mm": _bounding_box(shape, dims),
        },
        "warnings": warnings,
    }


def _validate_format(format_name: str) -> str:
    if not isinstance(format_name, str) or format_name.strip().lower() not in SUPPORTED_FORMATS:
        raise ValueError(f"format_name must be one of: {', '.join(SUPPORTED_FORMATS)}")
    return format_name.strip().lower()


def generate_macro(
    spec: dict[str, Any],
    format_name: str = "step",
    output_filename: str | None = None,
) -> str:
    """Return a self-contained FreeCAD Python script that builds ``spec``.

    The script imports FreeCAD's ``Part`` workbench, builds the solid,
    verifies it is valid and closed, exports it, and prints one JSON
    summary line. The output path defaults to ``output_filename`` next to
    wherever the script is run and can be overridden with the
    ``DESIGNFORGE_OUTPUT`` environment variable.
    """
    fmt = _validate_format(format_name)
    model_name = spec["model_name"]
    if output_filename is None:
        output_filename = f"{model_name}.{fmt}"
    if Path(output_filename).name != output_filename or ".." in output_filename:
        raise ValueError("output_filename must be a plain file name, not a path")
    dims = spec["dimensions_mm"]
    shape = spec["shape"]
    if shape == "box":
        build_lines = [
            f"shape = Part.makeBox({dims['length']!r}, {dims['width']!r}, {dims['height']!r})"
        ]
        for hole in spec["holes"]:
            radius = hole["diameter"] / 2.0
            build_lines.append(
                f"shape = shape.cut(Part.makeCylinder({radius!r}, {dims['height'] + 2.0!r}, "
                f"App.Vector({hole['x']!r}, {hole['y']!r}, -1.0)))"
            )
    elif shape == "cylinder":
        build_lines = [f"shape = Part.makeCylinder({dims['radius']!r}, {dims['height']!r})"]
    elif shape == "sphere":
        build_lines = [f"shape = Part.makeSphere({dims['radius']!r})"]
    else:  # cone
        build_lines = [
            f"shape = Part.makeCone({dims['radius1']!r}, {dims['radius2']!r}, {dims['height']!r})"
        ]

    if fmt == "step":
        export_lines = ["shape.exportStep(output_path)"]
    elif fmt == "stl":
        export_lines = [
            "import MeshPart",
            "mesh = MeshPart.meshFromShape(shape, 0.1, 0.523599, False)",
            "mesh.write(output_path)",
        ]
    else:  # fcstd
        export_lines = ["doc.saveAs(output_path)"]

    doc_name = re.sub(r"[^A-Za-z0-9_]", "_", model_name)
    if doc_name[0].isdigit():
        doc_name = f"part_{doc_name}"
    spec_json = json.dumps(spec, indent=2, sort_keys=True)
    lines = [
        '"""FreeCAD macro generated by DesignForge MCP — do not edit by hand.',
        "",
        f"Model: {model_name} ({shape}, dimensions in mm)",
        "Run with:  freecadcmd <this-file>.py",
        "Override the output path with the DESIGNFORGE_OUTPUT environment variable.",
        '"""',
        "",
        "import json",
        "import os",
        "",
        "import FreeCAD as App",
        "import Part",
        "",
        f"SPEC = json.loads({spec_json!r})",
        f"OUTPUT_FILENAME = {output_filename!r}",
        "",
        "",
        "def main():",
        "    output_path = os.environ.get('DESIGNFORGE_OUTPUT') or os.path.join(",
        "        os.getcwd(), OUTPUT_FILENAME",
        "    )",
        f"    doc = App.newDocument({doc_name!r})",
        *("    " + line for line in build_lines),
        "    if not shape.isValid() or not shape.isClosed() or shape.Volume <= 0:",
        "        raise RuntimeError('FreeCAD produced an invalid or open solid')",
        f"    obj = doc.addObject('Part::Feature', {doc_name!r})",
        "    obj.Shape = shape",
        "    doc.recompute()",
        *("    " + line for line in export_lines),
        "    print(json.dumps({",
        "        'model_name': SPEC['model_name'],",
        "        'output_path': output_path,",
        "        'volume_mm3': shape.Volume,",
        "        'is_valid': shape.isValid(),",
        "        'is_closed': shape.isClosed(),",
        "    }))",
        "",
        "",
        "# freecadcmd does not run scripts as __main__, so call main() directly.",
        "main()",
        "",
    ]
    return "\n".join(lines)


def find_freecad_command() -> str | None:
    """Return the FreeCAD command-line binary, or None if not installed.

    ``DESIGNFORGE_FREECAD_CMD`` wins when set (full path to FreeCADCmd /
    freecadcmd); otherwise the usual command names are searched on PATH.
    """
    override = os.environ.get(FREECAD_ENV_VAR, "").strip()
    if override:
        return override if shutil.which(override) or Path(override).exists() else None
    for command in _FREECAD_COMMANDS:
        found = shutil.which(command)
        if found:
            return found
    return None


INSTALL_HINT = (
    "Install FreeCAD (https://www.freecad.org/downloads.php), make sure "
    "`freecadcmd` is on PATH (or set DESIGNFORGE_FREECAD_CMD to the full "
    "path of FreeCADCmd), then re-run. The generated macro also runs "
    "standalone: freecadcmd <macro>.py"
)


def run_bridge(
    model_name: str,
    dimensions: dict[str, float],
    shape: str = "box",
    holes: list[dict[str, float]] | None = None,
    format_name: str = "step",
    output_dir: str | Path = "exports",
    timeout_s: float = 120.0,
) -> dict[str, Any]:
    """Build the part with a real FreeCAD binary if one is installed.

    Always writes ``<model>_spec.json`` and ``<model>_freecad.py`` into
    ``output_dir``. Returns ``status: exported`` only after the binary
    exits 0 and the output file exists non-empty; ``freecad_not_found``
    when no binary is available, and ``freecad_failed`` with the captured
    output when the run fails.
    """
    fmt = _validate_format(format_name)
    spec = build_spec(model_name, dimensions, shape=shape, holes=holes)
    macro = generate_macro(spec, format_name=fmt)
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    spec_path = out_dir / f"{spec['model_name']}_spec.json"
    macro_path = out_dir / f"{spec['model_name']}_freecad.py"
    output_path = out_dir / f"{spec['model_name']}.{fmt}"
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    macro_path.write_text(macro, encoding="utf-8")

    base: dict[str, Any] = {
        "model_name": spec["model_name"],
        "format": fmt,
        "spec": spec,
        "spec_path": str(spec_path),
        "macro_path": str(macro_path),
        "output_path": str(output_path),
    }
    command = find_freecad_command()
    if command is None:
        return {
            **base,
            "status": "freecad_not_found",
            "freecad_available": False,
            "note": (
                "No FreeCAD binary found, so no geometry was built and no "
                f"{fmt.upper()} file was written. The spec and a runnable "
                "FreeCAD macro were written instead. " + INSTALL_HINT
            ),
        }
    env = {**os.environ, "DESIGNFORGE_OUTPUT": str(output_path.resolve())}
    try:
        completed = subprocess.run(
            [command, str(macro_path)],
            capture_output=True,
            text=True,
            timeout=timeout_s,
            env=env,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {
            **base,
            "status": "freecad_failed",
            "freecad_available": True,
            "freecad_command": command,
            "error": f"could not run FreeCAD: {exc}",
        }
    if completed.returncode != 0 or not output_path.exists() or output_path.stat().st_size == 0:
        return {
            **base,
            "status": "freecad_failed",
            "freecad_available": True,
            "freecad_command": command,
            "returncode": completed.returncode,
            "stdout_tail": completed.stdout[-2000:],
            "stderr_tail": completed.stderr[-2000:],
            "error": "FreeCAD ran but did not produce a non-empty output file",
        }
    return {
        **base,
        "status": "exported",
        "freecad_available": True,
        "freecad_command": command,
        "output_size_bytes": output_path.stat().st_size,
        "freecad_stdout_tail": completed.stdout[-2000:],
    }
