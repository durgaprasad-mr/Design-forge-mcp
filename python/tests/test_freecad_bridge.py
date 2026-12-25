"""FreeCAD bridge tests.

FreeCAD is not installed in CI, so the generated macro is executed
against mocked ``FreeCAD`` / ``Part`` / ``MeshPart`` modules that record
every call, and ``run_bridge`` is exercised against a fake ``freecadcmd``
executable. That verifies the macro's logic and the bridge plumbing; it
does not verify FreeCAD's own geometry kernel (see docs/freecad-bridge.md).
"""

from __future__ import annotations

import json
import math
import os
import stat
import sys
import types
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from design_forge.freecad_bridge import (  # noqa: E402
    build_spec,
    find_freecad_command,
    generate_macro,
    run_bridge,
)
from design_forge.server import build_with_freecad, export_freecad_macro  # noqa: E402

BRACKET = {"length": 120.0, "width": 80.0, "height": 10.0}
HOLES = [
    {"diameter": 6.0, "x": 15.0, "y": 15.0},
    {"diameter": 6.0, "x": 105.0, "y": 65.0},
]


class FakeShape:
    def __init__(self, calls, kind, args, volume=1000.0):
        self.calls = calls
        self.kind = kind
        self.args = args
        self.Volume = volume

    def cut(self, other):
        self.calls.append(("cut", self.kind, other.kind, other.args))
        return FakeShape(self.calls, "cut", (), volume=self.Volume - 10.0)

    def isValid(self):  # noqa: N802 - FreeCAD API name
        return True

    def isClosed(self):  # noqa: N802 - FreeCAD API name
        return True

    def exportStep(self, path):  # noqa: N802 - FreeCAD API name
        self.calls.append(("exportStep", path))
        Path(path).write_text("ISO-10303-21; fake step\n", encoding="utf-8")


def fake_freecad_modules(calls):
    freecad = types.ModuleType("FreeCAD")
    part = types.ModuleType("Part")
    mesh_part = types.ModuleType("MeshPart")

    class Vector:
        def __init__(self, x, y, z):
            self.coords = (x, y, z)

    class FakeDoc:
        def addObject(self, type_name, name):  # noqa: N802 - FreeCAD API name
            calls.append(("addObject", type_name, name))
            return types.SimpleNamespace(Shape=None)

        def recompute(self):
            calls.append(("recompute",))

        def saveAs(self, path):  # noqa: N802 - FreeCAD API name
            calls.append(("saveAs", path))
            Path(path).write_bytes(b"fake fcstd")

    freecad.Vector = Vector
    freecad.newDocument = lambda name: (calls.append(("newDocument", name)), FakeDoc())[1]
    part.makeBox = lambda l, w, h: (calls.append(("makeBox", l, w, h)), FakeShape(calls, "box", (l, w, h)))[1]
    part.makeCylinder = lambda r, h, pos=None: (
        calls.append(("makeCylinder", r, h, pos.coords if pos else None)),
        FakeShape(calls, "cylinder", (r, h)),
    )[1]
    part.makeSphere = lambda r: (calls.append(("makeSphere", r)), FakeShape(calls, "sphere", (r,)))[1]
    part.makeCone = lambda r1, r2, h: (
        calls.append(("makeCone", r1, r2, h)),
        FakeShape(calls, "cone", (r1, r2, h)),
    )[1]

    class FakeMesh:
        def write(self, path):
            calls.append(("meshWrite", path))
            Path(path).write_text("solid fake\n", encoding="utf-8")

    mesh_part.meshFromShape = lambda shape, lin, ang, rel: (
        calls.append(("meshFromShape", shape.kind, lin, ang, rel)),
        FakeMesh(),
    )[1]
    return {"FreeCAD": freecad, "Part": part, "MeshPart": mesh_part}


def exec_macro(macro: str, output_path: Path):
    calls: list = []
    with mock.patch.dict(sys.modules, fake_freecad_modules(calls)):
        with mock.patch.dict(os.environ, {"DESIGNFORGE_OUTPUT": str(output_path)}):
            namespace = {"__name__": "generated_macro"}  # freecadcmd does not use __main__
            exec(compile(macro, "generated_macro.py", "exec"), namespace)
    return calls


