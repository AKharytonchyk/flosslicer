---
description: "Task list for Image-to-Embroidery Pattern Slicer"
---

# Tasks: Image-to-Embroidery Pattern Slicer

**Input**: Design documents from `specs/001-embroidery-pattern-slicer/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks ARE included. They are not optional here: Constitution Principle VII
(Correctness Is Visible and Testable) plus success criteria SC-005 (byte-identical
regeneration), SC-006 (CPU-only/ML-off run), and SC-007 (physical realizability) require
per-stage isolation, determinism, stitch-constraint property, golden regression, and a
CPU-only/ML-off pipeline test.

**Organization**: Tasks are grouped by user story (US1–US6 from spec.md) in priority order,
so each story is an independently testable increment. The library + CLI is the primary,
independently verifiable deliverable per story (Principle II); UI tasks are the thin adapter
slice for that story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US6 (user-story phases only; Setup/Foundational/Polish carry no label)
- File paths are relative to repo root. Backend package root: `backend/src/flosslicer/`.

## Path Conventions

- Backend library/CLI/API: `backend/src/flosslicer/`, tests in `backend/tests/`
- Frontend (adapter): `frontend/src/`, tests in `frontend/tests/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Repo skeleton, dependencies, tooling, and data assets every story needs.

- [X] T001 Create the monorepo structure (`backend/`, `frontend/`, and the `backend/src/flosslicer/` package tree) per plan.md
- [X] T002 [P] Initialize the backend Python 3.12 package with base deps (numpy, scipy, opencv-python-headless, scikit-image, scikit-learn, shapely, pillow, reportlab, typer, fastapi, uvicorn, pydantic>=2, pyembroidery), an `ml` optional extra (torch, transformers, safetensors, openvino), and a `dev` extra (pytest, hypothesis, ruff, mypy) in `backend/pyproject.toml`
- [X] T003 [P] Configure ruff, mypy, and pytest (markers: unit, determinism, property, golden, integration) in `backend/pyproject.toml`
- [X] T004 [P] Scaffold the Vite + React + TypeScript app with Tailwind, Zustand, and react-dropzone in `frontend/` (`package.json`, `vite.config.ts`, `tailwind.config.js`, `tsconfig.json`)
- [X] T005 [P] Create the DMC thread catalog data file (code, name, srgb, precomputed lab) in `backend/src/flosslicer/palettes/dmc.json`
- [X] T006 [P] Add tiny synthetic test images and a golden-bless policy note in `backend/tests/fixtures/`
- [X] T007 [P] Implement the threading/BLAS determinism config helper (pin OMP/OPENBLAS threads, `cv2.setNumThreads(0)`) in `backend/src/flosslicer/determinism.py`
- [X] T008 [P] Add a CI workflow with a lint+type job and a CPU-only / ML-off pytest job (no torch installed) in `.github/workflows/ci.yml`

**Checkpoint**: Repo builds, deps install (base and `[ml]`), lint/type/test run green on an empty suite.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Freeze the contracts and build the cache, runner, capability detection, and CLI/API skeletons that ALL stories depend on.

**⚠️ CRITICAL**: No user story work may begin until this phase is complete. Contracts are frozen first (Principle I).

