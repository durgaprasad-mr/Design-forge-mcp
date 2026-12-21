import math
import unittest

from design_forge.server import (
    create_design_session,
    export_design,
    generate_parametric_model,
    inspect_model,
)


class CreateDesignSessionTests(unittest.TestCase):
    def test_session_id_is_slugified_and_unique(self):
        first = create_design_session("Pump Mount!", "mechanical")
        second = create_design_session("Pump Mount!", "mechanical")
        self.assertTrue(first["session_id"].startswith("design-pump-mount-"))
        self.assertNotEqual(first["session_id"], second["session_id"])
        self.assertEqual(first["status"], "created")

    def test_blank_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            create_design_session("", "mechanical")
        with self.assertRaises(ValueError):
            create_design_session("pump", "  ")


class GenerateParametricModelTests(unittest.TestCase):
    def test_valid_dimensions_are_recorded_as_floats(self):
        result = generate_parametric_model("bracket", {"length": 120, "width": 80.5})
        self.assertEqual(result["dimensions"], {"length": 120.0, "width": 80.5})
        self.assertEqual(result["status"], "ready_for_generation")

    def test_invalid_dimensions_are_rejected(self):
        for dimensions in (
            {},
            {"length": 0},
            {"length": -5},
            {"length": math.inf},
            {"length": math.nan},
            {"length": "120"},
            {"length": True},
            {"": 10},
        ):
            with self.subTest(dimensions=dimensions):
                with self.assertRaises(ValueError):
                    generate_parametric_model("bracket", dimensions)


class InspectModelTests(unittest.TestCase):
    def test_no_invented_components_without_cad_backend(self):
        result = inspect_model("bracket")
        self.assertEqual(result["components"], [])
        self.assertEqual(result["status"], "metadata_only")
        self.assertTrue(result["warnings"])


class ExportDesignTests(unittest.TestCase):
    def test_export_request_is_not_claimed_as_written(self):
        result = export_design("bracket", "STEP")
        self.assertEqual(result["status"], "export_requested")
        self.assertEqual(result["format"], "step")
        self.assertEqual(result["output_path"], "exports/bracket.step")

    def test_unsupported_format_is_rejected(self):
        with self.assertRaises(ValueError):
            export_design("bracket", "dwg")

    def test_path_traversal_model_names_are_rejected(self):
        for name in ("../secret", "a/b", "..\\secret", "/abs/path"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    export_design(name, "stl")


if __name__ == "__main__":
    unittest.main()
