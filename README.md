![DesignForge: cantilever beam, 1 kN tip load, 0.458 mm deflection](docs/assets/designforge-beam.svg)

**Describe a part. Get a file a CAD tool can open.**

DesignForge is the product; FreeCAD is only its export engine. An MCP
client calls DesignForge tools, DesignForge validates a parametric
spec in millimetres, and the bridge turns it into a FreeCAD macro —
then, when FreeCAD is installed, a real STEP / STL / FCStd file.
No FreeCAD, no fake success: the bridge returns `freecad_not_found`
and claims no geometry.

![DesignForge overview: MCP client, Python server, optional Java task API](docs/assets/design-forge-overview.png)

## Spec sheet

| | |
|---|---|
| Shapes | box (optional through-holes), cylinder, sphere, cone |
| Units | millimetres |
| Export | STEP, STL, FCStd via FreeCAD macro |
| Analysis | cantilever beam: stress, deflection, safety factor (closed-form Euler–Bernoulli) |
| Interface | MCP over stdio, 7 tools |
| Also in repo | optional Java Spring Boot task API (in-memory, localhost only) |

## Proof, with honest labels

| Check | Result | Label |
|---|---|---|
| Beam grid vs textbook shortcuts | 432 cases, relative error < 1e-9 or CI fails | Closed-form, not FEM |
| 1 m steel cantilever, 50×100 mm, 1 kN | σ 14.31 MPa · δ 0.458 mm · SF 17.5 | Worked example |
| Export without FreeCAD | `freecad_not_found`, no file claimed | No fake success |
| `inspect_model` | returns `metadata_only` | Metadata, not geometry |

The beam calculator warns when input leaves Euler–Bernoulli's valid
range instead of printing a confident number.

## Live testing

![How DesignForge works: MCP client to Python server, beam analysis, FreeCAD bridge export](docs/assets/how-it-works.svg)

## How a part flows

```mermaid
flowchart LR
    A[MCP client<br/>describe part] --> B[DesignForge<br/>validate spec, mm]
    B --> C[Beam analysis<br/>σ · δ · safety factor]
    B --> D[FreeCAD bridge<br/>macro + JSON spec]
    D -->|FreeCAD installed| E[STEP · STL · FCStd]
    D -->|not installed| F[freecad_not_found<br/>no geometry claimed]
```

## Quickstart

```bash
git clone https://github.com/durgaprasad-mr/Design-forge-mcp.git
cd Design-forge-mcp/python
python -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m design_forge.server   # MCP over stdio; waits for a client
```

Point your MCP client at `.venv/bin/python -m design_forge.server`.

<details>
<summary>Setup, tools, FreeCAD install</summary>

Full setup, tool arguments, and FreeCAD install steps:
[docs/](docs/) · [FreeCAD bridge](docs/freecad-bridge.md) ·
[tools](docs/tools.md) · [examples](docs/examples.md)

</details>

<details>
<summary>Honest limits</summary>

- Primitives only. No sketches, fillets, assemblies, or FEM.
- Beam math is Euler–Bernoulli: rectangular sections, static load.
  Anything load-bearing needs FEM and a design code.
- Four tools return validated metadata, not geometry.
- Sessions and Java tasks live in memory; restart loses them.
- The Java API has no auth. Do not expose it beyond localhost.
- Bridge export is verified only where a real FreeCAD binary runs;
  reports from real installs are the most useful contribution.

</details>

MIT. Run the bridge against a real FreeCAD install and report what
breaks, with a test.
