// Thin typed client over the flosslicer API. Types mirror the backend Pydantic
// contracts in backend/src/flosslicer/models/. No algorithm logic lives here.

export type SizeMode = "wh" | "hoop";
export type DirectionMode = "simple" | "flow";
export type SliceMode = "draft" | "full";

export interface SizeSpec {
  mode: SizeMode;
  width_mm?: number;
  height_mm?: number;
  hoop_diameter_mm?: number;
}

export interface ThreadSpec {
  catalog: string;
  strands: number;
}

export interface EnrichConfig {
  matte: "off" | "auto" | "manual";
  semantic: boolean;
  depth: boolean;
  model_variant?: "full" | "small";
}

export interface RunConfig {
  size: SizeSpec;
  thread: ThreadSpec;
  target_colors: number;
  oversample_k?: number;
  direction_mode?: DirectionMode;
  auto_background?: boolean;
  enrich?: EnrichConfig;
  seed?: number;
  mode?: SliceMode;
}

export interface Capabilities {
  tier: string;
  device: string;
  ml_available: boolean;
  model_variant: string;
  features: { matte: boolean; semantic: boolean; depth: boolean };
}

export interface ThreadColor {
  code: string;
  name: string;
  srgb: [number, number, number];
  lab: [number, number, number];
}

export interface PaletteCluster {
  id: number;
  lab_centroid: [number, number, number];
  coverage: number;
  thread: ThreadColor | null;
  thread_override: ThreadColor | null;
  match_delta_e: number | null;
  leave_as_fabric: boolean;
}

export interface PaletteResult {
  clusters: PaletteCluster[];
  requested_n: number;
  distinct_count: number;
  collisions: number[][];
  indexed_ref: string | null;
}

export interface RegionSummary {
  id: number;
  cluster_id: number;
  area_mm2: number;
  fill_style: string | null;
  render_mode: string;
  direction_deg: number | null;
  stitch_count: number;
}

export interface PlanSummary {
  regions: number;
  stitches: number;
  color_changes: number;
  distinct_count: number;
}

export const FILL_STYLES = [
  "satin",
  "long_and_short",
  "open_mesh",
  "seed_scatter",
  "french_knots",
  "stroke_only",
] as const;

const BASE = "/api";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return (await res.json()) as T;
}

export const api = {
  capabilities: () => fetch(`${BASE}/capabilities`).then(json<Capabilities>),
  catalogs: () => fetch(`${BASE}/catalogs`).then(json<string[]>),

  createProject: (image: File) => {
    const body = new FormData();
    body.append("image", image);
    return fetch(`${BASE}/projects`, { method: "POST", body }).then(
      json<{ project_id: string }>,
    );
  },

  sliceDraft: (projectId: string, config: RunConfig) =>
    fetch(`${BASE}/projects/${projectId}/slice/draft`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(config),
    }).then(json<PaletteResult>),

  // Cache-busted URL for the flat quantized preview PNG of the last draft slice.
  previewFlatUrl: (projectId: string) =>
    `${BASE}/projects/${projectId}/preview/flat?t=${Date.now()}`,

  setClusterThread: (projectId: string, clusterId: number, threadCode: string | null) =>
    fetch(`${BASE}/projects/${projectId}/palette/clusters/${clusterId}/thread`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ thread_code: threadCode }),
    }).then(json<PaletteResult>),

  setClusterFabric: (projectId: string, clusterId: number, leaveAsFabric: boolean) =>
    fetch(`${BASE}/projects/${projectId}/palette/clusters/${clusterId}/fabric`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ leave_as_fabric: leaveAsFabric }),
    }).then(json<PaletteResult>),

  sliceFull: (projectId: string, config: RunConfig) =>
    fetch(`${BASE}/projects/${projectId}/slice/full`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(config),
    }).then(json<PlanSummary>),

  getRegions: (projectId: string) =>
    fetch(`${BASE}/projects/${projectId}/regions`).then(json<RegionSummary[]>),

  getPalette: (projectId: string) =>
    fetch(`${BASE}/projects/${projectId}/palette`).then(json<PaletteResult>),

  setRegionStyle: (projectId: string, rid: number, fillStyle: string, renderMode?: string) =>
    fetch(`${BASE}/projects/${projectId}/regions/${rid}/style`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ fill_style: fillStyle, render_mode: renderMode ?? null }),
    }).then(json<{ regions: RegionSummary[] }>),

  setRegionDirection: (projectId: string, rid: number, handleDeg: number | null) =>
    fetch(`${BASE}/projects/${projectId}/regions/${rid}/direction`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ handle_deg: handleDeg }),
    }).then(json<{ regions: RegionSummary[] }>),

  simulationUrl: (projectId: string) =>
    `${BASE}/projects/${projectId}/preview/simulation?t=${Date.now()}`,

  exportUrl: (projectId: string, kind: string) =>
    `${BASE}/projects/${projectId}/export/${kind}`,

  projectFileUrl: (projectId: string) => `${BASE}/projects/${projectId}/project.floss`,

  openProject: (file: File) => {
    const body = new FormData();
    body.append("file", file);
    return fetch(`${BASE}/projects/open`, { method: "POST", body }).then(
      json<{ project_id: string } & PlanSummary>,
    );
  },
};

// Human label for a CIEDE2000 match distance (mirrors the backend estimate).
export function matchQuality(deltaE: number | null): string {
  if (deltaE == null) return "n/a";
  if (deltaE <= 1) return "excellent";
  if (deltaE <= 3) return "very good";
  if (deltaE <= 6) return "good";
  if (deltaE <= 10) return "fair";
  return "approx";
}

// i18n key suffix for the same buckets (used with t("quality." + key)).
export function matchQualityKey(deltaE: number | null): string {
  if (deltaE == null) return "na";
  if (deltaE <= 1) return "excellent";
  if (deltaE <= 3) return "very_good";
  if (deltaE <= 6) return "good";
  if (deltaE <= 10) return "fair";
  return "approx";
}

export function rgbCss([r, g, b]: [number, number, number]): string {
  return `rgb(${r}, ${g}, ${b})`;
}