- [X] T009 Freeze the configuration contracts (RunConfig, SizeSpec, ThreadSpec, EnrichConfig, DerivedParams) as Pydantic v2 models in `backend/src/flosslicer/models/config.py`
- [X] T010 [P] Freeze the image + enrich contracts (SourceImage in `backend/src/flosslicer/models/image.py`; EnrichArtifacts in `backend/src/flosslicer/models/enrich.py`)
- [X] T011 [P] Freeze the color contracts (ThreadColor, ThreadPalette, ColorHierarchy, PaletteCluster, PaletteResult) in `backend/src/flosslicer/models/color.py`
- [X] T012 [P] Freeze the geometry/stitch/export contracts (Region, DirectionField in `models/geometry.py`; FillStyle, Stitch, StitchPlan in `models/stitch.py`; ExportArtifact, ShoppingListItem in `models/export.py`)
- [X] T013 Write contract validation tests (field bounds, mm units, enum values, mode-conditional fields) in `backend/tests/contract/test_models.py`
- [X] T014 Implement the seeded RNG factory (one `seed` → PCG64 Generator with per-stage substreams) in `backend/src/flosslicer/rng.py`
- [X] T015 Implement the content-addressed stage cache (key = hash of upstream artifact hashes + config fields read + stage version) in `backend/src/flosslicer/cache.py`
- [X] T016 [P] Write cache unit tests (key stability, palette-down vs preprocess-down invalidation semantics) in `backend/tests/unit/test_cache.py`
- [X] T017 Implement host-tier + device detection (`hip/cuda → mps → openvino → cpu`) in `backend/src/flosslicer/capabilities.py`
- [X] T018 Implement the ThreadPalette loader + Lab KD-tree build from `dmc.json` in `backend/src/flosslicer/palettes/loader.py`
- [X] T019 Implement the pipeline runner skeleton (stage registry, cache-aware composition, per-stage timing, draft/full modes) in `backend/src/flosslicer/runner.py`
- [X] T020 Scaffold the Typer CLI (global `--seed/--catalog/--cache-dir/--json/-v`, the `capabilities` command, and the `stage` isolation dispatcher) in `backend/src/flosslicer/cli.py`
- [X] T021 Scaffold the thin FastAPI app (app factory, typed-error→HTTP-status mapping, in-process job store, `GET /capabilities`, `GET /catalogs`) in `backend/src/flosslicer/api/app.py`, `api/jobs.py`, `api/routes.py`
- [X] T022 [P] Create the typed API client and Zustand store skeleton mirroring the contracts in `frontend/src/api/client.ts` and `frontend/src/store/index.ts`

**Checkpoint**: Contracts frozen and validated; `flosslicer capabilities` runs; API serves `/capabilities`; cache + runner exercised by tests.

---

## Phase 3: User Story 1 - Slice an image into a color plan (Priority: P1) 🎯 MVP

**Goal**: Upload → set finished size + strands → set palette N → Slice → flat quantized preview + palette strip shopping list (real DMC threads, coverage, match quality, buy estimate) with honest distinct-vs-requested count.

**Independent Test**: `flosslicer palette fixtures/flower.jpg --width 150 --height 150 --strands 2 --colors 12 --json` returns ≤12 real threads with stats and a distinct count; the UI shows the flat preview + palette strip.

- [X] T023 [US1] Implement thread-width calibration → DerivedParams (w estimate, px_per_mm, grid, density, min_region_area, blur_scale) in `backend/src/flosslicer/calibration.py`
- [X] T024 [P] [US1] Calibration unit tests (w at 1/2/3/6 strands; derived params) in `backend/tests/unit/test_calibration.py`
- [X] T025 [US1] Implement the preprocess stage (calibrate, resize to working grid, edge-preserving denoise at blur∝w, full-frame mask, convert to CIELAB) in `backend/src/flosslicer/pipeline/preprocess.py`
- [X] T026 [P] [US1] Preprocess unit tests (grid from mm, blur scale, Lab output) in `backend/tests/unit/test_preprocess.py`
- [X] T027 [US1] Implement the palette color hierarchy (over-segment + pixel-weighted agglomerative Lab merge → dendrogram) in `backend/src/flosslicer/pipeline/palette.py`
- [X] T028 [US1] Implement cut-at-N + DMC snapping (CIEDE2000 with KD-tree prefilter + exact re-rank), collision detection, and true distinct count in `backend/src/flosslicer/pipeline/palette.py`
- [X] T029 [US1] Compute coverage + match-quality stats and the cut-at-N indexed image; assemble PaletteResult (feeds all three preview layers) in `backend/src/flosslicer/pipeline/palette.py`
- [X] T030 [P] [US1] Palette unit tests (monotone cut, snapping correctness, collision → distinct<requested, coverage sums to 1) in `backend/tests/unit/test_palette.py`
- [X] T031 [US1] Implement the CLI `palette` command (fast color path → shopping list + distinct/requested) and `slice` through the palette stage in `backend/src/flosslicer/cli.py`
- [X] T032 [US1] Implement the API draft-slice endpoint + flat & palette preview endpoints in `backend/src/flosslicer/api/routes.py`
- [X] T033 [P] [US1] Build the UI Uploader, Size/Thread controls, and Slice button in `frontend/src/components/Uploader.tsx`, `SizeThreadControls.tsx`, `SliceButton.tsx`
- [X] T034 [P] [US1] Build the UI flat quantized preview (canvas) and palette strip / shopping list in `frontend/src/components/PreviewFlat.tsx`, `PaletteStrip.tsx`
- [X] T035 [US1] Wire the US1 slice loop through the Zustand store in `frontend/src/pages/App.tsx`; verify end-to-end via CLI and UI

