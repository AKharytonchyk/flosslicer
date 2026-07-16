import { create } from "zustand";
import {
  api,
  type PaletteResult,
  type RegionSummary,
  type RunConfig,
} from "../api/client";

export type PreviewLayer = "flat" | "simulation";
export type Lang = "en" | "ru";

const storedLang = (): Lang =>
  (typeof localStorage !== "undefined" && localStorage.getItem("floss.lang") === "ru")
    ? "ru"
    : "en";

// Global slice/config/preview state for the UI adapter. Async actions call the
// API and update state; components stay thin.
interface SliceState {
  projectId: string | null;
  sourceName: string | null;
  previewUrl: string | null;
  simUrl: string | null;
  previewLayer: PreviewLayer;
  config: RunConfig;
  palette: PaletteResult | null;
  regions: RegionSummary[] | null;
  slicing: boolean;
  building: boolean;
  error: string | null;
  lang: Lang;

  setLang: (l: Lang) => void;
  setProject: (id: string, name: string) => void;
  setConfig: (patch: Partial<RunConfig>) => void;
  setTargetColors: (n: number) => void;
  setStrands: (s: number) => void;
  setSize: (widthMm: number, heightMm: number) => void;
  setPalette: (p: PaletteResult | null) => void;
  setDirectionMode: (m: "simple" | "flow") => void;
  setAutoBackground: (v: boolean) => void;
  setEnrich: (patch: Partial<NonNullable<RunConfig["enrich"]>>) => void;
  setPreviewUrl: (u: string | null) => void;
  setPreviewLayer: (l: PreviewLayer) => void;
  setSlicing: (v: boolean) => void;
  setError: (e: string | null) => void;

  draft: () => Promise<void>;
  applyClusterThread: (clusterId: number, code: string | null) => Promise<void>;
  applyClusterFabric: (clusterId: number, fabric: boolean) => Promise<void>;

  fullSlice: () => Promise<void>;
  applyRegionStyle: (rid: number, fillStyle: string) => Promise<void>;
  applyRegionDirection: (rid: number, handleDeg: number | null) => Promise<void>;
  openProjectFile: (file: File) => Promise<void>;
}

const defaultConfig: RunConfig = {
  size: { mode: "wh", width_mm: 150, height_mm: 150 },
  thread: { catalog: "dmc", strands: 2 },
  target_colors: 12,
  direction_mode: "simple",
  auto_background: true,
  enrich: { matte: "off", semantic: false, depth: false, model_variant: "small" },
  seed: 0,
  mode: "draft",
};

export const useSlice = create<SliceState>((set, get) => ({
  projectId: null,
  sourceName: null,
  previewUrl: null,
  simUrl: null,
  previewLayer: "flat",
  config: defaultConfig,
  palette: null,
  regions: null,
  slicing: false,
  building: false,
  error: null,
  lang: storedLang(),

  setLang: (lang) => {
    if (typeof localStorage !== "undefined") localStorage.setItem("floss.lang", lang);
    if (typeof document !== "undefined") document.documentElement.lang = lang;
    set({ lang });
  },
  setProject: (id, name) =>
    set({ projectId: id, sourceName: name, regions: null, simUrl: null, previewLayer: "flat" }),
  setConfig: (patch) => set((s) => ({ config: { ...s.config, ...patch } })),
  setTargetColors: (n) => set((s) => ({ config: { ...s.config, target_colors: n } })),
  setStrands: (strands) =>
    set((s) => ({ config: { ...s.config, thread: { ...s.config.thread, strands } } })),
  setSize: (width_mm, height_mm) =>
    set((s) => ({ config: { ...s.config, size: { mode: "wh", width_mm, height_mm } } })),
  setPalette: (palette) => set({ palette }),
  setDirectionMode: (m) => set((s) => ({ config: { ...s.config, direction_mode: m } })),
  setAutoBackground: (v) => set((s) => ({ config: { ...s.config, auto_background: v } })),
  setEnrich: (patch) =>
    set((s) => ({
      config: {
        ...s.config,
        enrich: { ...(s.config.enrich ?? { matte: "off", semantic: false, depth: false }), ...patch },
      },
    })),
  setPreviewUrl: (previewUrl) => set({ previewUrl }),
  setPreviewLayer: (previewLayer) => set({ previewLayer }),
  setSlicing: (slicing) => set({ slicing }),
  setError: (error) => set({ error }),

  draft: async () => {
    const { projectId, config } = get();
    if (!projectId) return;
    set({ slicing: true, error: null });
    try {
      const res = await api.sliceDraft(projectId, config);
      set({ palette: res, previewUrl: api.previewFlatUrl(projectId), previewLayer: "flat" });
    } catch (e) {
      set({ error: `slice failed: ${String(e)}` });
    } finally {
      set({ slicing: false });
    }
  },

  fullSlice: async () => {
    const { projectId, config } = get();
    if (!projectId) return;
    set({ building: true, error: null });
    try {
      await api.sliceFull(projectId, config);
      const regions = await api.getRegions(projectId);
      set({
        regions,
        simUrl: api.simulationUrl(projectId),
        previewUrl: api.previewFlatUrl(projectId),
        previewLayer: "simulation",
      });
    } catch (e) {
      set({ error: `stitch plan failed: ${String(e)}` });
    } finally {
      set({ building: false });
    }
  },

  applyRegionStyle: async (rid, fillStyle) => {
    const { projectId } = get();
    if (!projectId) return;
    try {
      const { regions } = await api.setRegionStyle(projectId, rid, fillStyle);
      set({ regions, simUrl: api.simulationUrl(projectId) });
    } catch (e) {
      set({ error: `region style failed: ${String(e)}` });
    }
  },

  applyRegionDirection: async (rid, handleDeg) => {
    const { projectId } = get();
    if (!projectId) return;
    try {
      const { regions } = await api.setRegionDirection(projectId, rid, handleDeg);
      set({ regions, simUrl: api.simulationUrl(projectId) });
    } catch (e) {
      set({ error: `region direction failed: ${String(e)}` });
    }
  },

  openProjectFile: async (file) => {
    set({ building: true, error: null });
    try {
      const res = await api.openProject(file);
      const [palette, regions] = await Promise.all([
        api.getPalette(res.project_id),
        api.getRegions(res.project_id),
      ]);
      set({
        projectId: res.project_id,
        sourceName: file.name,
        palette,
        regions,
        previewUrl: api.previewFlatUrl(res.project_id),
        simUrl: api.simulationUrl(res.project_id),
        previewLayer: "simulation",
      });
    } catch (e) {
      set({ error: `open project failed: ${String(e)}` });
    } finally {
      set({ building: false });
    }
  },

  applyClusterThread: async (clusterId, code) => {
    const { projectId } = get();
    if (!projectId) return;
    try {
      const res = await api.setClusterThread(projectId, clusterId, code);
      set({ palette: res, previewUrl: api.previewFlatUrl(projectId) });
    } catch (e) {
      set({ error: `override failed: ${String(e)}` });
    }
  },

  applyClusterFabric: async (clusterId, fabric) => {
    const { projectId } = get();
    if (!projectId) return;
    try {
      const res = await api.setClusterFabric(projectId, clusterId, fabric);
      set({ palette: res, previewUrl: api.previewFlatUrl(projectId) });
    } catch (e) {
      set({ error: `override failed: ${String(e)}` });
    }
  },
}));
