# flosslicer — agent context

Turns one image into a reproducible **satin-stitch embroidery pattern** — a "slicer
for hand embroidery." Personal, single-user, local, offline. See the constitution at
`.specify/memory/constitution.md` (8 principles) and the active feature under
`specs/001-embroidery-pattern-slicer/`.

## Architecture (non-negotiable)

- **Library is the product.** All logic lives in the Python package
  `backend/src/flosslicer`. The CLI, FastAPI API, and React UI are thin adapters — no
  algorithm logic outside the library. If it can't run from the CLI, it isn't done.
- **Pipeline of pure, typed, memoized stages**:
  `(enrich) → preprocess → palette → segment → vectorize → direction → stitch →
  order → export`. Each stage reads only earlier outputs and is testable in isolation.
- **Contracts first.** Freeze the Pydantic v2 models in `flosslicer/models/` before
  implementing stages. They are the source of truth.
- **Thread width is the nozzle.** `preprocess` derives working resolution, density,
  and min stitchable feature from finished size + strand count. mm end to end; pixels
  internal.
- **Deterministic.** One integer `seed` on `RunConfig` drives ALL randomness →
  byte-identical plans. Stage cache keyed on `(inputs + config fields read)`; changing
  N re-slices palette-down, changing size/thread re-slices from preprocess.
- **ML is an optional extra**, never base. `enrich` freezes model output to disk as a
  cached artifact; every assist has a classical/manual fallback. The classical core
  runs on a CPU-only mini-PC with no torch and no model.

## Stack

- Backend: Python 3.12 — NumPy, SciPy, OpenCV-headless, scikit-image, scikit-learn,
  Shapely, Pillow, ReportLab (chart PDF), Typer (CLI); FastAPI + Uvicorn + Pydantic v2.
  Optional export: pyembroidery. ML extra `ml`: torch, transformers, safetensors,
  openvino.
- Frontend: Vite + React + TypeScript + Tailwind + Zustand + react-dropzone;
  canvas/SVG preview.
- Tests: pytest (+ hypothesis); suites for per-stage, determinism, stitch-constraint
  property, golden regression, and a CPU-only/ML-off full run.

## Common commands

```bash
pip install -e "backend[dev]"            # base (no torch)
pip install -e "backend[ml]"             # + ML enrich
flosslicer slice IMG --width 150 --height 150 --strands 2 --colors 12 --full --out out/
flosslicer palette IMG --width 150 --height 150 --strands 2 --colors 8   # fast color path
flosslicer capabilities                  # detected tier/device
pytest backend/tests/determinism         # run-twice byte-identical
uvicorn flosslicer.api.app:app --reload  # API
cd frontend && npm run dev               # UI
```

## Device selection

`hip/cuda → mps → openvino(cpu/igpu) → cpu`. torch-ROCm on Linux (not ONNX ROCm EP).
Small model variants (SegFormer-B0, SAM2-tiny, BiRefNet-lite, Depth-Anything-V2-small)
on the weak tier, or ML disabled entirely.
