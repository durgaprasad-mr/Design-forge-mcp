"""DesignForge MCP server.

Exposes seven design-workflow tools over the Model Context Protocol (stdio).
Four build and validate design *metadata* — session records, parametric
model specifications, and export requests; ``analyze_cantilever_beam``
computes real closed-form beam mechanics (see :mod:`design_forge.beam`);
and the two FreeCAD bridge tools (see :mod:`design_forge.freecad_bridge`)
turn a parametric spec into a runnable FreeCAD macro, and run it through
a real FreeCAD binary when one is installed. Tool results say exactly how
far each operation got instead of claiming work that did not happen.
"""

from __future__ import annotations

import math
import re
import uuid
from typing import Any

from mcp.server.fastmcp import FastMCP

from .beam import analyze_cantilever
from .freecad_bridge import build_spec, find_freecad_command, generate_macro, run_bridge

mcp = FastMCP("designforge")

SUPPORTED_EXPORT_FORMATS = {"step", "stl", "obj", "png"}
_SAFE_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


MAX_NAME_LENGTH = 128
MAX_DIMENSIONS = 64


def _require_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    value = value.strip()
    if len(value) > MAX_NAME_LENGTH:
        raise ValueError(f"{field} must be at most {MAX_NAME_LENGTH} characters")
    return value


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "project"


@mcp.tool()
def create_design_session(project_name: str, design_type: str) -> dict[str, Any]:
    """Create a new design session entry for a CAD project."""
    project_name = _require_text(project_name, "project_name")
    design_type = _require_text(design_type, "design_type")
    return {
        "project_name": project_name,
        "design_type": design_type,
        "session_id": f"design-{_slugify(project_name)}-{uuid.uuid4().hex[:8]}",
        "status": "created",
    }


@mcp.tool()
def generate_parametric_model(model_name: str, dimensions: dict[str, float]) -> dict[str, Any]:
    """Create a validated parametric model specification for downstream CAD tooling.

    This records the specification only; it does not generate geometry.
    """
    model_name = _require_text(model_name, "model_name")
    if not isinstance(dimensions, dict) or not dimensions:
        raise ValueError("dimensions must be a non-empty object of name -> value")
    if len(dimensions) > MAX_DIMENSIONS:
        raise ValueError(f"dimensions may contain at most {MAX_DIMENSIONS} entries")
    cleaned: dict[str, float] = {}
    for key, value in dimensions.items():
        name = _require_text(key, "dimension name")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"dimension '{name}' must be a number")
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"dimension '{name}' must be a positive, finite number")
        if name in cleaned:
            # {" length": 1, "length": 2} would otherwise silently keep
            # only the second value and record a wrong specification.
            raise ValueError(f"duplicate dimension name after trimming: '{name}'")
        cleaned[name] = float(value)
    return {
        "model_name": model_name,
        "dimensions": cleaned,
        "status": "ready_for_generation",
        "summary": (
            f"Specification for '{model_name}' recorded with "
            f"{len(cleaned)} parameter(s); no geometry generated yet"
        ),
    }


@mcp.tool()
def inspect_model(model_name: str) -> dict[str, Any]:
    """Report what is known about a model.

    Without a connected CAD backend there is no geometry to inspect, so this
    returns no invented components and says so in ``warnings``.
    """
    model_name = _require_text(model_name, "model_name")
    return {
        "model_name": model_name,
        "status": "metadata_only",
        "components": [],
        "warnings": [
            "inspect_model has no geometry store to read, so nothing was "
            "inspected. Use export_freecad_macro / build_with_freecad to "
            "build a part from a parametric spec."
        ],
    }


@mcp.tool()
def export_design(model_name: str, format_name: str = "step") -> dict[str, Any]:
    """Record an export request for a model (STEP, STL, OBJ, or PNG).

    No file is written by this tool; ``output_path`` is the intended
    destination. Use ``build_with_freecad`` to actually build and export
    a parametric part (box/cylinder/sphere/cone, dimensions in mm).
    """
    model_name = _require_text(model_name, "model_name")
    if not _SAFE_MODEL_NAME.match(model_name) or ".." in model_name:
        raise ValueError(
            "model_name may only contain letters, digits, '.', '_' and '-', "
            "and must not contain path separators"
        )
    fmt = _require_text(format_name, "format_name").lower()
    if fmt not in SUPPORTED_EXPORT_FORMATS:
        supported = ", ".join(sorted(SUPPORTED_EXPORT_FORMATS))
        raise ValueError(f"Unsupported export format: {format_name}. Supported: {supported}")
    return {
        "model_name": model_name,
        "format": fmt,
        "output_path": f"exports/{model_name}.{fmt}",
        "status": "export_requested",
        "note": "No file was written; use build_with_freecad to build and export the part.",
    }