**Checkpoint**: MVP — a maker gets a color plan + DMC shopping list from an image, fully classical, CPU-only.

---

## Phase 4: User Story 2 - Tune the palette interactively (Priority: P2)

**Goal**: Drag/type any integer N (2–64), see coherent merges (16→8 unions, no reshuffle), an honest distinct-vs-requested readout, per-cluster thread override, and leave-as-fabric — with palette-down-only re-slice that feels instant.

**Independent Test**: Slice at N=16, drag to N=8 → clusters are merges of the N=16 clusters; a thread swap and a leave-as-fabric toggle take effect on re-slice; draft update ≈1s.

- [X] T036 [US2] Cache the color hierarchy independently of N so an N change reuses it (palette-down invalidation only) in `backend/src/flosslicer/pipeline/palette.py` and `cache.py`
- [X] T037 [US2] Implement per-cluster thread override and the leave-as-fabric flag (excluded from stitching + shopping list) in `backend/src/flosslicer/pipeline/palette.py`
- [X] T038 [P] [US2] Tests: monotone coherent merge (N=8 clusters are unions of N=16), palette-down cache reuse, override applied, fabric excluded in `backend/tests/unit/test_palette_tuning.py`
- [X] T039 [US2] CLI `override --cluster ID --thread CODE` and `--fabric` in `backend/src/flosslicer/cli.py`
- [X] T040 [US2] API palette read + cluster thread-override + fabric-toggle endpoints in `backend/src/flosslicer/api/routes.py`
- [X] T041 [P] [US2] UI ColorPanel: free integer N input + 4/8/16 presets + slider with live flat-preview update in `frontend/src/components/ColorPanel.tsx`
- [X] T042 [P] [US2] UI distinct-vs-requested readout + collision hint in `frontend/src/components/DistinctReadout.tsx`
- [X] T043 [P] [US2] UI per-cluster thread swap + leave-as-fabric toggle in `frontend/src/components/PaletteStrip.tsx`
- [X] T044 [US2] Wire live draft re-slice on N change through the store and verify ≈1s update behavior

**Checkpoint**: Color tuning is coherent, honest, and instant.

---

## Phase 5: User Story 3 - Region stitch plan: styles, direction, simulation (Priority: P3)

**Goal**: Segment into stitchable regions, auto-pick fill style + direction from geometry/label, generate the full fill-style library, order the plan, render the thread simulation, and let the maker inspect and override style/direction per region.

**Independent Test**: On a settled color plan, a full slice yields regions with sensible defaults; overriding one region to French knots and nudging another's direction take effect; the simulation renders; inspecting a region reports color/style/direction/stitch count.

