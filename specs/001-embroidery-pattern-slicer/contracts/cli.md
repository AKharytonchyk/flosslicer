# Contract: CLI (`flosslicer`)

**Feature**: 001-embroidery-pattern-slicer

The CLI is the primary driver of the library and the completeness gate: **if a
feature can't be run from the CLI, it isn't done** (Constitution Principle II). Text
in / text out; `--json` emits machine-readable output; errors to stderr with nonzero
exit codes. Built with Typer.

## Global options

- `--seed INT` (default fixed) — the single seed for all randomness.
- `--catalog NAME` (default `dmc`).
- `--cache-dir PATH` — content-addressed stage cache location.
- `--json` — structured output.
- `-v/--verbose` — per-stage timing.

## Full slice

```
flosslicer slice IMAGE \
  (--width MM --height MM | --hoop MM) \
  --strands N \
  --colors N \
  [--direction simple|flow] \
  [--enrich-matte off|auto|manual --mask PATH] [--enrich-semantic] [--enrich-depth] \
  [--model-variant full|small] \
  [--draft | --full] \
  --out DIR
```
- Runs stages 0..8; writes StitchPlan JSON, and (with `--full`) chart PDF + legend to
  `--out`. Prints `requested_n`, `distinct_count`, region count, stitch count, and
  per-stage timing.
- Exit: 0 ok; 2 unsupported/corrupt image; 3 empty plan (e.g., all leave-as-fabric).

## Color-only preview (fast path)

```
flosslicer palette IMAGE (--width…|--hoop…) --strands N --colors N [--json]
```
- Runs through stage 2 only; prints the shopping list (thread code, name, coverage,
  match quality [estimate], estimated amount [estimate]) and the true distinct count
  next to the requested N. Demonstrates instant color tuning without a full slice.

## Single-stage isolation

```
flosslicer stage NAME --in ARTIFACT... --out ARTIFACT [--config config.json]
```
- `NAME ∈ {enrich, preprocess, palette, segment, vectorize, direction, stitch, order,
  export}`. Runs exactly one stage against provided input artifacts — the mechanism
  behind per-stage unit tests.

## Overrides & regeneration

```
flosslicer override --project P --cluster ID --thread CODE
flosslicer override --project P --cluster ID --fabric
flosslicer override --project P --region ID --style STYLE [--render fill|stroke|both]
flosslicer override --project P --region ID --direction-handle ANGLE
```
```
flosslicer project save   --project P --to FILE
flosslicer project open   FILE
flosslicer project regenerate FILE --out DIR   # must reproduce byte-identically
```

## Export

```
flosslicer export --project P --out DIR \
  [--chart] [--legend] [--plan-json] [--machine pes|dst]
```
- Chart/legend/plan-json always produced; `--machine` prints "unavailable" (exit 0,
  flagged) if pyembroidery/format support is missing for the setup, without blocking
  the other outputs.

## Capabilities

```
flosslicer capabilities [--json]
```
- Prints detected tier, resolved device (`hip/cuda → mps → openvino → cpu`), whether
  ML is available, and which assists are offered. Always exits 0.

## Contract guarantees

- Every stage and every user-facing feature is reachable here.
- `--json` payloads match the Pydantic contracts in [../data-model.md](../data-model.md).
- With no `--enrich-*` flags, no torch installed, and no GPU, `slice --full` completes
  the classical pipeline (the N150 tier baseline).
