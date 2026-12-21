# Architecture

DesignForge MCP is two independent pieces with a planned third:

1. **Python MCP server** (`python/design_forge/server.py`) — a FastMCP stdio server exposing four validated design-workflow tools: session creation, parametric specification, metadata inspection, and export requests.
2. **Java task API** (`java/`) — a Spring Boot REST service storing design-task metadata in an in-memory map (`/api/design`).
3. **CAD bridge (planned, not present)** — a FreeCAD or similar runtime behind the Python tools that would turn specifications into geometry and export requests into files.

```text
MCP client ──stdio──▶ Python MCP server ──▶ validated metadata payloads
                              │
                              └─ (planned) CAD bridge ──▶ geometry / STEP / STL

REST client ──HTTP──▶ Java task API ──▶ in-memory task store
```

The Python and Java processes do not communicate today. The split is intentional: tool semantics and validation live in Python next to where a CAD bridge will sit, while task bookkeeping is a plain REST service a dashboard could poll.

Key honesty rule for contributors: a tool result must never claim geometry was generated, inspected, or exported unless a backend actually did it. Current statuses (`ready_for_generation`, `metadata_only`, `export_requested`) encode exactly how far each operation got.