- [X] T045 [US3] Implement the segment stage (connected components + optional SLIC, RAG merge of sub-min-area regions, attach semantic labels when present) in `backend/src/flosslicer/pipeline/segment.py`
- [X] T046 [P] [US3] Segment unit tests (min-region-area enforcement, RAG merge, label attach) in `backend/tests/unit/test_segment.py`
- [X] T047 [US3] Implement the vectorize stage (marching squares → Shapely → Douglas-Peucker → light smoothing; rings/holes/veins in mm) in `backend/src/flosslicer/pipeline/vectorize.py`
- [X] T048 [P] [US3] Vectorize unit tests (mm rings, simplify tolerance ∝ w, vein extraction) in `backend/tests/unit/test_vectorize.py`
- [X] T049 [US3] Implement direction simple mode (one angle per region from mask PCA) in `backend/src/flosslicer/pipeline/direction.py`
- [X] T050 [US3] Implement direction flow mode (structure-tensor + Laplace ∇²θ=0 sparse solve on a wrap-safe double-angle field, boundary-constrained) in `backend/src/flosslicer/pipeline/direction.py`
- [X] T051 [P] [US3] Direction unit tests (PCA angle, flow smoothness, double-angle wrap safety) in `backend/tests/unit/test_direction.py`
- [X] T052 [US3] Implement the stitch style registry + auto-selection from shape/size/label (thin→satin, broad→long-and-short) in `backend/src/flosslicer/pipeline/stitch/registry.py`
- [X] T053 [US3] Implement the satin-column generator (skeleton → rails → zig-zag at density) in `backend/src/flosslicer/pipeline/stitch/satin.py`
- [X] T054 [US3] Implement the long-and-short generator (rows ⟂ direction field, seeded staggered/jittered lengths, seam blending) in `backend/src/flosslicer/pipeline/stitch/long_and_short.py`
- [X] T055 [P] [US3] Implement the open-mesh generator (contour stroke + seeded chord sampling) in `backend/src/flosslicer/pipeline/stitch/open_mesh.py`
- [X] T056 [P] [US3] Implement the seed/scatter generator (Bridson Poisson-disk → short strokes) in `backend/src/flosslicer/pipeline/stitch/seed_scatter.py`
- [X] T057 [P] [US3] Implement the French-knots generator (Poisson-disk → knot markers) in `backend/src/flosslicer/pipeline/stitch/french_knots.py`
- [X] T058 [P] [US3] Implement the stroke-only generator (contour + vein running/back-stitch) in `backend/src/flosslicer/pipeline/stitch/stroke.py`
- [X] T059 [US3] Implement stitch constraint clamping (length/density limits), fill/stroke/both render modes, and stitch_count population in `backend/src/flosslicer/pipeline/stitch/__init__.py`
- [X] T060 [P] [US3] Property test: every stitch across all styles obeys length/density limits and no region is below min area (hypothesis) in `backend/tests/property/test_stitch_constraints.py`
- [X] T061 [US3] Implement the order stage (group by thread color, NN + 2-opt over centroids, record jumps) → StitchPlan in `backend/src/flosslicer/pipeline/order.py`
- [X] T062 [US3] Implement the thread-simulation render (directional textured preview artifact) in `backend/src/flosslicer/pipeline/render.py`
- [X] T063 [US3] Extend the CLI `slice --full` (stages 1–8, enrich off) + region-inspect JSON + `stage` isolation for stages 3–7 in `backend/src/flosslicer/cli.py`
- [X] T064 [US3] Implement API region list/detail, simulation preview, and region style/direction override endpoints in `backend/src/flosslicer/api/routes.py`
- [X] T065 [P] [US3] UI simulation preview layer (canvas) in `frontend/src/components/PreviewSimulation.tsx`
- [X] T066 [P] [US3] UI RegionInspector (color/style/direction/stitch count) + per-region style + direction-handle overrides in `frontend/src/components/RegionInspector.tsx`

