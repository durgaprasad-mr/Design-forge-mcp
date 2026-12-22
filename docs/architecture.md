# Architecture

DesignForge MCP is three pieces:

1. **Python MCP server** (`python/design_forge/server.py`) — a FastMCP stdio server exposing seven tools: four validated metadata tools (session creation, parametric specification, metadata inspection, export requests), closed-form beam analysis, and the two FreeCAD bridge tools.
2. **Java task API** (`java/`) — a Spring Boot REST service storing design-task metadata in an in-memory map (`/api/design`).
3. **FreeCAD bridge** (`python/design_forge/freecad_bridge.py`) — validates a parametric spec (box/cylinder/sphere/cone, optional box through-holes, millimetres), generates a self-contained FreeCAD macro, and runs it through an installed `freecadcmd` binary to export STEP/STL/FCStd. Without FreeCAD it returns the macro and `freecad_not_found`. See [freecad-bridge.md](freecad-bridge.md).

```text
MCP client ──stdio──▶ Python MCP server ──▶ validated metadata payloads
                              │
                              └─ FreeCAD bridge ──▶ macro + spec ──▶ freecadcmd ──▶ STEP / STL / FCStd

REST client ──HTTP──▶ Java task API ──▶ in-memory task store
```

The Python and Java processes do not communicate today. The split is intentional: tool semantics, validation and the CAD bridge live in Python, while task bookkeeping is a plain REST service a dashboard could poll.

Key rule for contributors: a tool result must never claim geometry was generated, inspected, or exported unless a backend actually did it. Current statuses (`ready_for_generation`, `metadata_only`, `export_requested`, `macro_generated`, `freecad_not_found`, `freecad_failed`, `exported`) encode exactly how far each operation got; `exported` requires the FreeCAD binary to exit 0 and the output file to exist non-empty.
