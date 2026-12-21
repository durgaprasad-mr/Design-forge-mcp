"""Verify and time the cantilever analysis. Run from the repo root:

    PYTHONPATH=python python benchmarks/beam_benchmark.py

Accuracy: the module computes stress as M / section_modulus and deflection
from I = b*h^3/12. This script recomputes both through the independent
textbook shortcuts sigma = 6PL/(b h^2) and delta = 4PL^3/(E b h^3) over a
grid of geometries, materials and loads (self-weight off, so the shortcuts
apply exactly), and reports the worst relative error. Anything above
floating-point noise (~1e-12) means a formula bug.

Speed: wall-clock throughput of full analyses (validation, warnings and
result dict included), median of repeated batches.
"""

from __future__ import annotations

import itertools
import json
import platform
import statistics
import sys
import time

from design_forge.beam import MATERIALS, analyze_cantilever


def accuracy() -> dict:
    worst_stress = worst_deflection = 0.0
    cases = 0
    for length, width, height, load, material in itertools.product(
        (0.1, 0.5, 1.0, 2.5),
        (0.01, 0.05, 0.2),
        (0.005, 0.05, 0.3),
        (1.0, 100.0, 10_000.0),
        MATERIALS,
    ):
        result = analyze_cantilever(
            length_m=length,
            width_m=width,
            height_m=height,
            tip_load_n=load,
            material=material,
            include_self_weight=False,
        )["results"]
        modulus = MATERIALS[material]["youngs_modulus_pa"]
        expected_stress = 6 * load * length / (width * height**2)
        expected_deflection = 4 * load * length**3 / (modulus * width * height**3)
        worst_stress = max(
            worst_stress,
            abs(result["max_bending_stress_pa"] - expected_stress) / expected_stress,
        )
        worst_deflection = max(
            worst_deflection,
            abs(result["tip_deflection_m"] - expected_deflection) / expected_deflection,
        )
        cases += 1
    return {
        "cases": cases,
        "max_relative_error_stress": worst_stress,
        "max_relative_error_deflection": worst_deflection,
    }


def throughput(batch: int = 20_000, repeats: int = 5) -> dict:
    kwargs = dict(length_m=1.0, width_m=0.05, height_m=0.1, tip_load_n=1000.0)
    analyze_cantilever(**kwargs)  # warm up
    rates = []
    for _ in range(repeats):
        start = time.perf_counter()
        for _ in range(batch):
            analyze_cantilever(**kwargs)
        rates.append(batch / (time.perf_counter() - start))
    return {
        "analyses_per_second_median": round(statistics.median(rates)),
        "batch": batch,
        "repeats": repeats,
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {
                "python": sys.version.split()[0],
                "platform": platform.platform(),
                "accuracy_vs_textbook_shortcuts": accuracy(),
                "throughput": throughput(),
            },
            indent=2,
        )
    )