@mcp.tool()
def analyze_cantilever_beam(
    length_m: float,
    width_m: float,
    height_m: float,
    tip_load_n: float,
    material: str = "structural_steel",
    include_self_weight: bool = True,
) -> dict[str, Any]:
    """Real beam sizing check: stress, tip deflection, safety factor.

    Closed-form Euler-Bernoulli analysis of a rectangular cantilever with a
    tip point load (SI units). ``height_m`` is the section depth in the
    bending direction. Materials: structural_steel, aluminium_6061_t6,
    titanium_ti6al4v, abs_plastic (typical preset properties). The result
    includes warnings when the geometry or stress leaves the range where
    the theory is valid.
    """
    return analyze_cantilever(
        length_m=length_m,
        width_m=width_m,
        height_m=height_m,
        tip_load_n=tip_load_n,
        material=material,
        include_self_weight=include_self_weight,
    )

@mcp.tool()
def export_freecad_macro(
    model_name: str,
    dimensions: dict[str, float],
    shape: str = "box",
    holes: list[dict[str, float]] | None = None,
    format_name: str = "step",
) -> dict[str, Any]:
    """Generate a runnable FreeCAD macro + JSON spec from a parametric design.

    Dimensions are millimetres. ``shape`` is box (length/width/height,
    optional vertical through-``holes`` as {"diameter", "x", "y"} from the
    corner), cylinder (radius/height), sphere (radius) or cone
    (radius1/radius2/height). The returned macro builds the solid in
    FreeCAD, checks it is valid and closed, and exports STEP/STL/FCStd;
    run it with ``freecadcmd <macro>.py``. No geometry is built by this
    tool itself — use ``build_with_freecad`` for that.
    """
    spec = build_spec(model_name, dimensions, shape=shape, holes=holes)
    macro = generate_macro(spec, format_name=format_name)
    fmt = format_name.strip().lower()
    return {
        "model_name": spec["model_name"],
        "status": "macro_generated",
        "format": fmt,
        "spec": spec,
        "macro_filename": f"{spec['model_name']}_freecad.py",
        "macro": macro,
        "run_command": f"freecadcmd {spec['model_name']}_freecad.py",
        "freecad_available": find_freecad_command() is not None,
        "note": (
            "Macro and spec generated; no geometry was built yet. Run the "
            "macro with FreeCAD, or call build_with_freecad to do it here."
        ),
    }


@mcp.tool()
def build_with_freecad(
    model_name: str,
    dimensions: dict[str, float],
    shape: str = "box",
    holes: list[dict[str, float]] | None = None,
    format_name: str = "step",
    output_dir: str = "exports",
) -> dict[str, Any]:
    """Build a parametric part with a real FreeCAD binary and export it.

    Same spec as ``export_freecad_macro`` (millimetres). Writes the spec
    JSON, the FreeCAD macro and — only when a FreeCAD command-line binary
    is installed (``freecadcmd`` on PATH or ``DESIGNFORGE_FREECAD_CMD``) —
    the exported STEP/STL/FCStd file under ``output_dir`` (a relative
    path). Without FreeCAD the status is ``freecad_not_found`` and no
    geometry file is claimed.
    """
    if not isinstance(output_dir, str) or not output_dir.strip():
        raise ValueError("output_dir must be a non-empty relative path")
    output_dir = output_dir.strip()
    if output_dir.startswith(("/", "~")) or ".." in output_dir.split("/"):
        raise ValueError("output_dir must be a relative path without '..'")
    return run_bridge(
        model_name,
        dimensions,
        shape=shape,
        holes=holes,
        format_name=format_name,
        output_dir=output_dir,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
