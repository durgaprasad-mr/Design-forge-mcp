"""Closed-form cantilever beam analysis (Euler-Bernoulli theory).

This is the one place in DesignForge that computes real engineering numbers
instead of recording metadata. A prismatic beam with a rectangular cross
section, fixed at one end, with a point load at the free tip and (optionally)
its own weight as a uniformly distributed load:

    I        = b * h^3 / 12                 second moment of area
    M_max    = P * L  (+ q * L^2 / 2)       peak bending moment, at the wall
    sigma    = M_max * (h / 2) / I          peak bending stress
    delta    = P * L^3 / (3 * E * I)        tip deflection from the tip load
               (+ q * L^4 / (8 * E * I))    ... plus self-weight
    theta    = P * L^2 / (2 * E * I)        tip slope from the tip load
               (+ q * L^3 / (6 * E * I))    ... plus self-weight
    tau_max  = 1.5 * V / (b * h)            peak shear stress (rect. section)

All inputs and outputs are SI (metres, newtons, pascals, kilograms).
The formulas assume linear elasticity, small deflections, and a slender
beam. When an input leaves that regime (short/deep beam, deflection larger
than L/10, stress above yield) the result carries an explicit warning
instead of silently returning a number the theory does not support.
It is a first-pass sizing check, not a substitute for FEM or a code check.
"""

from __future__ import annotations

import math
from typing import Any

GRAVITY_M_S2 = 9.80665

# Typical room-temperature values, for first-pass sizing only. Real design
# must use the datasheet for the actual alloy/temper/print settings; every
# value here can be overridden per call.
MATERIALS: dict[str, dict[str, float]] = {
    "structural_steel": {
        "youngs_modulus_pa": 200e9,
        "yield_strength_pa": 250e6,
        "density_kg_m3": 7850.0,
    },
    "aluminium_6061_t6": {
        "youngs_modulus_pa": 68.9e9,
        "yield_strength_pa": 276e6,
        "density_kg_m3": 2700.0,
    },
    "titanium_ti6al4v": {
        "youngs_modulus_pa": 113.8e9,
        "yield_strength_pa": 880e6,
        "density_kg_m3": 4430.0,
    },
    "abs_plastic": {
        "youngs_modulus_pa": 2.3e9,
        "yield_strength_pa": 40e6,
        "density_kg_m3": 1050.0,
    },
}


def _positive_finite(value: float, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} must be a number")
    value = float(value)
    if not math.isfinite(value) or value <= 0:
        raise ValueError(f"{field} must be a positive, finite number")
    return value


