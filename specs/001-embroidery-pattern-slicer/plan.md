# Implementation Plan: Image-to-Embroidery Pattern Slicer

**Branch**: `001-embroidery-pattern-slicer` | **Date**: 2026-07-15 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `specs/001-embroidery-pattern-slicer/spec.md`

## Summary

Flosslicer is a UI-agnostic Python library — the product — that converts one image
into a reproducible satin-stitch embroidery plan through a fixed, ordered pipeline:
`(enrich) → preprocess → palette → segment → vectorize → direction → stitch →
order → export`. Each stage is a pure, typed function memoized on a hash of its
inputs plus the config fields it reads, so changing palette size N re-slices only
from `palette` down (instant color tuning) while changing thread or finished size
resizes the grid and re-slices from `preprocess` (an explicit heavier run). Thread
width is the "nozzle": from finished extent + strand count the `preprocess` stage
derives working resolution, fill density, and minimum stitchable feature, so the
tool never resolves detail finer than a stitch. A CLI drives the library; a thin
FastAPI service (sync draft slice + async full slice with progress) and a React/TS
UI are adapters that parse input, call the library, and render output. The optional
`enrich` stage (ML: subject matte, semantic labels, depth) is a pip extra behind
capability detection, freezes its output to disk as a cached artifact, and always
has a classical or manual fallback so the deterministic core runs on a CPU-only
mini-PC with no GPU and no model.

## Technical Context

**Language/Version**: Python 3.12 (library, CLI, API). TypeScript 5.x + React 18
(frontend).

**Primary Dependencies**:
- Deterministic core (base install): NumPy, SciPy, OpenCV-headless, scikit-image,
  scikit-learn, Shapely, Pillow, ReportLab (chart PDF), Typer (CLI).
- API: FastAPI, Uvicorn, Pydantic v2 (stage contracts + request/response schemas).
- Optional export (base, small): pyembroidery (PES/DST machine files).
- ML extra `ml` (never base): torch, transformers, safetensors, openvino.
- Frontend: Vite, React, TypeScript, Tailwind, Zustand, react-dropzone; canvas/SVG
  preview.

**Storage**: Local filesystem only. A content-addressed cache directory holds
per-stage memoized outputs and frozen enrich artifacts; a project file (JSON)
captures the image reference, `RunConfig`, per-region/per-cluster overrides, and the
seed. No database, no network services.

**Testing**: Backend — pytest, with hypothesis for property tests. Dedicated suites:
per-stage unit tests on tiny synthetic inputs, a determinism test (run twice →
byte-identical), a stitch-constraint property test, a golden regression on a few
reference photos, and a CPU-only / ML-off run of the whole classical pipeline (the
N150 tier) in CI. Frontend — Vitest + React Testing Library.

**Target Platform**: Local, single-user, offline. Three host tiers from one
codebase via runtime capability detection: (1) Apple Silicon macOS (MPS/Core ML/
MLX), (2) Linux + AMD ROCm GPU (RDNA3 / RX 7900 XTX, torch-ROCm), (3) low-power
CPU-only mini-PC (Intel N150; OpenVINO small models or ML disabled).

**Project Type**: Web application — Python backend library + CLI + thin FastAPI API,
plus a React/TypeScript frontend adapter (repo Option 2).

**Performance Goals**: Draft color re-slice (palette-down) refreshes the flat
quantized preview in ≈1 s on maker hardware. Full-quality slice may run async with
progress reporting. The classical full flow completes on the N150 tier without a
GPU or model.

**Constraints**: Deterministic and byte-for-byte reproducible given the same
(image, RunConfig, seed, frozen enrich artifacts). All physical quantities in
millimeters; pixels internal only. Every stitch within length/density limits; no
emitted region below `min_region_area`. No user-facing feature may hard-require a
GPU or a downloaded model. Contracts in one `models` module are frozen before
stages are implemented.

**Scale/Scope**: One image per project. Palette N ≈ 2–64. Typical finished extent
100–300 mm (hoop). Region counts from tens to low thousands; stitch counts up to
tens of thousands. Single maker, single machine.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

The project constitution defines 8 principles (v1.0.0). This plan is evaluated
against each; all gates PASS.

| # | Principle | How this plan satisfies it | Gate |
|---|-----------|----------------------------|------|
| I | Pipeline, Not Monolith | 9 stages as pure typed functions in `pipeline/`, each reading only earlier outputs; a `runner` composes them; a content-addressed `cache` memoizes each on `(inputs + config fields read)`. Every stage has isolation unit tests. | PASS |
| II | UI-Agnostic Core (Library + CLI First) | All logic in `flosslicer` library; `cli.py` exposes every stage and the full run; FastAPI `api/` and React frontend are thin adapters with zero algorithm logic. Feature is "done" only when runnable from the CLI. | PASS |
| III | Runs Anywhere, Scales With Hardware | `capabilities.py` detects tier at startup; base install (no torch) runs the full classical core on all three tiers; `enrich` is the only accelerated stage and is a pip extra with fallbacks. CI includes a CPU-only/ML-off run. | PASS |
| IV | ML Proposes, Math Disposes | `enrich` outputs (matte, labels, depth) are frozen to disk and hashed into the cache; the deterministic planner consumes artifacts, never a live model. | PASS |
| V | Deterministic and Reproducible | One integer `seed` on `RunConfig` drives all randomness (k-means init, stagger/jitter, Poisson-disk scatter, tie-breaks). Determinism test asserts byte-identical repeat runs; threading/BLAS pinned (see research). | PASS |
| VI | Physical Realizability Is a Hard Constraint | `calibration.py` derives working resolution, density, and `min_region_area` from thread width in `preprocess`; `segment` merges sub-min regions; `stitch` clamps every stitch to length/density limits; colors map to real DMC threads. mm tracked end to end. | PASS |
| VII | Correctness Is Visible and Testable | Golden regression on reference photos records distinct-thread count, region count, stitch count, and a preview diff; changes past tolerance fail until re-blessed. Estimates (thread width, match quality, buy amount) are labeled. | PASS |
| VIII | Interactive to Tune, Honest About Cost | Stage cache makes palette-down re-slice instant; the color hierarchy makes N cuts monotone. Draft vs full modes; thread/size changes flagged as heavier re-slices; long full runs go async with progress. | PASS |

