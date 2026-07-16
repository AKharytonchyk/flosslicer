# ✦ flosslicer

[![CI](https://github.com/AKharytonchyk/flosslicer/actions/workflows/ci.yml/badge.svg)](https://github.com/AKharytonchyk/flosslicer/actions/workflows/ci.yml)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache_2.0-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React 18](https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=white)
![TypeScript 5](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript&logoColor=white)
![lint: ruff](https://img.shields.io/badge/lint-ruff-261230?logo=ruff&logoColor=D7FF64)

![вышивка гладью](https://img.shields.io/badge/%D0%B2%D1%8B%D1%88%D0%B8%D0%B2%D0%BA%D0%B0-%D0%B3%D0%BB%D0%B0%D0%B4%D1%8C%D1%8E-e11d48)
![stitches placed by hand: 0](https://img.shields.io/badge/stitches_placed_by_hand-0-2ea44f)
![ML proposes, math disposes](https://img.shields.io/badge/ML_proposes-math_disposes-8b5cf6)
![plans: byte-identical](https://img.shields.io/badge/plans-byte--identical-2ea44f)
![background: left as fabric](https://img.shields.io/badge/background-left_as_fabric-lightgrey)
![UI: EN | RU](https://img.shields.io/badge/UI-EN_%7C_RU-blue)
![threads: DMC](https://img.shields.io/badge/threads-DMC-c71b3b)
![GPU: optional](https://img.shields.io/badge/GPU-optional-success)
![nozzle: thread width](https://img.shields.io/badge/nozzle-thread_width-ff69b4)

**A slicer for hand embroidery.** It turns a photograph or drawing into a reproducible
satin-stitch / needle-painting pattern — *вышивка гладью* — the way a 3D slicer turns a
model into a printable toolpath. You set the finished size and thread, press **Slice**,
tune a few knobs, and get a preview, a printable chart, and a DMC shopping list — having
placed no stitches by hand.

Personal, single-user, local, and offline. The deterministic core runs anywhere with no
GPU and no model; optional ML assists accelerate it when the hardware allows.

![Color plan](docs/screenshots/01-color-plan.png)

> Upload → set size + thread → pick colors → **Slice**. The photo is repainted in real
> DMC threads, the flat surround is left as fabric, and the palette doubles as a shopping
> list with per-thread coverage and match quality.

## Screenshots

| Interactive color tuning | Thread simulation + region control |
| --- | --- |
| ![Color plan](docs/screenshots/01-color-plan.png) | ![Stitch plan](docs/screenshots/02-stitch-plan.png) |
| Free-N palette, honest distinct/collision count, per-thread override & *leave-as-fabric*. | Directional, textured stitch render (flow mode) + per-region style/direction overrides + downloads. |

| Printable chart — thread preview | Printable chart — numbered map |
| --- | --- |
| ![Chart preview](docs/screenshots/03-chart-preview.png) | ![Chart](docs/screenshots/04-chart.png) |
| Page 1: the rendered thread look. | Page 2: color-filled regions, numbered, with a thread legend. |

## What it does

- **Color** — reduces the image to *N* real threads (DMC by default), snapping to the
  nearest floss by CIEDE2000 and reporting the **true distinct count** (thread snapping
  can collide two colors onto one floss — it never fakes the number). Dragging *N* merges
  colors **coherently** (16 → 8 merges, never reshuffles) and feels instant.
- **Background** — the flat surround (the border-connected region) is left as fabric by
  default; the same colour *inside* the subject stays stitched.
- **Regions & stitches** — segments the image, auto-picks a fill style per region from
  its shape (thin → satin, broad → long-and-short) and a stitch direction (a single angle,
  or a Laplace-smoothed **flow field** that follows the subject), then orders the plan by
  color to minimise re-threading. Six fill styles: satin, long-and-short, open-mesh,
  seed/scatter, French knots, stroke-only. Every stitch obeys its length/density limits.
- **Declarative control** — you never drag stitches. Change a region's settings (style,
  thread, leave-as-fabric, direction nudge) and re-slice — like per-object settings in a
  slicer. Every result stays regenerable.
- **Deliverables** — a printable chart PDF (rendered preview + numbered map), a thread
  legend / shopping list with estimated amounts, the plan as JSON, and optionally a
  PES/DST machine file.
- **Reproducible** — one integer seed drives all randomness, so the same image + settings
  regenerate a **byte-identical** plan. Save a project and reopen it later to reproduce it
  exactly.
- **Optional ML enrich** — subject matte (BiRefNet), semantic labels (SegFormer), and
  depth (Depth-Anything V2). Each model output is frozen to disk and fed to the
  deterministic planner (*ML proposes, math disposes*), and every assist has a classical
  or manual fallback — nothing hard-requires a GPU or a model.
- **Bilingual UI** — English / Russian, switchable in the header.

## Pipeline

```
(enrich) → preprocess → palette → segment → vectorize → direction → stitch → order → export
```

Each stage is a pure, typed, memoized function that reads only earlier stages' outputs.
**Thread width is the "nozzle":** the working resolution, fill density, and minimum
stitchable feature are all derived from it, so the tool never resolves detail finer than a
stitch. The stage cache makes color tuning re-slice only from `palette` down (≈ms), while
a thread/size change resizes the grid (an explicit heavier re-slice).

## Quickstart

```bash
# one command — starts backend + frontend with colored logs, auto-creates the venv
scripts/dev.sh                     # → http://localhost:5173
scripts/dev.sh --tui               # tmux split view
scripts/doctor.sh                  # toolchain / setup status
```

Or manually:

```bash
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"            # deterministic core + dev tools (NO torch)
pip install -e ".[dev,ml]"         # + the optional ML enrich stack

# CLI — the library is the product; everything is runnable headless
flosslicer slice photo.jpg --width 150 --height 150 --strands 2 --colors 12 --out out/
flosslicer slice photo.jpg ... --direction flow --enrich-semantic --enrich-depth
flosslicer export photo.jpg ... --machine pes
flosslicer capabilities            # detected host tier / device

cd ../frontend && npm install && npm run dev
```

## Docker

A **CPU-only** image (the deterministic classical core — no GPU, no model) is built and
published to GitHub Container Registry by CI:

```bash
docker run --rm -p 8000:8000 ghcr.io/akharytonchyk/flosslicer:latest
# → http://localhost:8000   (UI + API in one container)
```

Everything runs on CPU inside the container — Apple MPS isn't available to Docker at all,
and CUDA/ROCm need a GPU host with device passthrough. The optional ML enrich stack is
deliberately left out of this image to keep it small and portable; the full pattern
pipeline works without it.

## Architecture

- **`backend/`** — the `flosslicer` Python library **is the product**: frozen Pydantic
  contracts (`models/`), one module per pipeline stage (`pipeline/`), a content-addressed
  stage cache, capability detection, a Typer **CLI**, and a thin **FastAPI** adapter. No
  algorithm logic lives outside the library.
- **`frontend/`** — a thin React + TypeScript + Tailwind + Zustand adapter that only calls
  the API and renders (canvas/SVG). No algorithm logic.

Governance and design live in [`.specify/`](.specify/) — the project
[constitution](.specify/memory/constitution.md) (8 principles) and the full
spec / plan / tasks under
[`specs/001-embroidery-pattern-slicer/`](specs/001-embroidery-pattern-slicer/).

## Tests

```bash
cd backend && pytest               # per-stage, determinism, stitch-constraint property,
                                   # golden regression, and a CPU-only / ML-off run
cd frontend && npm test            # UI adapter tests
```

- **Determinism** — a full run twice is byte-identical; a saved project regenerates exactly.
- **Physical realizability** — a property test asserts every stitch obeys length/density
  limits and no region is below the minimum area.
- **Golden regression** — reference images with blessed thread/region/stitch counts; a
  change past tolerance fails until deliberately re-blessed.
- **CPU-only / ML-off** — the whole classical pipeline runs with no torch installed.

## Scope

Satin stitch / гладь, hand embroidery first (a machine file is a nice-to-have). One maker,
one machine, their own images. Out of scope: a stitch-level editor, cross-stitch/bead
styles, thread ordering/checkout, live camera, multi-image compositing, and any hard
dependency on a GPU or a downloaded model for the core pattern.
