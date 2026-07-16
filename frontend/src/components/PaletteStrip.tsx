import { matchQualityKey, rgbCss, type PaletteCluster } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";

// Layer 2 of the preview: the palette strip = the shopping list. Each row can be
// overridden (swap thread / leave as fabric); the backend re-cuts instantly (US2).
export function PaletteStrip() {
  const t = useT();
  const palette = useSlice((s) => s.palette);
  if (!palette) return null;

  const clusters = [...palette.clusters].sort((a, b) => b.coverage - a.coverage);
  const collisionCount = palette.collisions.reduce((n, g) => n + g.length, 0);

  return (
    <div className="rounded-xl border border-neutral-200 bg-white p-4">
      <div className="mb-1 flex items-baseline justify-between">
        <h2 className="font-medium text-neutral-900">{t("threads.title")}</h2>
        <span className="text-sm text-neutral-500">
          {t("threads.distinct", {
            distinct: palette.distinct_count,
            requested: palette.requested_n,
          })}
        </span>
      </div>
      {palette.collisions.length > 0 && (
        <p className="mb-2 text-xs text-amber-600">
          {t("threads.collision", { n: collisionCount })}
        </p>
      )}
      <ul className="flex flex-col gap-1.5">
        {clusters.map((c) => (
          <Row key={c.id} cluster={c} />
        ))}
      </ul>
    </div>
  );
}

function Row({ cluster }: { cluster: PaletteCluster }) {
  const t = useT();
  const applyClusterThread = useSlice((s) => s.applyClusterThread);
  const applyClusterFabric = useSlice((s) => s.applyClusterFabric);
  const thread = cluster.thread_override ?? cluster.thread;
  const fabric = cluster.leave_as_fabric || !thread;

  const commitThread = (raw: string) => {
    const code = raw.trim();
    void applyClusterThread(cluster.id, code === "" ? null : code);
  };

  return (
    <li className="flex items-center gap-2 text-sm">
      <span
        className="h-6 w-6 shrink-0 rounded border border-black/10"
        style={{
          background: fabric
            ? "repeating-linear-gradient(45deg,#eee,#eee 3px,#ddd 3px,#ddd 6px)"
            : rgbCss(thread!.srgb),
        }}
      />
      <input
        aria-label={`thread code for cluster ${cluster.id}`}
        defaultValue={fabric ? "" : thread!.code}
        placeholder={t("threads.code")}
        disabled={fabric}
        onKeyDown={(e) => e.key === "Enter" && commitThread((e.target as HTMLInputElement).value)}
        onBlur={(e) => commitThread(e.target.value)}
        className="w-16 rounded border border-neutral-200 px-1 py-0.5 font-mono text-xs disabled:bg-neutral-100"
      />
      <span className="flex-1 truncate text-neutral-600">
        {fabric ? t("threads.fabricRow") : thread!.name}
      </span>
      <span className="w-12 text-right tabular-nums text-neutral-500">
        {(cluster.coverage * 100).toFixed(1)}%
      </span>
      {!fabric && (
        <span className="w-20 text-right text-xs text-neutral-400" title="match quality (estimate)">
          ΔE {cluster.match_delta_e?.toFixed(1)} · {t(`quality.${matchQualityKey(cluster.match_delta_e)}`)}
        </span>
      )}
      <label className="ml-1 flex items-center gap-1 text-xs text-neutral-500" title="leave as fabric">
        <input
          type="checkbox"
          checked={cluster.leave_as_fabric}
          onChange={(e) => void applyClusterFabric(cluster.id, e.target.checked)}
          className="accent-neutral-500"
        />
        {t("threads.fabric")}
      </label>
    </li>
  );
}