def analyze_cantilever(
    length_m: float,
    width_m: float,
    height_m: float,
    tip_load_n: float,
    material: str = "structural_steel",
    youngs_modulus_pa: float | None = None,
    yield_strength_pa: float | None = None,
    density_kg_m3: float | None = None,
    include_self_weight: bool = True,
) -> dict[str, Any]:
    """Analyse a tip-loaded cantilever with a rectangular cross section.

    ``height_m`` is the section dimension in the bending direction.
    ``material`` selects typical properties from :data:`MATERIALS`; any of
    ``youngs_modulus_pa`` / ``yield_strength_pa`` / ``density_kg_m3`` passed
    explicitly overrides the preset. Pass ``material="custom"`` together
    with all three properties for a material that is not listed.
    """
    length = _positive_finite(length_m, "length_m")
    width = _positive_finite(width_m, "width_m")
    height = _positive_finite(height_m, "height_m")
    load = _positive_finite(tip_load_n, "tip_load_n")
    if not isinstance(include_self_weight, bool):
        raise ValueError("include_self_weight must be a boolean")

    if not isinstance(material, str) or not material.strip():
        raise ValueError("material must be a non-empty string")
    material_key = material.strip().lower().replace(" ", "_").replace("-", "_")
    if material_key == "custom":
        if youngs_modulus_pa is None or yield_strength_pa is None or density_kg_m3 is None:
            raise ValueError(
                "material='custom' requires youngs_modulus_pa, "
                "yield_strength_pa and density_kg_m3"
            )
        props = {}
    elif material_key in MATERIALS:
        props = dict(MATERIALS[material_key])
    else:
        known = ", ".join(sorted(MATERIALS)) + ", custom"
        raise ValueError(f"unknown material '{material}'. Known materials: {known}")

    if youngs_modulus_pa is not None:
        props["youngs_modulus_pa"] = _positive_finite(youngs_modulus_pa, "youngs_modulus_pa")
    if yield_strength_pa is not None:
        props["yield_strength_pa"] = _positive_finite(yield_strength_pa, "yield_strength_pa")
    if density_kg_m3 is not None:
        props["density_kg_m3"] = _positive_finite(density_kg_m3, "density_kg_m3")

    modulus = props["youngs_modulus_pa"]
    yield_strength = props["yield_strength_pa"]
    density = props["density_kg_m3"]

    area = width * height
    inertia = width * height**3 / 12.0
    section_modulus = width * height**2 / 6.0
    mass = density * area * length

    # Self-weight as a uniformly distributed load q (N/m), superposed with
    # the tip point load. Superposition is valid while the response stays
    # linear elastic, which the warnings below police.
    q = density * GRAVITY_M_S2 * area if include_self_weight else 0.0
    shear_force = load + q * length
    max_moment = load * length + q * length**2 / 2.0
    max_stress = max_moment / section_modulus
    tip_deflection = (
        load * length**3 / (3.0 * modulus * inertia)
        + q * length**4 / (8.0 * modulus * inertia)
    )
    tip_slope = (
        load * length**2 / (2.0 * modulus * inertia)
        + q * length**3 / (6.0 * modulus * inertia)
    )
    max_shear_stress = 1.5 * shear_force / area
    safety_factor = yield_strength / max_stress

    warnings: list[str] = []
    slenderness = length / height
    if slenderness < 10:
        warnings.append(
            f"length/height is {slenderness:.1f} (< 10): shear deformation "
            "is no longer negligible, so Euler-Bernoulli underestimates "
            "deflection. Use Timoshenko beam theory or FEM for this geometry."
        )
    if tip_deflection > length / 10:
        warnings.append(
            f"tip deflection is {tip_deflection / length:.1%} of the length "
            "(> 10%): small-deflection theory no longer applies and the "
            "linear result overestimates stiffness."
        )
    if max_stress > yield_strength:
        warnings.append(
            f"peak bending stress {max_stress / 1e6:.1f} MPa exceeds the "
            f"yield strength {yield_strength / 1e6:.1f} MPa: the beam would "
            "take a permanent set. Increase the section or reduce the load."
        )
    elif safety_factor < 1.5:
        warnings.append(
            f"safety factor against yield is only {safety_factor:.2f} "
            "(< 1.5): little margin for load or material uncertainty."
        )

    return {
        "method": "Euler-Bernoulli closed-form, rectangular section, "
        "tip point load" + (" + self-weight" if include_self_weight else ""),
        "inputs": {
            "length_m": length,
            "width_m": width,
            "height_m": height,
            "tip_load_n": load,
            "material": material_key,
            "youngs_modulus_pa": modulus,
            "yield_strength_pa": yield_strength,
            "density_kg_m3": density,
            "include_self_weight": include_self_weight,
        },
        "section": {
            "area_m2": area,
            "second_moment_of_area_m4": inertia,
            "section_modulus_m3": section_modulus,
            "mass_kg": mass,
        },
        "results": {
            "max_bending_moment_n_m": max_moment,
            "max_bending_stress_pa": max_stress,
            "max_bending_stress_mpa": max_stress / 1e6,
            "max_shear_stress_pa": max_shear_stress,
            "tip_deflection_m": tip_deflection,
            "tip_deflection_mm": tip_deflection * 1000.0,
            "tip_slope_rad": tip_slope,
            "safety_factor_yield": safety_factor,
            "self_weight_n": density * GRAVITY_M_S2 * area * length,
        },
        "warnings": warnings,
        "assumptions": [
            "Prismatic rectangular section, perfectly fixed at the wall.",
            "Linear elastic, isotropic material; small deflections.",
            "Static load only: no fatigue, buckling, stress concentration, "
            "or dynamic amplification.",
            "Material values are typical presets unless overridden; verify "
            "against the actual datasheet before building anything.",
        ],
    }
