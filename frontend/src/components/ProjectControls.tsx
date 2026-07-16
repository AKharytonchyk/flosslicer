import { useRef } from "react";
import { api } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";

// Save the current project (download .floss) or open a saved one (regenerates it).
export function ProjectControls() {
  const t = useT();
  const projectId = useSlice((s) => s.projectId);
  const openProjectFile = useSlice((s) => s.openProjectFile);
  const fileRef = useRef<HTMLInputElement>(null);

  return (
    <div className="flex items-center gap-2 text-sm">
      <a
        href={projectId ? api.projectFileUrl(projectId) : undefined}
        download="project.floss"
        aria-disabled={!projectId}
        className={`rounded-md border px-3 py-1 ${
          projectId
            ? "border-neutral-300 bg-white text-neutral-700 hover:border-rose-300"
            : "pointer-events-none border-neutral-200 text-neutral-300"
        }`}
      >
        {t("header.save")}
      </a>
      <button
        onClick={() => fileRef.current?.click()}
        className="rounded-md border border-neutral-300 bg-white px-3 py-1 text-neutral-700 hover:border-rose-300"
      >
        {t("header.open")}
      </button>
      <input
        ref={fileRef}
        type="file"
        accept=".floss,application/json"
        className="hidden"
        onChange={(e) => {
          const f = e.target.files?.[0];
          if (f) void openProjectFile(f);
          e.target.value = "";
        }}
      />
    </div>
  );
}
