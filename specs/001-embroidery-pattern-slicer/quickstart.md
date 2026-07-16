# Quickstart & Validation: Image-to-Embroidery Pattern Slicer

**Feature**: 001-embroidery-pattern-slicer

This guide proves the feature works end to end. It is a validation/run guide, not
implementation — see [contracts/](./contracts/) and [data-model.md](./data-model.md)
for interface detail. Commands assume repo root and the structure in [plan.md](./plan.md).

## Prerequisites

- Python 3.12, Node 20+ (for the UI).
- No GPU and no model required for the classical core (this is the guaranteed
  baseline / N150 tier).

## Setup

```bash
# Backend library + CLI + API (base install — deterministic core, NO torch)
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e "backend[dev]"            # base deps + test tools

# Optional ML enrich (only on capable hardware / by choice)
pip install -e "backend[ml]"             # torch + transformers + safetensors + openvino

# Frontend
cd frontend && npm install && cd ..
```

## Scenario A — Classical core, CPU-only (US1 + US4; SC-001, SC-006)

Prove a maker gets a preview, chart, and DMC shopping list with no GPU/model.

```bash
flosslicer slice tests/fixtures/flower.jpg \
  --width 150 --height 150 --strands 2 --colors 12 --full \
  --out out/flower
```
Expect: `out/flower/plan.json`, `chart.pdf` (numbered regions + direction arrows),
`legend.csv/pdf` (≤12 real DMC threads with code, name, coverage, match quality
[estimate], estimated skeins [estimate]), and a printed line like
`requested_n=12 distinct=10 regions=… stitches=…`. Exit 0.

## Scenario B — Instant color tuning (US2; SC-002, SC-003, SC-004)

```bash
flosslicer palette tests/fixtures/flower.jpg --width 150 --height 150 --strands 2 --colors 16 --json
flosslicer palette tests/fixtures/flower.jpg --width 150 --height 150 --strands 2 --colors 8  --json
```
Expect: the color-only path returns quickly (≈1 s target); the 8-color palette's
clusters are **merges** of the 16-color clusters (monotone hierarchy), and
`distinct_count ≤ requested_n` is reported honestly (never padded).

## Scenario C — Determinism & regeneration (US5; SC-005)

```bash
flosslicer slice tests/fixtures/flower.jpg --width 150 --height 150 --strands 2 \
  --colors 12 --full --seed 7 --out out/a
flosslicer slice tests/fixtures/flower.jpg --width 150 --height 150 --strands 2 \
  --colors 12 --full --seed 7 --out out/b
diff out/a/plan.json out/b/plan.json && echo "IDENTICAL"

flosslicer project save --project out/a --to out/flower.floss
flosslicer project regenerate out/flower.floss --out out/regen
diff out/a/plan.json out/regen/plan.json && echo "REGEN IDENTICAL"
```
Expect: both diffs report identical (byte-for-byte).

## Scenario D — Per-region control (US3; SC-008)

```bash
flosslicer slice tests/fixtures/flower.jpg --width 150 --height 150 --strands 2 --colors 12 --full --out out/f
flosslicer override --project out/f --region 3 --style french_knots
flosslicer override --project out/f --region 5 --direction-handle 30
flosslicer project regenerate out/f/project.floss --out out/f2
```
Expect: region 3 now renders French knots and region 5's stitches follow ~30°;
inspecting any region reports color, style, direction, and stitch count.

## Scenario E — API draft + async full (US1/US2)

```bash
uvicorn flosslicer.api.app:app --reload   # terminal 1
# terminal 2:
curl -F image=@tests/fixtures/flower.jpg localhost:8000/projects          # → project_id
curl -X POST localhost:8000/projects/$ID/slice/draft -d @runconfig.json    # sync PaletteResult ~1s
curl -X POST localhost:8000/projects/$ID/slice/full  -d @runconfig.json    # → job_id
curl localhost:8000/jobs/$JOB                                              # progress 0..1
curl localhost:8000/capabilities                                           # tier/device/ml_available
```

## Scenario F — Frontend slice loop (US1–US3)

```bash
cd frontend && npm run dev    # open the printed URL
```
Walk the spine: upload → set size + strands → set/drag N → Slice → three preview
layers (flat / palette strip / simulation) → open the region inspector → download the
chart and legend. Confirm the UI only calls the API (no algorithm logic).

## Scenario G — ML enrich on/off parity (US6; SC-009)

```bash
# OFF (or on a mini-PC with no torch): full flow still completes
flosslicer slice tests/fixtures/portrait.jpg --width 200 --height 200 --strands 3 --colors 20 --full --out out/off

# ON (capable host): assists seed better defaults; output frozen for reproducibility
flosslicer slice tests/fixtures/portrait.jpg --width 200 --height 200 --strands 3 --colors 20 \
  --enrich-matte auto --enrich-semantic --full --out out/on
```
Expect: both complete and produce all core deliverables; `out/on` shows a
cut-out subject and label-seeded styles, with the matte/labels written as frozen
artifacts so regeneration doesn't re-run a model.

## Test suites (map to Success Criteria)

```bash
pytest backend/tests/unit            # per-stage isolation (Principle I)
pytest backend/tests/determinism     # run-twice identical (SC-005)
pytest backend/tests/property        # every stitch within length/density limits (SC-007)
pytest backend/tests/golden          # reference photos vs blessed outputs (Principle VII)
FLOSSLICER_NO_ML=1 pytest backend/tests/integration   # CPU-only / ML-off full pipeline (SC-006)
cd frontend && npm test              # UI adapter tests
```
A golden change past tolerance fails until deliberately re-blessed.
