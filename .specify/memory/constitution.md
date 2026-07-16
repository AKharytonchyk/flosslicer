<!--
SYNC IMPACT REPORT
==================
Version change: (unversioned template) → 1.0.0
Rationale: Initial ratification. Template placeholders replaced with 8 concrete,
project-specific principles plus constraints, workflow, and governance sections.

Modified principles:
  - [PRINCIPLE_1..5] placeholders → I. Pipeline, Not Monolith
                                    II. UI-Agnostic Core (Library + CLI First)
                                    III. Runs Anywhere, Scales With the Hardware
                                    IV. ML Proposes, Math Disposes
                                    V. Deterministic and Reproducible
                                    VI. Physical Realizability Is a Hard Constraint
                                    VII. Correctness Is Visible and Testable
                                    VIII. Interactive to Tune, Honest About Cost
  (expanded from 5 template slots to 8 principles per the ground rules supplied)

Added sections:
  - Technology & Dependency Constraints (was [SECTION_2_NAME])
  - Development Workflow & Quality Gates (was [SECTION_3_NAME])
  - Governance (filled from placeholder)

Removed sections: none

Templates requiring updates:
  - ✅ .specify/templates/plan-template.md — "Constitution Check" gate derives from
       this file; no edit needed (generic hook still aligned).
  - ✅ .specify/templates/spec-template.md — no principle-mandated section change.
  - ✅ .specify/templates/tasks-template.md — task categories still cover the
       principle-driven work (stage isolation, golden tests, determinism);
       no structural edit required.
  - ✅ No command files (.specify/templates/commands/) or runtime docs
       (README.md / docs/) present to reconcile.

Follow-up TODOs: none. All placeholders resolved.
-->

# Flosslicer Constitution

Flosslicer converts an image into a hand/machine embroidery pattern the way a 3D
slicer converts a model into a toolpath. It is a personal, hobby-scale creative
tool, run locally by one maker on their own images. These principles are
non-negotiable and bind every feature, refactor, and dependency choice.

## Core Principles

### I. Pipeline, Not Monolith

Conversion is a fixed, ordered sequence of stages:
`(enrich) → preprocess → palette → segment → vectorize → direction → stitch →
order → export`. This is the backbone of the project.

- Each stage MUST be a pure function with an explicit, typed input and output.
- A stage MAY only read the outputs of earlier stages — never a later stage, never
  hidden global state.
- Every stage MUST be runnable and testable in isolation.
- Each stage MUST be memoized on `(its declared inputs + its config)`, so that
  re-slicing after a settings change recomputes only the stages below the change.

**Rationale**: The pipeline is the embroidery analogue of `model → layers → infill
→ toolpath`. Purity plus typed edges make stages independently testable and make
memoization correct; without it, incremental re-slicing and reproducibility are
impossible to guarantee.

### II. UI-Agnostic Core (Library + CLI First)

All conversion logic lives in one importable Python library, driven by a CLI.

- The web API and the React UI MUST be thin adapters: parse input, call the
  library, serialize output. No algorithm logic may live in the web or UI layer.
- Any feature MUST be fully exercisable from the CLI. **If a feature cannot be run
  from the CLI, it is not done.**

**Rationale**: A single source of truth for logic keeps behavior identical across
surfaces, makes the tool scriptable and testable, and prevents the UI from quietly
becoming a second, divergent implementation.

### III. Runs Anywhere, Scales With the Hardware

One codebase MUST be hostable on three tiers via runtime capability detection,
degrading gracefully:

1. Apple Silicon Mac — full features; ML via MPS / Core ML / MLX.
2. Linux + AMD ROCm GPU (e.g. RX 7900 XTX / RDNA3) — full features; ML via
   PyTorch-ROCm.
3. Low-power CPU-only mini-PC (e.g. Intel N150) — reduced features.

- The deterministic classical core (every stage except the optional `enrich`
  stage) MUST run on all three tiers with NO GPU and NO downloaded model. This is
  the guaranteed baseline.
- The `enrich` stage is an accelerated add-on: full/high-res models on tiers 1–2,
  small variants via OpenVINO (CPU or iGPU) or simply disabled on tier 3.
- No user-facing feature may hard-require a GPU or a model. Every ML assist MUST
  have a classical or manual fallback.

**Rationale**: The maker's guaranteed capability is the CPU baseline; hardware
acceleration is a bonus, not a gate. Capability detection keeps one codebase honest
across wildly different machines.

### IV. ML Proposes, Math Disposes

Machine-learning outputs (subject matte, region labels, depth map) are inputs to
the deterministic planner, never a replacement for it.

- A model MAY be internally non-deterministic, but its output MUST be captured as a
  cached artifact and frozen for the run.
- The stitch plan MUST be built from the frozen artifact, never from a live model
  invocation, so the plan stays reproducible.

**Rationale**: Only the deterministic planner is contract-bound and testable.
Freezing ML output at the pipeline boundary lets us use non-deterministic models
without surrendering reproducibility.

### V. Deterministic and Reproducible

