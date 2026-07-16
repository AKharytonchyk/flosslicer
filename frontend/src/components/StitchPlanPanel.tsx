import { api } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";
import { RegionInspector } from "./RegionInspector";

const DOWNLOADS: { kind: string; key: string }[] = [
  { kind: "chart", key: "dl.chart" },
  { kind: "legend", key: "dl.legend" },
  { kind: "plan", key: "dl.plan" },
  { kind: "machine_pes", key: "dl.machine" },
];

// Build the full stitch plan (segment→order) from the settled color plan, then let
// the maker inspect/override regions and download the deliverables.
export function StitchPlanPanel() {
  const t = useT();
  const palette = useSlice((s) => s.palette);
  const building = useSlice((s) => s.building);
  const regions = useSlice((s) => s.regions);
  const projectId = useSlice((s) => s.projectId);
  const fullSlice = useSlice((s) => s.fullSlice);

  if (!palette) return null;

  return (
    <div className="flex flex-col gap-3">
      <button
        onClick={() => void fullSlice()}
        disabled={building}
        className="rounded-lg bg-neutral-900 px-5 py-2 font-medium text-white transition
          hover:bg-neutral-700 disabled:cursor-not-allowed disabled:bg-neutral-300"
      >
        {building ? t("plan.building") : regions ? t("plan.rebuild") : t("plan.build")}
      </button>

      {regions && projectId && (
        <div className="flex flex-wrap gap-2">
          {DOWNLOADS.map((d) => (
            <a
              key={d.kind}
              href={api.exportUrl(projectId, d.kind)}
              download
              className="rounded-md border border-neutral-300 bg-white px-3 py-1 text-sm text-neutral-700 hover:border-rose-300"
            >
              ↓ {t(d.key)}
            </a>
          ))}
        </div>
      )}

      <RegionInspector />
    </div>
  );
}