**Checkpoint**: First complete, hand-stitchable stitch plan with a realistic preview — fully classical, runs on the N150 tier.

---

## Phase 6: User Story 4 - Produce the deliverables (Priority: P4)

**Goal**: Export a printable numbered chart with direction arrows, a thread legend / shopping list, the StitchPlan JSON, and optionally a machine file.

**Independent Test**: From a completed plan, generate the chart (numbered regions + arrows), export the legend (matches the palette strip), and request a machine file (produced or clearly "unavailable").

- [X] T067 [US4] Implement the chart PDF export (numbered regions + per-region direction arrows + style marks, laid out at finished mm) via ReportLab in `backend/src/flosslicer/pipeline/export.py`
- [X] T068 [US4] Implement the thread legend / shopping list export (code, name, coverage, match quality [estimate], estimated amount [estimate]) in `backend/src/flosslicer/pipeline/export.py`
- [X] T069 [P] [US4] Implement the StitchPlan JSON export for the preview in `backend/src/flosslicer/pipeline/export.py`
- [X] T070 [P] [US4] Implement the optional machine-file export (PES/DST via pyembroidery) with an `available=false` fallback when unsupported in `backend/src/flosslicer/pipeline/export.py`
- [X] T071 [US4] Implement the CLI `export` command (`--chart --legend --plan-json --machine pes|dst`) in `backend/src/flosslicer/cli.py`
- [X] T072 [US4] Implement the API export endpoint + artifact download route in `backend/src/flosslicer/api/routes.py`
- [X] T073 [P] [US4] Build the UI ThreadLegend with chart/legend downloads in `frontend/src/components/ThreadLegend.tsx`
- [X] T074 [P] [US4] Export tests: chart/legend/plan-json produced, legend matches palette strip, machine-file unavailable path is non-fatal in `backend/tests/unit/test_export.py`
- [X] T075 [US4] Integration test: full classical pipeline end-to-end (upload→chart+legend) with ML off / no torch (SC-006 baseline) in `backend/tests/integration/test_classical_pipeline.py`

**Checkpoint**: A maker can take the pattern off-screen — the SUCCESS scenario (preview + chart + shopping list) is met, classically and CPU-only.

---

## Phase 7: User Story 5 - Save, reopen, regenerate identically (Priority: P5)

**Goal**: Persist a project (image ref+hash, RunConfig incl. seed, overrides, frozen enrich refs) and regenerate a byte-for-byte identical pattern.

**Independent Test**: Slice + tune, save, reopen, regenerate → identical distinct threads, region count, stitch count, and plan bytes.

- [X] T076 [US5] Implement project save (source ref+hash, RunConfig, per-cluster/per-region overrides, seed, enrich artifact refs, schema_version) in `backend/src/flosslicer/project.py`
- [X] T077 [US5] Implement project open + regenerate (replay pipeline against the same cache/artifacts) in `backend/src/flosslicer/project.py`
- [X] T078 [US5] CLI `project save|open|regenerate` in `backend/src/flosslicer/cli.py`
- [X] T079 [US5] API project save/open/regenerate endpoints in `backend/src/flosslicer/api/routes.py`
- [X] T080 [P] [US5] UI save/open project controls in `frontend/src/components/ProjectControls.tsx`
- [X] T081 [US5] Determinism test: run the full slice twice with the same seed → byte-identical StitchPlan (SC-005) in `backend/tests/determinism/test_run_twice.py`
- [X] T082 [P] [US5] Regenerate test: reopen a saved project → identical plan; frozen enrich artifacts are not re-run in `backend/tests/determinism/test_regenerate.py`

**Checkpoint**: Saved projects reproduce exactly; reproducibility is proven by tests.

---

## Phase 8: User Story 6 - Optional smart assists with fallbacks (Priority: P6)