class TestBuildSpec(unittest.TestCase):
    def test_box_with_holes_volume_and_bbox(self):
        spec = build_spec("wall_bracket", BRACKET, holes=HOLES)
        self.assertEqual(spec["schema"], "designforge.freecad-spec/1")
        self.assertEqual(spec["units"], "mm")
        expected = 120 * 80 * 10 - 2 * math.pi * 3**2 * 10
        self.assertAlmostEqual(spec["derived"]["volume_mm3"], expected)
        self.assertEqual(spec["derived"]["bounding_box_mm"], {"x": 120.0, "y": 80.0, "z": 10.0})
        json.dumps(spec)  # must stay JSON-serialisable

    def test_aliases_and_mm_suffix(self):
        spec = build_spec("pin", {"r_mm": 5, "length": 40}, shape="cylinder")
        self.assertEqual(spec["dimensions_mm"], {"radius": 5.0, "height": 40.0})
        self.assertAlmostEqual(spec["derived"]["volume_mm3"], math.pi * 25 * 40)

    def test_sphere_and_cone_volumes(self):
        sphere = build_spec("ball", {"radius": 10}, shape="sphere")
        self.assertAlmostEqual(sphere["derived"]["volume_mm3"], 4 / 3 * math.pi * 1000)
        cone = build_spec("nozzle", {"r1": 20, "r2": 5, "h": 30}, shape="cone")
        self.assertAlmostEqual(
            cone["derived"]["volume_mm3"], math.pi * 30 / 3 * (400 + 100 + 25)
        )

    def test_rejects_bad_input(self):
        bad = [
            lambda: build_spec("x", {"length": 10, "width": 10}),  # missing height
            lambda: build_spec("x", {**BRACKET, "radius": 3}),  # unknown dimension
            lambda: build_spec("x", {"length": -1, "width": 1, "height": 1}),
            lambda: build_spec("x", {"length": True, "width": 1, "height": 1}),
            lambda: build_spec("x", {"length": 20000, "width": 1, "height": 1}),  # unit cap
            lambda: build_spec("../evil", BRACKET),
            lambda: build_spec("x", BRACKET, shape="torus"),
            lambda: build_spec("x", {"radius": 5}, shape="sphere", holes=HOLES),
            lambda: build_spec("x", {"length": 10, "l": 10, "width": 1, "height": 1}),
        ]
        for make in bad:
            with self.assertRaises(ValueError):
                make()

    def test_hole_validation(self):
        with self.assertRaises(ValueError):  # hangs off the edge
            build_spec("x", BRACKET, holes=[{"diameter": 6, "x": 2, "y": 40}])
        with self.assertRaises(ValueError):  # overlapping holes
            build_spec(
                "x",
                BRACKET,
                holes=[
                    {"diameter": 10, "x": 50, "y": 40},
                    {"diameter": 10, "x": 55, "y": 40},
                ],
            )
        with self.assertRaises(ValueError):  # unknown hole key
            build_spec("x", BRACKET, holes=[{"diameter": 6, "x": 15, "y": 15, "depth": 3}])

    def test_warnings_for_thin_and_edge_holes(self):
        spec = build_spec(
            "shim",
            {"length": 100, "width": 50, "height": 0.2},
            holes=[{"diameter": 6, "x": 5, "y": 25}],
        )
        self.assertTrue(any("0.2 mm" in w for w in spec["warnings"]))
        self.assertTrue(any("nearest edge" in w for w in spec["warnings"]))


class TestGenerateMacro(unittest.TestCase):
    def test_macro_compiles_and_embeds_spec(self):
        macro = generate_macro(build_spec("wall_bracket", BRACKET, holes=HOLES))
        compile(macro, "macro.py", "exec")
        self.assertIn("Part.makeBox(120.0, 80.0, 10.0)", macro)
        self.assertIn("designforge.freecad-spec/1", macro)
        self.assertIn("freecadcmd", macro)

    def test_macro_runs_against_mocked_freecad_step(self):
        macro = generate_macro(build_spec("wall_bracket", BRACKET, holes=HOLES))
        with TemporaryDirectory() as tmp:
            out = Path(tmp) / "wall_bracket.step"
            calls = exec_macro(macro, out)
            self.assertTrue(out.exists() and out.stat().st_size > 0)
        self.assertIn(("makeBox", 120.0, 80.0, 10.0), calls)
        cylinders = [c for c in calls if c[0] == "makeCylinder"]
        self.assertEqual(
            cylinders,
            [
                ("makeCylinder", 3.0, 12.0, (15.0, 15.0, -1.0)),
                ("makeCylinder", 3.0, 12.0, (105.0, 65.0, -1.0)),
            ],
        )
        self.assertEqual(len([c for c in calls if c[0] == "cut"]), 2)
        self.assertIn(("exportStep", str(out)), calls)

    def test_macro_stl_and_fcstd_branches(self):
        spec = build_spec("pin", {"radius": 5, "height": 40}, shape="cylinder")
        with TemporaryDirectory() as tmp:
            stl = Path(tmp) / "pin.stl"
            calls = exec_macro(generate_macro(spec, format_name="stl"), stl)
            self.assertTrue(stl.exists())
            self.assertTrue(any(c[0] == "meshFromShape" for c in calls))
            fcstd = Path(tmp) / "pin.FCStd"
            calls = exec_macro(generate_macro(spec, format_name="fcstd"), fcstd)
            self.assertTrue(fcstd.exists())
            self.assertTrue(any(c[0] == "saveAs" for c in calls))

    def test_macro_rejects_bad_format_and_path(self):
        spec = build_spec("pin", {"radius": 5, "height": 40}, shape="cylinder")
        with self.assertRaises(ValueError):
            generate_macro(spec, format_name="obj")
        with self.assertRaises(ValueError):
            generate_macro(spec, output_filename="../pin.step")


