"""Determinism helpers (Constitution Principle V).

Pin thread counts so BLAS / OpenCV parallel-reduction order cannot perturb
byte-identical output. Call `pin_threads()` early in any run that must be
reproducible (the determinism and golden suites always do).
"""

from __future__ import annotations

import os

_THREAD_ENV = (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
)


def pin_threads(n: int = 1) -> None:
    """Force single-threaded numeric libs for reproducibility."""
    for var in _THREAD_ENV:
        os.environ.setdefault(var, str(n))
    try:
        import cv2  # type: ignore

        cv2.setNumThreads(0)
    except Exception:
        # OpenCV is a base dep, but stay resilient during partial installs.
        pass


def ml_disabled() -> bool:
    """True if ML is explicitly disabled via the environment."""
    return os.environ.get("FLOSSLICER_NO_ML", "") not in ("", "0", "false", "False")