**Goal**: Add the capability-gated ML `enrich` stage (matte → semantic labels → depth) that seeds better defaults on capable hardware, freezes output for reproducibility, and always degrades to manual/geometric fallbacks. No feature may hard-require a GPU or model.

**Independent Test**: On a capable host, matte/labels seed defaults and are frozen; with assists off / no torch, the full flow still completes via manual cutout + geometry defaults + 2D flow.

- [X] T083 [US6] Implement the device-selection helper (`hip/cuda → mps → openvino(cpu/igpu) → cpu`) in `backend/src/flosslicer/pipeline/enrich/device.py`
- [X] T084 [US6] Implement the model registry (safetensors, per-tier full/small variants) in `backend/src/flosslicer/pipeline/enrich/registry.py`
- [X] T085 [US6] Implement the no-op / manual-mask / geometry-default fallbacks in `backend/src/flosslicer/pipeline/enrich/fallback.py`
- [X] T086 [US6] Implement the subject-matte model (BiRefNet, Apache-2.0 default; RMBG-2.0 license-flagged) writing a frozen artifact in `backend/src/flosslicer/pipeline/enrich/matte.py`
- [X] T087 [US6] Integrate the matte into preprocess (apply enrich matte when present, else full frame / manual mask) in `backend/src/flosslicer/pipeline/preprocess.py`
- [X] T088 [P] [US6] Implement semantic labels (SegFormer/Mask2Former, ADE20k) as a frozen artifact and seed default styles in segment in `backend/src/flosslicer/pipeline/enrich/semantic.py`
- [X] T089 [P] [US6] Implement depth (Depth Anything V2) as a frozen artifact and feed its gradient as a flow-direction constraint in `backend/src/flosslicer/pipeline/enrich/depth.py`
- [X] T090 [US6] Implement the enrich stage orchestration (capability gating, freeze-to-disk + hash into cache, off-path everywhere) in `backend/src/flosslicer/pipeline/enrich/__init__.py`
- [X] T091 [US6] Add the CLI `--enrich-matte/--enrich-semantic/--enrich-depth/--mask/--model-variant` flags in `backend/src/flosslicer/cli.py`
- [X] T092 [US6] Expose assists in `GET /capabilities` and accept EnrichConfig on the slice endpoints in `backend/src/flosslicer/api/routes.py`
- [X] T093 [P] [US6] UI assist toggles shown only when `capabilities.ml_available` in `frontend/src/components/AssistPanel.tsx`
- [X] T094 [P] [US6] Tests: enrich fallback path (no torch), frozen-artifact reproducibility, and matte/label seeding effect in `backend/tests/unit/test_enrich_fallback.py`

**Checkpoint**: Assists help on capable hardware and vanish cleanly on weak hardware; the classical core is untouched and still passes CPU-only.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Quality gates and finishing that span all stories.

- [X] T095 [P] Golden regression harness: bless reference photos and assert distinct-thread/region/stitch counts + a preview-diff tolerance; fail past tolerance until re-blessed (Principle VII) in `backend/tests/golden/test_golden.py`
- [X] T096 [P] CPU-only / ML-off full-pipeline CI job wired to the N150-tier baseline (SC-006) in `.github/workflows/ci.yml`
- [X] T097 [P] Estimate-labeling audit: ensure w, match quality, and buy amount are flagged `is_estimate` end to end (SC-010) in `backend/src/flosslicer/models/` and adapters
- [X] T098 [P] Performance pass: confirm the draft palette-down re-slice updates the flat preview in ≈1s (SC-002); record per-stage timings in `backend/tests/integration/test_draft_perf.py`
- [X] T099 [P] Add an optional second thread catalog as data (no code change) in `backend/src/flosslicer/palettes/`
- [X] T100 [P] Write `README.md` and run the `quickstart.md` scenarios end to end to validate the docs

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies — start immediately.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories. Contracts (T009–T013) come first within it.
- **User Stories (Phases 3–8)**: All depend on Foundational. Because this is a pipeline, later stages consume earlier ones, so the stories have a natural data dependency chain:
  - US1 (P1) → US2 (P2) refines the palette stage US1 built.
  - US1 → US3 (P3) consumes preprocess+palette outputs; US3 → US4 (P4) exports the plan US3 produced.
  - US5 (P5) depends on a runnable full slice (US3/US4). US6 (P6) is additive and gated; it depends only on Foundational + the preprocess/segment/direction integration points (US1/US3) it feeds.