Given the same image, parameters, seed, and cached `enrich` artifacts, the stitch
plan MUST be byte-for-byte identical.

- All randomness — stitch stagger and jitter, chord sampling, knot/seed scatter,
  k-means init, tie-breaks — MUST be seeded from one explicit seed.
- No stage may read wall-clock time, unseeded RNG, hash-order iteration, or other
  ambient nondeterminism in a way that affects output.

**Rationale**: Determinism is what makes regression testing possible and lets a
saved project regenerate exactly. It is the foundation Principle VII depends on.

### VI. Physical Realizability Is a Hard Constraint

Thread width is the tool's "nozzle." The maker sets finished size and thread
(strand count); working resolution, fill density, and minimum stitchable feature
are DERIVED from thread width.

- The tool MUST NOT resolve detail finer than a stitch.
- Every stitch MUST obey its length and density limits.
- No region may fall below the minimum stitchable area.
- Every color MUST map to a real, named thread (DMC by default).
- Physical units (mm) MUST be tracked end to end; pixels are an internal detail
  only.

**Rationale**: A pattern that cannot be stitched is worthless. Deriving resolution
from thread width — instead of letting pixels dictate it — is what keeps every
output physically buildable.

### VII. Correctness Is Visible and Testable

Algorithm changes MUST be checked against reference images with stored "golden"
outputs.

- A golden record MUST capture at least: distinct thread count, region count,
  stitch count, and a preview diff.
- A change that exceeds tolerance MUST fail until the golden is deliberately
  re-blessed by the maker.
- Numbers derived from estimates (thread width, ML survival of a region, color
  match quality) MUST be labeled as estimates in output.

**Rationale**: Embroidery quality is hard to eyeball across a diff. Golden
regression turns "did this change break the pattern?" into a gate, and honest
labeling stops estimates from masquerading as measurements.

### VIII. Interactive to Tune, Honest About Cost

The tool MUST offer a fast, low-res DRAFT slice for turning knobs and a
full-quality slice for the final pattern.

- Changing color count MUST re-slice only from `palette` down and should feel
  instant.
- Changing thread size or finished size resizes the grid and is understood to be a
  heavier re-slice.
- Long full runs MAY go async and MUST report progress.

**Rationale**: The maker iterates by feel; sub-second feedback on cheap knobs keeps
tuning fluid, while being explicit about which changes are expensive sets honest
expectations. Memoization (Principle I) is what makes the cheap path cheap.

## Technology & Dependency Constraints

- **Python-first.** The core library and CLI are Python. Every added dependency
  MUST be justified against a standard-library or existing-dependency alternative.
- **ML is an optional extra, not a base requirement.** The ML stack ships as an
  optional install extra. A clean base install MUST run the full deterministic core
  (Principle III baseline) without it.
- **Real threads only.** Color output MUST resolve to a named thread catalog, DMC
  by default; ad-hoc RGB colors that map to no thread are not a valid pattern.
- **mm end to end.** Physical dimensions are stored and reasoned about in
  millimeters; pixel counts never leak into the public stage contracts as
  units of size.
- **One codebase, runtime detection.** Tier differences (Principle III) are
  resolved by capability detection at runtime, not by separate builds or forks.

## Development Workflow & Quality Gates

- **Stage isolation is a test requirement.** Each pipeline stage ships with tests
  that run it in isolation on fixed typed inputs (Principle I).
- **Golden gate.** Reference-image golden tests (Principle VII) run in CI-equivalent
  checks locally; a diff past tolerance blocks the change until re-blessed with an
  explicit, recorded action.
- **Determinism gate.** A repeated run with identical `(image, params, seed,
  artifacts)` MUST produce byte-identical output; this is verified, not assumed.
- **Draft/full parity.** DRAFT and full slices share the same code path and config;
  DRAFT differs only by working resolution, never by algorithm.
- **CLI-completeness gate.** A feature is not accepted until it is invokable and
  observable from the CLI (Principle II).

## Governance

This constitution supersedes other conventions and ad-hoc practice. When a change
conflicts with a principle here, the principle wins or the constitution must be
amended first.

- **Amendment procedure**: Amendments are made by editing this file with a rationale
  recorded in the Sync Impact Report comment, bumping the version, and updating the
  Last Amended date. Because this is a single-maker project, the maker is the sole
  approver; the record exists for the maker's future self, not a committee.
- **Versioning policy** (semantic):
  - MAJOR — a principle is removed or redefined in a backward-incompatible way, or
    governance is materially restructured.
  - MINOR — a new principle or section is added, or existing guidance is materially
    expanded.
  - PATCH — clarifications, wording, and non-semantic refinements.
- **Compliance review**: Every plan (`/speckit-plan`) MUST pass its Constitution
  Check against these principles before design proceeds, and re-check after design.
  Any deviation MUST be recorded in the plan's Complexity Tracking with a
  justification and the rejected simpler alternative. Unjustifiable complexity is
  removed, not grandfathered.

**Version**: 1.0.0 | **Ratified**: 2026-07-15 | **Last Amended**: 2026-07-15
