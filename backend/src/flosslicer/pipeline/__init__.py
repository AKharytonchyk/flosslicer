"""Pipeline stages, one module per stage.

Implemented MVP-first: preprocess + palette (US1), then segment/vectorize/direction/
stitch/order/export (US3/US4). The optional `enrich` subpackage is capability-gated.
"""

from __future__ import annotations
