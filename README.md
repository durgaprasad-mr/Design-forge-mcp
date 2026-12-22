# DesignForge MCP

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-111111?logo=python&logoColor=white)](python/pyproject.toml)
[![MCP server](https://img.shields.io/badge/MCP-stdio_server-111111)](python/design_forge/server.py)
[![Java 21](https://img.shields.io/badge/Java-21-111111?logo=openjdk&logoColor=white)](java/pom.xml)
[![Spring Boot](https://img.shields.io/badge/Spring_Boot-3.3-111111?logo=springboot&logoColor=white)](java/pom.xml)
[![CI](https://github.com/durgaprasad-mr/Design-forge-mcp/actions/workflows/python-ci.yml/badge.svg)](https://github.com/durgaprasad-mr/Design-forge-mcp/actions/workflows/python-ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-111111)](LICENSE)

DesignForge MCP is a small, two-part starter for CAD design workflows driven by an AI assistant. A Python [Model Context Protocol](https://modelcontextprotocol.io/) server exposes design tools an MCP client (such as Claude Desktop or another MCP host) can call, and an optional Java Spring Boot service tracks design tasks over REST.

![DesignForge MCP overview: an MCP client calls the Python server's tools, with an optional Java task API alongside](docs/assets/design-forge-overview.png)

**Scope:** four of the Python tools create and validate design *metadata* — session records, parametric model specifications, and export requests. `analyze_cantilever_beam` computes real numbers: closed-form Euler–Bernoulli stress, deflection, and safety factor for a rectangular cantilever, with warnings when the input leaves the range where that theory is valid. The two FreeCAD bridge tools turn a parametric spec (box/cylinder/sphere/cone, optional through-holes, millimetres) into a runnable FreeCAD macro plus JSON spec, and — when a FreeCAD binary is installed — build the solid and export STEP/STL/FCStd. FreeCAD is not bundled: without it the bridge reports `freecad_not_found` and claims no geometry file. This is a scaffold plus a beam calculator plus a primitive-parts FreeCAD bridge, not a finished CAD agent.

## Tools

The MCP server (`designforge`) exposes exactly seven tools:

| Tool | Arguments | What it returns |
| --- | --- | --- |
| `create_design_session` | `project_name`, `design_type` | A session record with a unique, slugified `session_id` |
| `generate_parametric_model` | `model_name`, `dimensions` (name → positive number) | A validated model specification, `status: ready_for_generation` |
| `inspect_model` | `model_name` | `status: metadata_only` with a warning — no components are invented without a CAD backend |
| `export_design` | `model_name`, `format_name` (`step`/`stl`/`obj`/`png`, default `step`) | An export *request* with the intended `output_path`; no file is written yet |
| `analyze_cantilever_beam` | `length_m`, `width_m`, `height_m`, `tip_load_n`, optional `material`, `include_self_weight` | Real closed-form results: peak bending/shear stress, tip deflection and slope, safety factor against yield, plus validity warnings |
| `export_freecad_macro` | `model_name`, `dimensions` (mm), optional `shape` (`box`/`cylinder`/`sphere`/`cone`), `holes`, `format_name` (`step`/`stl`/`fcstd`) | A validated JSON spec (analytic volume/bounding box) and a runnable FreeCAD macro; no geometry built yet |
| `build_with_freecad` | Same spec, plus optional relative `output_dir` | Writes spec + macro, runs a real FreeCAD binary if installed, and returns `exported` only with a non-empty STEP/STL/FCStd file; otherwise `freecad_not_found`/`freecad_failed` |

Invalid input (blank names, empty/non-positive/non-finite dimensions, unsupported formats, path separators in model names) is rejected with an error instead of being silently accepted.

## Quick start (Python MCP server)

Requires Python 3.10+.

```bash
git clone https://github.com/durgaprasad-mr/Design-forge-mcp.git
cd Design-forge-mcp/python
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -U pip
pip install -e .
python -m design_forge.server    # speaks MCP over stdin/stdout; Ctrl+C to stop
```

The server has no HTTP port and prints nothing useful on its own — it waits for an MCP client on stdin. That is expected. (The installed `designforge` command starts the same server.)

> Dependency note: the package pins `mcp>=1.0.0,<2.0.0`. The mcp 2.x SDK renamed `FastMCP` to `MCPServer`, so an uncapped install breaks the import; the cap stays until the server is migrated.

## Connect an MCP client

Point your MCP client at the virtual environment's Python so the package is importable. Replace `/absolute/path/to` with where you cloned the repo:

```json
{
  "mcpServers": {
    "designforge": {
      "command": "/absolute/path/to/Design-forge-mcp/python/.venv/bin/python",
      "args": ["-m", "design_forge.server"]
    }
  }
}
```

On Windows the command path ends in `.venv\Scripts\python.exe`. After restarting the client, the seven tools above should be listed under the `designforge` server.

## Optional: Java task API

Requires JDK 21 and Maven 3.6.3+. This service is independent of the MCP server — it stores design-task metadata in memory and exposes it over REST. It is not wired to the Python tools yet.

```bash
cd java
mvn clean package
java -jar target/designforge-java-0.1.0.jar   # http://localhost:8080
```

| Endpoint | Behaviour |
| --- | --- |
| `GET /api/design` | List all tasks |
| `POST /api/design` | Create a task (`id`, `projectName`, `designType` required; `status` defaults to `created`; duplicate `id` → `409`) |
| `GET /api/design/{id}` | Fetch one task, or `404` |

Tasks live in an in-memory map, so they are lost on restart. There is no database or authentication.

## How it works

![How DesignForge works: an MCP client talks over stdio to the Python MCP server and its seven tools — four metadata tools, cantilever beam analysis, and two FreeCAD bridge tools that export STEP, STL or FCStd when FreeCAD is installed; a separate REST client uses the Java Spring Boot API](docs/assets/how-it-works.svg)

The FreeCAD bridge lives in the Python layer (`python/design_forge/freecad_bridge.py`): it validates a parametric spec, generates a FreeCAD macro from it, and runs that macro through `freecadcmd` when FreeCAD is installed — see [docs/freecad-bridge.md](docs/freecad-bridge.md) for install steps and limits. The Java layer is a plain task registry a dashboard or orchestrator can poll.

## Repository layout

- `python/` — the MCP server package (`design_forge`), its `pyproject.toml`, and unit tests
- `java/` — the Spring Boot task API
- `examples/` — runnable examples: `cantilever_fem.py` (beam sizing) and `freecad_bracket.py` (FreeCAD bridge; writes spec + macro, builds STEP when FreeCAD is installed)
- `docs/` — installation, configuration, tools, execution, and examples guides
- `tests/` — repository-level regression tests
- `benchmarks/` — beam accuracy/throughput benchmark (also a CI gate)

## Beam analysis

`analyze_cantilever_beam` (`python/design_forge/beam.py`, no MCP dependency,
so it is usable as a plain library) superposes a tip point load and the
beam's own weight for a prismatic rectangular section:
`sigma = M / (b h^2 / 6)`, `delta = P L^3 / (3 E I) + q L^4 / (8 E I)` with
`I = b h^3 / 12`. Materials are typical presets (structural steel,
aluminium 6061-T6, Ti-6Al-4V, ABS) and every property can be overridden.
It warns instead of staying silent when length/height < 10 (shear
deformation matters), deflection exceeds L/10 (small-deflection theory
breaks), stress exceeds yield, or the safety factor drops below 1.5.

Example — 1 m steel cantilever, 50×100 mm section, 1 kN tip load,
self-weight included (`examples/cantilever_fem.py`):

```text
peak bending stress : 14.31 MPa
tip deflection      : 0.458 mm
safety factor (yield): 17.5
```

### Measured accuracy and speed

`benchmarks/beam_benchmark.py` recomputes stress and deflection through
the independent textbook shortcuts `sigma = 6PL/(b h^2)` and
`delta = 4PL^3/(E b h^3)` over a 432-case grid (4 lengths × 3 widths ×
3 heights × 3 loads × 4 materials, self-weight off so the shortcuts apply
exactly) and times full analyses. Measured 2026-12-21 on this repo's dev
machine (Python 3.12.3, Linux x86-64):

| Check | Result |
| --- | --- |
| Max relative error, stress vs `6PL/(b h^2)` | 2.4e-16 (floating-point noise) |
| Max relative error, deflection vs `4PL^3/(E b h^3)` | 3.1e-16 |
| Throughput, full analysis incl. validation | 120,000–230,000 analyses/sec across runs (median of 5×20,000 per run; varies with machine load) |

CI re-runs the benchmark and fails if either error rises above 1e-9.
These numbers verify the implementation against the same theory — they
say nothing about how well Euler–Bernoulli models a real part, which is
what the warnings and the limitations below are about.

## Tests

```bash
pip install -e ./python pytest
python -m pytest -q tests python/tests
```

42 tests: tool validation (including duplicate dimension names after
trimming, which used to silently overwrite), the FreeCAD bridge (spec
validation, generated macro executed against mocked FreeCAD modules,
`run_bridge` against a fake `freecadcmd`), beam results against
independently written formulas, scaling laws (deflection ∝ L³ and ∝ 1/h³),
self-weight superposition, material presets/overrides, and every warning
path. CI runs them on Python 3.10 and 3.12, plus syntax/undefined-name
checks, the benchmark accuracy gate, and the Java service's Maven tests
on JDK 21, on every push and pull request to `main`.

## Limitations

- FreeCAD bridge covers four primitives (box with optional through-holes, cylinder, sphere, cone) in millimetres only — no sketches, fillets, assemblies, or FEM. It was tested without FreeCAD installed (mocked FreeCAD modules + a fake `freecadcmd`); the first run against a real FreeCAD binary is the true end-to-end check, and failures come back as `freecad_failed` with FreeCAD's output. `inspect_model` still reports metadata only.
- Beam analysis is Euler–Bernoulli only: rectangular prismatic sections, static tip load plus self-weight. No fatigue, buckling, stress concentrations, dynamics, or non-rectangular sections — use FEM and a design code for anything load-bearing.
- Sessions and Java tasks are in-memory only; nothing persists across restarts.
- The Python server and Java API do not call each other.
- No authentication on the Java API — do not expose it beyond localhost as-is.
- Docker Compose files are provided for building both services, but the MCP server is a stdio process; running it in a container only makes sense with a client attached to its stdin/stdout.

## Documentation

- [Installation](docs/installation.md) · [Configuration](docs/configuration.md) · [Tools](docs/tools.md) · [FreeCAD bridge](docs/freecad-bridge.md) · [Execution model](docs/execution.md) · [Examples](docs/examples.md) · [Architecture](docs/architecture.md)

## Contributing

Issues and pull requests are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md). Valuable contributions right now: verifying the FreeCAD bridge against a real FreeCAD install, and extending it beyond primitives (sketches, fillets) with tests.

## License

[MIT](LICENSE)
