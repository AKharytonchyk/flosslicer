import { FILL_STYLES, type RegionSummary } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";

// US3: inspect each region (color/style/direction/stitch count) and override its
// fill style or nudge its direction — declaratively, never editing stitches.
export function RegionInspector() {
  const t = useT();
  const regions = useSlice((s) => s.regions);
  if (!regions) return null;

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4">
      <h2 className="mb-2 font-medium text-neutral-900">
        {t("regions.title", { n: regions.length })}
      </h2>
      <ul className="flex flex-col divide-y divide-neutral-100">
        {regions.map((r) => (
          <Row key={r.id} region={r} />
        ))}
      </ul>
    </div>
  );
}

function Row({ region }: { region: RegionSummary }) {
  const t = useT();
  const applyRegionStyle = useSlice((s) => s.applyRegionStyle);
  const applyRegionDirection = useSlice((s) => s.applyRegionDirection);

  return (
    <li className="flex flex-wrap items-center gap-2 py-2 text-sm">
      <span className="w-8 font-mono text-neutral-400">#{region.id}</span>
      <select
        value={region.fill_style ?? "long_and_short"}
        onChange={(e) => void applyRegionStyle(region.id, e.target.value)}
        className="rounded border border-neutral-300 px-1 py-0.5 text-xs"
      >
        {FILL_STYLES.map((s) => (
          <option key={s} value={s}>
            {t(`fill.${s}`)}
          </option>
        ))}
      </select>
      <label className="flex items-center gap-1 text-xs text-neutral-500">
        {t("regions.dir")}
        <input
          type="number"
          defaultValue={0}
          title="nudge direction (°)"
          onKeyDown={(e) =>
            e.key === "Enter" &&
            void applyRegionDirection(region.id, Number((e.target as HTMLInputElement).value))
          }
          onBlur={(e) => void applyRegionDirection(region.id, Number(e.target.value))}
          className="w-14 rounded border border-neutral-200 px-1 py-0.5"
        />
        <span className="tabular-nums text-neutral-400">
          {region.direction_deg != null ? `${region.direction_deg}°` : "—"}
        </span>
      </label>
      <span className="ml-auto text-xs text-neutral-400">
        {t("regions.units", { st: region.stitch_count, area: region.area_mm2 })}
      </span>
    </li>
  );
}