- **Polish (Phase 9)**: Depends on the stories it validates (golden/perf need the full classical pipeline, i.e. through US4).

### User Story Dependencies

- **US1 (P1)**: Foundational only. The MVP.
- **US2 (P2)**: Builds on US1's palette stage (extends caching + overrides). Independently testable.
- **US3 (P3)**: Consumes US1 outputs (indexed image, DerivedParams). Independently testable via a full slice.
- **US4 (P4)**: Consumes US3's StitchPlan + US1's PaletteResult. Independently testable from a completed plan.
- **US5 (P5)**: Needs a runnable full slice (US3/US4) to save/regenerate.
- **US6 (P6)**: Additive; each assist has an off path, so it never blocks earlier stories.

### Within Each User Story

- Contract/model changes precede stage code; stage code precedes CLI; CLI precedes API; API precedes UI.
- Tests for a stage live with that stage; the property/determinism/golden gates run once their inputs exist.

### Parallel Opportunities

- Setup: T002–T008 are all [P].
- Foundational: T010–T012 (model modules) parallel; T016, T022 parallel with other foundational work once their inputs exist.
- US1: T024/T026/T030 (tests) and T033/T034 (UI) are [P]; the palette stage tasks T027→T028→T029 are sequential (same file).
- US3: the extra fill-style generators T055–T058 are all [P] (separate files); T065/T066 UI are [P].
- Polish: T095–T100 are all [P].

---

## Parallel Example: User Story 3 fill-style library

```bash
# After the registry (T052) and the two default styles (T053, T054) exist,
# implement the remaining generators in parallel (separate files):
Task: "Implement the open-mesh generator in pipeline/stitch/open_mesh.py"      # T055
Task: "Implement the seed/scatter generator in pipeline/stitch/seed_scatter.py" # T056
Task: "Implement the French-knots generator in pipeline/stitch/french_knots.py" # T057
Task: "Implement the stroke-only generator in pipeline/stitch/stroke.py"        # T058
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Complete Phase 1 (Setup) and Phase 2 (Foundational — freeze contracts first).
2. Complete Phase 3 (US1): preprocess + palette + the flat preview and shopping list.
3. **STOP and VALIDATE**: run `flosslicer palette …` and the UI slice loop; a maker can already see their image in DMC threads and get a buy list.

### Incremental Delivery (matches plan.md build order)

1. Setup + Foundational → contracts + cache + runner ready.
2. US1 → live color preview + shopping list (MVP).
3. US2 → coherent, instant palette tuning.
4. US3 → full classical stitch plan + simulation (first hand-stitchable pattern; N150 tier).
5. US4 → chart + legend + plan JSON (+ optional machine file); the full SUCCESS scenario.
6. US5 → save/reopen/regenerate with determinism proven.
7. US6 → optional ML enrich behind capability detection, each with an off path.
8. Polish → golden regression, CPU-only CI, performance, docs.

Keep the classical path (through US5) trustworthy and CPU-runnable before adding any model in US6. The ML is enrichment, not the foundation.

---

## Notes

- [P] = different files, no dependency on an incomplete task.
- [Story] label maps each task to a spec.md user story for traceability.
- Every user-facing capability must be reachable from the CLI (Principle II) before its UI task is considered done.
- All physical quantities in mm; one `seed` drives all randomness (Principle V).
- Commit after each task or logical group; re-bless goldens only deliberately (Principle VII).