def write_fake_freecadcmd(directory: Path, body: str) -> Path:
    script = directory / "freecadcmd"
    script.write_text(f"#!/usr/bin/env python3\n{body}\n", encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return script


class TestRunBridge(unittest.TestCase):
    def test_not_found_writes_macro_and_spec_only(self):
        with TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"DESIGNFORGE_FREECAD_CMD": "/nonexistent/freecadcmd"}):
                result = run_bridge("wall_bracket", BRACKET, holes=HOLES, output_dir=tmp)
            self.assertEqual(result["status"], "freecad_not_found")
            self.assertFalse(result["freecad_available"])
            self.assertTrue(Path(result["macro_path"]).exists())
            self.assertTrue(Path(result["spec_path"]).exists())
            self.assertFalse(Path(result["output_path"]).exists())
            self.assertIn("Install FreeCAD", result["note"])

    def test_exported_with_fake_freecadcmd(self):
        with TemporaryDirectory() as tmp:
            fake = write_fake_freecadcmd(
                Path(tmp),
                "import os, sys\n"
                "assert sys.argv[1].endswith('_freecad.py')\n"
                "open(os.environ['DESIGNFORGE_OUTPUT'], 'w').write('ISO-10303-21;')\n"
                "print('built ok')",
            )
            out_dir = Path(tmp) / "exports"
            with mock.patch.dict(os.environ, {"DESIGNFORGE_FREECAD_CMD": str(fake)}):
                result = run_bridge("wall_bracket", BRACKET, holes=HOLES, output_dir=out_dir)
            self.assertEqual(result["status"], "exported")
            self.assertGreater(result["output_size_bytes"], 0)
            self.assertTrue((out_dir / "wall_bracket.step").exists())

    def test_failed_run_is_reported_not_claimed(self):
        with TemporaryDirectory() as tmp:
            fake = write_fake_freecadcmd(Path(tmp), "import sys; sys.stderr.write('boom'); sys.exit(3)")
            with mock.patch.dict(os.environ, {"DESIGNFORGE_FREECAD_CMD": str(fake)}):
                result = run_bridge("pin", {"radius": 5, "height": 40}, shape="cylinder", output_dir=tmp)
            self.assertEqual(result["status"], "freecad_failed")
            self.assertEqual(result["returncode"], 3)
            self.assertIn("boom", result["stderr_tail"])

    def test_exit_zero_without_output_is_failure(self):
        with TemporaryDirectory() as tmp:
            fake = write_fake_freecadcmd(Path(tmp), "print('did nothing')")
            with mock.patch.dict(os.environ, {"DESIGNFORGE_FREECAD_CMD": str(fake)}):
                result = run_bridge("pin", {"radius": 5, "height": 40}, shape="cylinder", output_dir=tmp)
            self.assertEqual(result["status"], "freecad_failed")

    def test_find_command_env_override(self):
        with mock.patch.dict(os.environ, {"DESIGNFORGE_FREECAD_CMD": "/nonexistent/freecadcmd"}):
            self.assertIsNone(find_freecad_command())


class TestServerTools(unittest.TestCase):
    def test_export_freecad_macro_tool(self):
        result = export_freecad_macro("wall_bracket", BRACKET, holes=HOLES)
        self.assertEqual(result["status"], "macro_generated")
        self.assertEqual(result["macro_filename"], "wall_bracket_freecad.py")
        self.assertIn("Part.makeBox", result["macro"])
        self.assertEqual(result["spec"]["derived"]["bounding_box_mm"]["x"], 120.0)

    def test_build_with_freecad_rejects_escaping_output_dir(self):
        with self.assertRaises(ValueError):
            build_with_freecad("pin", {"radius": 5, "height": 40}, shape="cylinder", output_dir="../out")
        with self.assertRaises(ValueError):
            build_with_freecad("pin", {"radius": 5, "height": 40}, shape="cylinder", output_dir="/tmp/out")


if __name__ == "__main__":
    unittest.main()
