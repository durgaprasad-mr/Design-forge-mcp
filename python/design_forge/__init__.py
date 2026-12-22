"""DesignForge MCP package."""

__all__ = ["create_design_session", "generate_parametric_model", "inspect_model", "export_design", "analyze_cantilever_beam", "export_freecad_macro", "build_with_freecad"]


def __getattr__(name: str):
    if name in __all__:
        from . import server
        return getattr(server, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
