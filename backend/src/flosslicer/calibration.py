"""Thread-width calibration (Constitution Principle VI) — the "nozzle".

From finished extent (mm) + strand count we estimate the effective stitched line
width w (mm), then DERIVE the working resolution, fill density, minimum stitchable
feature, and preprocess blur scale from it. The tool never resolves detail finer
than a stitch. Every value here is an ESTIMATE the maker can recalibrate on a swatch.
"""

from __future__ import annotations

from .models.config import DerivedParams, SizeSpec, ThreadSpec

# DMC six-strand cotton, rough field estimates: ~0.4 mm for one strand, growing
# ~0.3 mm per added strand (=> ~0.7 @2, ~1.0 @3, ~1.9 @6).
_BASE_STRAND_MM = 0.4
_PER_STRAND_MM = 0.3

# Fill rows overlap slightly for coverage; a stitchable feature is ~2 widths wide.
_ROW_SPACING_FACTOR = 0.85
_MIN_FEATURE_WIDTHS = 2.0


def strand_width_mm(strands: int) -> float:
    """Effective stitched line width w (mm) for a strand count (an estimate)."""
    if strands < 1:
        raise ValueError("strands must be >= 1")
    return _BASE_STRAND_MM + _PER_STRAND_MM * (strands - 1)


def derive(size: SizeSpec, thread: ThreadSpec, oversample_k: float) -> DerivedParams:
    """Derive the working parameters for a run from thread width."""
    if oversample_k <= 0:
        raise ValueError("oversample_k must be > 0")

    w = strand_width_mm(thread.strands)
    px_per_mm = oversample_k / w

    width_mm, height_mm = size.extent_mm
    grid_w = max(1, round(width_mm * px_per_mm))
    grid_h = max(1, round(height_mm * px_per_mm))

    density = 1.0 / (_ROW_SPACING_FACTOR * w)
    min_feature = _MIN_FEATURE_WIDTHS * w
    min_region_area = min_feature * min_feature

    return DerivedParams(
        w_mm=w,
        px_per_mm=px_per_mm,
        grid_w=grid_w,
        grid_h=grid_h,
        density_per_mm=density,
        min_region_area_mm2=min_region_area,
        blur_scale_mm=w,
        is_estimate=True,
    )
