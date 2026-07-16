# Contract: HTTP API (FastAPI adapter)

**Feature**: 001-embroidery-pattern-slicer

The API is a **thin adapter**: it parses input, calls the `flosslicer` library, and
serializes output. No algorithm logic lives here. All request/response bodies are the
Pydantic v2 contracts from [../data-model.md](../data-model.md). Single local user →
no auth, no multi-tenancy. Base URL `/(api)`.

## Capability & catalog

- `GET /capabilities` → `{ tier, device, ml_available, model_variant, features:{matte,
  semantic,depth} }`. Drives which assists the UI offers. Never errors; reports what
  the host can do.
- `GET /catalogs` → list of available thread catalogs (`dmc` present by default).

## Projects & image

- `POST /projects` (multipart image) → `{ project_id, source: SourceImage }`.
  400 on unsupported/corrupt image.
- `GET /projects/{id}` → `{ project: Project }`.
- `POST /projects/{id}/save` → persists Project JSON; `{ path }`.
- `POST /projects/open` (path or upload) → `{ project_id, project }`.
- `POST /projects/{id}/regenerate` → runs a full slice from the saved Project and
  returns the plan; used to prove reproducibility.

## Slicing

- `POST /projects/{id}/slice/draft` (sync) — body `RunConfig` → `PaletteResult` +
  refs to the flat + palette preview layers. Fast path for live N tuning (palette-down
  only when config allows cache reuse). Target ≈ 1 s.
- `POST /projects/{id}/slice/full` (async) — body `RunConfig` → `{ job_id }`.
  Enqueues a full-quality slice.
- `GET /jobs/{job_id}` → `{ status: queued|running|done|error, progress: 0..1,
  stage, message? }`.
- `GET /jobs/{job_id}/result` → `{ plan: StitchPlan }` when `done`; 409 if not ready.
- `DELETE /jobs/{job_id}` → cancels a running job.

## Palette & overrides

- `GET /projects/{id}/palette` → `{ requested_n, distinct_count, clusters:
  [PaletteCluster], collisions }`.
- `POST /projects/{id}/palette/clusters/{cluster_id}/thread` — body
  `{ thread_code }` → applies a thread override; returns updated PaletteResult.
- `POST /projects/{id}/palette/clusters/{cluster_id}/fabric` — body
  `{ leave_as_fabric: bool }` → toggles unstitched background.

## Regions

- `GET /projects/{id}/regions` → list of Region summaries (id, cluster, area,
  fill_style, direction, stitch_count) for the inspector.
- `GET /projects/{id}/regions/{rid}` → full Region.
- `POST /projects/{id}/regions/{rid}/style` — body `{ fill_style, render_mode }` →
  override + re-slice from stitch down.
- `POST /projects/{id}/regions/{rid}/direction` — body `{ handle }` → nudge direction;
  re-slice from direction down.

## Preview layers

- `GET /projects/{id}/preview/flat` → PNG of the quantized image (live-drag layer).
- `GET /projects/{id}/preview/palette` → palette-strip data (or image) = shopping list.
- `GET /projects/{id}/preview/simulation` → PNG of the full-quality thread render.

## Export

- `POST /projects/{id}/export` — body `{ kinds: [chart_pdf|legend|plan_json|
  machine_pes|machine_dst] }` → `{ artifacts: [ExportArtifact] }`. Machine kinds may
  return `available:false` with a reason; chart/legend/plan_json always succeed.
- `GET /artifacts/{ref}` → downloads a produced file.

## Conventions

- Status codes: 200 ok; 202 accepted (async job created); 400 bad input; 404 unknown
  id; 409 result-not-ready; 422 validation (Pydantic); 500 unexpected.
- Errors: `{ error: { code, message, detail? } }`. Library typed errors map to codes.
- Determinism: identical `RunConfig` + project ⇒ identical plan (verified by
  `/regenerate`).
- Estimates: any estimate field (match quality, buy amount, w) is flagged in the
  payload (`is_estimate: true`) so the UI can label it.
