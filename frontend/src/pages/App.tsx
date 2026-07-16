import { useEffect, useState } from "react";
import { api, type Capabilities } from "../api/client";
import { AssistPanel } from "../components/AssistPanel";
import { ColorPanel } from "../components/ColorPanel";
import { PaletteStrip } from "../components/PaletteStrip";
import { Preview } from "../components/Preview";
import { ProjectControls } from "../components/ProjectControls";
import { SizeThreadControls } from "../components/SizeThreadControls";
import { SliceButton } from "../components/SliceButton";
import { StitchPlanPanel } from "../components/StitchPlanPanel";
import { LangToggle } from "../components/LangToggle";
import { Uploader } from "../components/Uploader";
import { useT } from "../i18n";
import { useSlice } from "../store";

// The US1 slice loop: upload → size/thread/N → Slice → flat preview + palette strip.
// This shell only calls the API and renders (Constitution Principle II).
export default function App() {
  const [caps, setCaps] = useState<Capabilities | null>(null);
  const error = useSlice((s) => s.error);
  const projectId = useSlice((s) => s.projectId);
  const t = useT();

  useEffect(() => {
    api.capabilities().then(setCaps).catch(() => setCaps(null));
  }, []);

  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900">
      <header className="flex items-center justify-between border-b border-neutral-200 bg-white px-6 py-4">
        <div>
          <h1 className="text-xl font-semibold">
            <span className="text-rose-600">✦ flosslicer</span>
          </h1>
          <p className="text-sm text-neutral-500">{t("app.tagline")}</p>
        </div>
        <div className="flex items-center gap-3">
          <LangToggle />
          <ProjectControls />
        </div>
      </header>

      <main className="mx-auto grid max-w-5xl gap-6 p-6 lg:grid-cols-2">
        <section className="flex flex-col gap-4">
          <Uploader />
          <div className="rounded-xl border border-neutral-200 bg-white p-4">
            <SizeThreadControls />
            <div className="mt-4 flex items-center gap-3">
              <SliceButton />
              {!projectId && (
                <span className="text-sm text-neutral-400">{t("app.uploadToStart")}</span>
              )}
            </div>
          </div>
          {error && (
            <p className="rounded-lg bg-red-50 px-4 py-2 text-sm text-red-700">{error}</p>
          )}
          <ColorPanel />
          <PaletteStrip />
          <AssistPanel caps={caps} />
          <StitchPlanPanel />
        </section>

        <section className="flex flex-col gap-2 lg:sticky lg:top-6 lg:self-start">
          <Preview />
        </section>
      </main>

      <footer className="px-6 py-4 text-center text-xs text-neutral-400">
        {caps
          ? `tier: ${caps.tier} · device: ${caps.device} · ML ${
              caps.ml_available ? t("footer.mlAvailable") : t("footer.mlOff")
            }`
          : t("footer.offline")}
      </footer>
    </div>
  );
}