**Result**: PASS (no violations). Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-embroidery-pattern-slicer/
├── plan.md              # This file (/speckit-plan command output)
├── spec.md              # Feature specification
├── research.md          # Phase 0 output (decisions + resolved sub-choices)
├── data-model.md        # Phase 1 output (frozen contracts + stage I/O)
├── quickstart.md        # Phase 1 output (runnable validation guide)
├── contracts/           # Phase 1 output
│   ├── pipeline-stages.md   # Stage function signatures + cache keys
│   ├── http-api.md          # FastAPI endpoint contracts
│   └── cli.md               # CLI command contracts
├── checklists/
│   └── requirements.md  # Spec quality checklist (from /speckit-specify)
└── tasks.md             # Phase 2 output (/speckit-tasks — NOT created here)
```

### Source Code (repository root)

```text
backend/
├── pyproject.toml                 # base deps; [project.optional-dependencies].ml = torch/transformers/safetensors/openvino
├── src/flosslicer/
│   ├── models/                    # FROZEN contracts (Pydantic v2) — the source of truth
│   │   ├── config.py              # RunConfig, SizeSpec, ThreadSpec, DerivedParams
│   │   ├── image.py               # SourceImage
│   │   ├── color.py               # ThreadColor, ThreadPalette, ColorHierarchy, PaletteCluster, PaletteResult
│   │   ├── geometry.py            # Region, DirectionField
│   │   ├── stitch.py              # FillStyle, Stitch, StitchPlan
│   │   ├── enrich.py              # EnrichArtifacts
│   │   └── export.py              # ExportArtifact
│   ├── calibration.py             # thread width w(mm) → px_per_mm, density, min_region_area, blur scale
│   ├── capabilities.py            # host-tier + device detection (hip/cuda → mps → openvino → cpu)
│   ├── cache.py                   # content-addressed stage memoization
│   ├── runner.py                  # composes stages + cache + per-stage timing + draft/full modes
│   ├── pipeline/
│   │   ├── preprocess.py          # stage 1: calibrate, resize, denoise, apply matte, → Lab
│   │   ├── palette.py             # stage 2: color hierarchy, cut@N, DMC snap, collisions, stats
│   │   ├── segment.py             # stage 3: connected components / SLIC, RAG merge, attach labels
│   │   ├── vectorize.py           # stage 4: marching squares → Shapely → simplify → veins
│   │   ├── direction.py           # stage 5: PCA (simple) / structure-tensor + Laplace (flow)
│   │   ├── stitch/                # stage 6: fill-style library (one generator per style)
│   │   │   ├── registry.py        # style selection (shape/size/label) + override
│   │   │   ├── satin.py long_and_short.py open_mesh.py seed_scatter.py french_knots.py stroke.py
│   │   ├── order.py               # stage 7: group by color, NN + 2-opt within color, record jumps
│   │   ├── export.py              # stage 8: chart PDF, legend/shopping list, StitchPlan JSON, PES/DST
│   │   └── enrich/                # stage 0 (OPTIONAL, capability-gated)
│   │       ├── registry.py        # model registry (safetensors) + variant-by-tier
│   │       ├── device.py          # device selection helper
│   │       ├── matte.py semantic.py depth.py
│   │       └── fallback.py        # no-op / manual-mask / geometry-default fallbacks
│   ├── palettes/
│   │   └── dmc.json               # thread catalog as DATA (code, name, sRGB/Lab)
│   ├── project.py                 # save/load project (JSON) + regenerate
│   ├── cli.py                     # Typer CLI (every stage + full run + export)
│   └── api/                       # thin FastAPI adapter
│       ├── app.py routes.py jobs.py schemas.py
└── tests/
    ├── unit/                      # per-stage on tiny synthetic inputs
    ├── integration/               # end-to-end classical slice
    ├── contract/                  # model/contract validation
    ├── determinism/               # run-twice byte-identical
    ├── property/                  # every stitch obeys constraints (hypothesis)
    ├── golden/                    # reference photos + blessed outputs + tolerances
    └── fixtures/                  # synthetic inputs, reference images, goldens

frontend/
├── package.json vite.config.ts tailwind.config.js tsconfig.json
├── src/
│   ├── api/                       # typed API client (types mirror backend contracts)
│   ├── store/                     # Zustand slice/config/preview state
│   ├── components/                # Uploader, SizeThreadControls, SliceButton,
│   │                              # ColorPanel (free-N + presets + distinct readout),
│   │                              # Preview (Flat / Palette / Simulation layers),
│   │                              # RegionInspector, ThreadLegend (downloads)
│   ├── pages/App.tsx
│   └── main.tsx
└── tests/                         # Vitest + React Testing Library
```

**Structure Decision**: Web-application layout. The `backend/src/flosslicer`
library is the product and single source of truth; `models/` holds the frozen
Pydantic v2 contracts, `pipeline/` holds one module per stage, and `cli.py` +
`api/` are adapters. The `frontend/` React app is a second adapter that only calls
the API and renders. This directly encodes Constitution Principles I (pipeline) and
II (UI-agnostic core).

## Complexity Tracking

> No constitution violations. No entries required.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| (none)    | —          | —                                    |
