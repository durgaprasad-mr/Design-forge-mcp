"""FreeCAD bridge example: wall bracket with two mounting holes.

Writes the JSON spec and a runnable FreeCAD macro into ``exports/`` and,
when a FreeCAD command-line binary is installed, builds the part and
exports STEP. Without FreeCAD it says so and leaves the macro ready to
run elsewhere: ``freecadcmd exports/wall_bracket_freecad.py``.

Run from the repository root after ``pip install -e ./python``:
    python examples/freecad_bracket.py
"""

from design_forge.server import build_with_freecad


def main() -> None:
    result = build_with_freecad(
        model_name="wall_bracket",
        dimensions={"length": 120.0, "width": 80.0, "height": 10.0},  # mm
        shape="box",
        holes=[
            {"diameter": 6.0, "x": 15.0, "y": 15.0},
            {"diameter": 6.0, "x": 105.0, "y": 65.0},
        ],
        format_name="step",
        output_dir="exports",
    )
    spec = result["spec"]
    print(f"status        : {result['status']}")
    print(f"volume (mm^3) : {spec['derived']['volume_mm3']:.1f} (analytic)")
    print(f"spec          : {result['spec_path']}")
    print(f"macro         : {result['macro_path']}")
    if result["status"] == "exported":
        print(f"STEP file     : {result['output_path']} ({result['output_size_bytes']} bytes)")
    else:
        print(result.get("note") or result.get("error", ""))
        print(f"run it with   : freecadcmd {result['macro_path']}")


if __name__ == "__main__":
    main()
