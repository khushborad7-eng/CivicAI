import React, { useState } from "react";
import { Film, ImagePlus, UploadCloud, X } from "lucide-react";

export function ImageUploader({
  files,
  onChange,
  multiple = true,
  label = "Upload Issue Photos (JPG, PNG, WEBP up to 10 MB)",
}: {
  files: File[];
  onChange: (files: File[]) => void;
  multiple?: boolean;
  label?: string;
}) {
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = (list: FileList | null) => {
    if (!list) return;
    const valid = Array.from(list).filter((f) =>
      ["image/jpeg", "image/png", "image/webp"].includes(f.type)
    );
    onChange(multiple ? [...files, ...valid] : valid.slice(0, 1));
  };

  return (
    <div className="space-y-3">
      <label
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragOver(false);
          handleFiles(e.dataTransfer.files);
        }}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed p-6 text-center transition-colors ${
          dragOver
            ? "border-[#2563EB] bg-blue-50/70 dark:bg-blue-950/30"
            : "border-slate-300 dark:border-slate-700 hover:border-[#2563EB]"
        }`}
      >
        <ImagePlus className="h-7 w-7 text-[#2563EB]" />
        <p className="mt-2 text-sm font-medium">{label}</p>
        <p className="mt-1 text-xs text-slate-500">Drag & drop or click to select</p>
        <input
          type="file"
          accept="image/jpeg,image/png,image/webp"
          multiple={multiple}
          className="hidden"
          onChange={(e) => handleFiles(e.target.files)}
        />
      </label>

      {files.length > 0 && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {files.map((f, idx) => (
            <div key={`${f.name}-${idx}`} className="relative overflow-hidden rounded-xl border border-slate-200 dark:border-slate-700">
              <img src={URL.createObjectURL(f)} alt={f.name} className="h-24 w-full object-cover" />
              <button
                type="button"
                onClick={() => onChange(files.filter((_, i) => i !== idx))}
                className="absolute right-1 top-1 rounded-full bg-black/70 p-1 text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function VideoUploader({
  file,
  onChange,
}: {
  file: File | null;
  onChange: (file: File | null) => void;
}) {
  const handleSelect = (list: FileList | null) => {
    if (!list || list.length === 0) return;
    const f = list[0];
    if (["video/mp4", "video/webm", "video/quicktime"].includes(f.type)) {
      onChange(f);
    }
  };

  return (
    <div className="space-y-3">
      <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-slate-300 dark:border-slate-700 p-5 text-center hover:border-[#06B6D4]">
        <Film className="h-6 w-6 text-[#06B6D4]" />
        <p className="mt-1.5 text-sm font-medium">Optional Video Evidence (MP4, WEBM, MOV up to 50 MB)</p>
        <input
          type="file"
          accept="video/mp4,video/webm,video/quicktime"
          className="hidden"
          onChange={(e) => handleSelect(e.target.files)}
        />
      </label>

      {file && (
        <div className="relative rounded-xl border border-slate-200 dark:border-slate-700 p-2">
          <video src={URL.createObjectURL(file)} controls className="max-h-48 w-full rounded-lg" />
          <button
            type="button"
            onClick={() => onChange(null)}
            className="mt-2 inline-flex items-center gap-1 text-xs text-red-600 hover:underline"
          >
            <X className="h-3.5 w-3.5" /> Remove video ({file.name})
          </button>
        </div>
      )}
    </div>
  );
}
