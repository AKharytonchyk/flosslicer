# flosslicer (backend)

The `flosslicer` Python library is the product. The CLI (`flosslicer …`) and the FastAPI
app (`flosslicer.api.app:app`) are thin adapters over it.

- `flosslicer/models/` — frozen Pydantic v2 contracts (the source of truth).
- `flosslicer/calibration.py` — thread-width → derived working params.
- `flosslicer/cache.py` — content-addressed stage memoization.
- `flosslicer/capabilities.py` — host-tier + device detection.
- `flosslicer/rng.py` — the single-seed RNG factory.
- `flosslicer/runner.py` — composes stages with the cache + timing + draft/full.
- `flosslicer/pipeline/` — one module per stage (implemented MVP-first).
- `flosslicer/palettes/` — thread catalogs as DATA (`dmc.json`) + loader.
- `flosslicer/cli.py`, `flosslicer/api/` — adapters.

```bash
pip install -e ".[dev]"
pytest
```
