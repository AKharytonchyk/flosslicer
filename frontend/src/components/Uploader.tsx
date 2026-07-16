import { useCallback } from "react";
import { useDropzone } from "react-dropzone";
import { api } from "../api/client";
import { useT } from "../i18n";
import { useSlice } from "../store";

export function Uploader() {
  const t = useT();
  const sourceName = useSlice((s) => s.sourceName);
  const setProject = useSlice((s) => s.setProject);
  const setPalette = useSlice((s) => s.setPalette);
  const setPreviewUrl = useSlice((s) => s.setPreviewUrl);
  const setError = useSlice((s) => s.setError);

  const onDrop = useCallback(
    async (files: File[]) => {
      const file = files[0];
      if (!file) return;
      setError(null);
      try {
        const { project_id } = await api.createProject(file);
        setProject(project_id, file.name);
        setPalette(null);
        setPreviewUrl(null);
      } catch (e) {
        setError(`upload failed: ${String(e)}`);
      }
    },
    [setProject, setPalette, setPreviewUrl, setError],
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "image/*": [] },
    multiple: false,
  });

  return (
    <div
      {...getRootProps()}
      className={`cursor-pointer rounded-xl border-2 border-dashed p-6 text-center transition
        ${isDragActive ? "border-rose-400 bg-rose-50" : "border-neutral-300 bg-white hover:border-rose-300"}`}
    >
      <input {...getInputProps()} />
      <p className="text-sm text-neutral-600">
        {sourceName ? t("uploader.replace", { name: sourceName }) : t("uploader.drop")}
      </p>
    </div>
  );
}
