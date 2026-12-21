"""Beam analysis checked against independently written closed forms."""

import math
import unittest

from design_forge.beam import MATERIALS, analyze_cantilever
from design_forge.server import analyze_cantilever_beam, generate_parametric_model

# Reference case: 1 m steel cantilever, 50 x 100 mm section, 1 kN tip load.
REF = dict(length_m=1.0, width_m=0.05, height_m=0.10, tip_load_n=1000.0)


class ReferenceCaseTests(unittest.TestCase):
    def test_no_self_weight_matches_textbook_formulas(self):
        r = analyze_cantilever(**REF, include_self_weight=False)
        E, L, b, h, P = 200e9, 1.0, 0.05, 0.10, 1000.0
        inertia = b * h**3 / 12
        self.assertAlmostEqual(r["section"]["second_moment_of_area_m4"], inertia)
        # sigma = 6PL / (b h^2) is the textbook shortcut for M*c/I.
        self.assertAlmostEqual(
            r["results"]["max_bending_stress_pa"], 6 * P * L / (b * h**2), delta=1.0
        )
        self.assertAlmostEqual(r["results"]["max_bending_stress_mpa"], 12.0, places=9)
        self.assertAlmostEqual(
            r["results"]["tip_deflection_m"], P * L**3 / (3 * E * inertia), delta=1e-12
        )
        self.assertAlmostEqual(r["results"]["tip_deflection_mm"], 0.4, places=9)
        self.assertAlmostEqual(
            r["results"]["tip_slope_rad"], P * L**2 / (2 * E * inertia), delta=1e-12
        )
        self.assertAlmostEqual(r["results"]["max_shear_stress_pa"], 1.5 * P / (b * h))
        self.assertAlmostEqual(r["results"]["safety_factor_yield"], 250e6 / 12e6)
        self.assertEqual(r["warnings"], [])

    def test_self_weight_superposes_uniform_load_terms(self):
        plain = analyze_cantilever(**REF, include_self_weight=False)["results"]
        loaded = analyze_cantilever(**REF, include_self_weight=True)["results"]
        E, L, b, h = 200e9, 1.0, 0.05, 0.10
        inertia = b * h**3 / 12
        q = 7850.0 * 9.80665 * b * h
        self.assertAlmostEqual(
            loaded["tip_deflection_m"] - plain["tip_deflection_m"],
            q * L**4 / (8 * E * inertia),
            delta=1e-12,
        )
        self.assertAlmostEqual(
            loaded["max_bending_moment_n_m"] - plain["max_bending_moment_n_m"],
            q * L**2 / 2,
            delta=1e-9,
        )
        self.assertGreater(loaded["max_bending_stress_pa"], plain["max_bending_stress_pa"])

    def test_scaling_laws(self):
        base = analyze_cantilever(**REF, include_self_weight=False)["results"]
        longer = analyze_cantilever(
            **{**REF, "length_m": 2.0}, include_self_weight=False
        )["results"]
        # delta ~ L^3, stress ~ L
        self.assertAlmostEqual(longer["tip_deflection_m"], 8 * base["tip_deflection_m"])
        self.assertAlmostEqual(
            longer["max_bending_stress_pa"], 2 * base["max_bending_stress_pa"]
        )
        deeper = analyze_cantilever(
            **{**REF, "height_m": 0.20}, include_self_weight=False
        )["results"]
        # delta ~ 1/h^3, stress ~ 1/h^2
        self.assertAlmostEqual(deeper["tip_deflection_m"], base["tip_deflection_m"] / 8)
        self.assertAlmostEqual(
            deeper["max_bending_stress_pa"], base["max_bending_stress_pa"] / 4
        )


class MaterialTests(unittest.TestCase):
    def test_aluminium_deflects_more_than_steel_same_geometry(self):
        steel = analyze_cantilever(**REF, include_self_weight=False)["results"]
        alu = analyze_cantilever(
            **REF, material="aluminium_6061_t6", include_self_weight=False
        )["results"]
        ratio = MATERIALS["structural_steel"]["youngs_modulus_pa"] / MATERIALS[
            "aluminium_6061_t6"
        ]["youngs_modulus_pa"]
        self.assertAlmostEqual(
            alu["tip_deflection_m"], steel["tip_deflection_m"] * ratio, delta=1e-12
        )
        # Stress is geometry/load only: identical for both materials.
        self.assertAlmostEqual(
            alu["max_bending_stress_pa"], steel["max_bending_stress_pa"]
        )

    def test_material_name_is_forgiving_and_unknown_is_rejected(self):
        r = analyze_cantilever(**REF, material="Structural Steel")
        self.assertEqual(r["inputs"]["material"], "structural_steel")
        with self.assertRaises(ValueError):
            analyze_cantilever(**REF, material="unobtanium")

    def test_custom_material_requires_all_properties(self):
        with self.assertRaises(ValueError):
            analyze_cantilever(**REF, material="custom", youngs_modulus_pa=10e9)
        r = analyze_cantilever(
            **REF,
            material="custom",
            youngs_modulus_pa=10e9,
            yield_strength_pa=50e6,
            density_kg_m3=1000.0,
        )
        self.assertEqual(r["inputs"]["youngs_modulus_pa"], 10e9)

    def test_explicit_property_overrides_preset(self):
        r = analyze_cantilever(**REF, yield_strength_pa=500e6)
        self.assertEqual(r["inputs"]["yield_strength_pa"], 500e6)


class WarningAndValidationTests(unittest.TestCase):
    def test_short_deep_beam_warns_about_shear_deformation(self):
        r = analyze_cantilever(
            length_m=0.2, width_m=0.05, height_m=0.1, tip_load_n=100.0
        )
        self.assertTrue(any("shear deformation" in w for w in r["warnings"]))

    def test_overstressed_beam_warns_and_safety_factor_below_one(self):
        r = analyze_cantilever(**{**REF, "tip_load_n": 100_000.0})
        self.assertLess(r["results"]["safety_factor_yield"], 1.0)
        self.assertTrue(any("exceeds the yield" in w for w in r["warnings"]))

    def test_large_deflection_warns(self):
        r = analyze_cantilever(
            length_m=2.0,
            width_m=0.02,
            height_m=0.02,
            tip_load_n=500.0,
            material="abs_plastic",
        )
        self.assertTrue(any("small-deflection" in w for w in r["warnings"]))

    def test_invalid_inputs_are_rejected(self):
        for override in (
            {"length_m": 0},
            {"width_m": -0.05},
            {"height_m": math.inf},
            {"tip_load_n": math.nan},
            {"tip_load_n": True},
            {"length_m": "1"},
            {"include_self_weight": "yes"},
        ):
            with self.subTest(override=override):
                with self.assertRaises(ValueError):
                    analyze_cantilever(**{**REF, **override})

    def test_mcp_tool_wrapper_matches_library(self):
        self.assertEqual(
            analyze_cantilever_beam(**REF), analyze_cantilever(**REF)
        )


class ParametricModelRegressionTests(unittest.TestCase):
    def test_duplicate_dimension_names_after_trimming_are_rejected(self):
        with self.assertRaises(ValueError):
            generate_parametric_model("bracket", {" length": 10, "length": 20})

    def test_too_many_dimensions_are_rejected(self):
        with self.assertRaises(ValueError):
            generate_parametric_model(
                "bracket", {f"d{i}": 1.0 for i in range(65)}
            )


if __name__ == "__main__":
    unittest.main()
