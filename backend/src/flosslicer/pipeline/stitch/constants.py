"""Physical stitch limits (mm). Every emitted stitch is clamped to these."""

from __future__ import annotations

MAX_STITCH_MM = 8.0  # longest single covering stitch (hand satin/long-and-short)
MIN_STITCH_MM = 0.8  # shortest worth taking

# Auto style selection thresholds.
SATIN_MAX_WIDTH_FACTOR = 6.0  # a shape narrower than ~6·w reads as a satin column
ELONGATION_RATIO = 3.0  # or one this elongated
