# DesignForge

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

The beam calculator is checked, not vibes: a 432-case grid against
the textbook shortcuts `sigma = 6PL/(b h^2)` and
`delta = 4PL^3/(E b h^3)` agrees to floating-point noise, and CI
fails if relative error exceeds 1e-9. It warns when the input leaves
the theory's valid range instead of printing a confident number.

Example — 1 m steel cantilever, 50×100 mm, 1 kN tip load:

```text
peak bending stress : 14.31 MPa
tip deflection      : 0.458 mm
safety factor (yield): 17.5
```

## Live testing

![How DesignForge works: MCP client to Python server, beam analysis, FreeCAD bridge export](docs/assets/how-it-works.svg)

## Run it

```bash
git clone https://github.com/durgaprasad-mr/Design-forge-mcp.git
cd Design-forge-mcp/python
python -m venv .venv && .venv/bin/pip install -e .
.venv/bin/python -m design_forge.server   # MCP over stdio; waits for a client
```

Point your MCP client at `.venv/bin/python -m design_forge.server`.
Full setup, tool arguments, and FreeCAD install steps:
[docs/](docs/) · [FreeCAD bridge](docs/freecad-bridge.md)

## Honest limits

- Primitives only. No sketches, fillets, assemblies, or FEM.
- Beam math is Euler–Bernoulli: rectangular sections, static load.
  Anything load-bearing needs FEM and a design code.
- Four tools return validated metadata, not geometry —
  `inspect_model` says `metadata_only` rather than inventing parts.
- Sessions and Java tasks live in memory; restart loses them.
- The Java API has no auth. Do not expose it beyond localhost.

MIT. The most useful contribution right now: run the bridge against
a real FreeCAD install and report what breaks, with a test.
