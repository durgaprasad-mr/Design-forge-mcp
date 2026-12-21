"""DesignForge MCP server.

Exposes four design-workflow tools over the Model Context Protocol (stdio).
The tools currently build and validate design *metadata* — session records,
parametric model specifications, and export requests. They do not drive a
CAD kernel: no geometry is generated, inspected, or written to disk until a
CAD backend (for example a FreeCAD bridge) is connected. Tool results say so
explicitly instead of claiming work that did not happen.
"""

from __future__ import annotations

import math
import re
import uuid
from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("designforge")

SUPPORTED_EXPORT_FORMATS = {"step", "stl", "obj", "png"}
_SAFE_MODEL_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


def _require_text(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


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
    cleaned: dict[str, float] = {}
    for key, value in dimensions.items():
        name = _require_text(key, "dimension name")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"dimension '{name}' must be a number")
        if not math.isfinite(value) or value <= 0:
            raise ValueError(f"dimension '{name}' must be a positive, finite number")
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
            "No CAD backend is connected, so no geometry was inspected. "
            "Connect a CAD runtime (for example FreeCAD) for real inspection."
        ],
    }


@mcp.tool()
def export_design(model_name: str, format_name: str = "step") -> dict[str, Any]:
    """Record an export request for a model (STEP, STL, OBJ, or PNG).

    No file is written until a CAD backend is connected; ``output_path`` is
    the intended destination, not an existing file.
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
        "note": "No file was written; a connected CAD backend performs the export.",
    }


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
