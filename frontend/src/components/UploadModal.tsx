import { useState } from "react";
import { UploadCloud, X } from "lucide-react";
import { api } from "../api";

interface Props {
  pipelineId: string;
  onClose: () => void;
  onUploaded: (newPipelineId: string) => void;
}

export function UploadModal({ pipelineId, onClose, onUploaded }: Props) {
  const [file, setFile] = useState<File | null>(null);
  const [sourceSystem, setSourceSystem] = useState("PARTNER_CSV");
  const [createNew, setCreateNew] = useState(false);
  const [newName, setNewName] = useState("");
  const [autoHeal, setAutoHeal] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) {
      setError("Please select a CSV or Excel (.xlsx) file.");
      return;
    }
    setUploading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("file", file);
      form.append("source_system", sourceSystem);
      form.append("auto_heal", String(autoHeal));
      form.append("create_new_pipeline", String(createNew));
      form.append("new_pipeline_name", newName);
      const res = await api.uploadFile(form, pipelineId);
      onUploaded(res.pipeline_id);
      onClose();
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 backdrop-blur-xs flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-2xl bg-white border border-slate-200 shadow-xl overflow-hidden animate-slide-up">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-base font-bold text-slate-900">Upload Messy CSV / Excel</h3>
          <button onClick={onClose} className="p-1 rounded-lg hover:bg-slate-100 cursor-pointer">
            <X className="w-4 h-4 text-slate-500" />
          </button>
        </div>
        <form onSubmit={handleSubmit} className="p-5 space-y-4">
          <label className="flex flex-col items-center justify-center border-2 border-dashed border-slate-300 hover:border-indigo-400 rounded-2xl p-6 cursor-pointer bg-slate-50 transition">
            <UploadCloud className="w-8 h-8 text-indigo-600 mb-2" />
            <span className="text-sm font-semibold text-slate-800">{file ? file.name : "Choose a .csv or .xlsx file"}</span>
            <span className="text-xs text-slate-500 mt-1">The Recursive Brain will auto-map, clean, dedup & reconcile it.</span>
            <input
              type="file"
              accept=".csv,.xlsx,.xlsm"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
            />
          </label>

          <div>
            <label className="block text-xs font-semibold text-slate-700 mb-1">Source System Name</label>
            <input
              value={sourceSystem}
              onChange={(e) => setSourceSystem(e.target.value)}
              placeholder="e.g. HOSP_C or SALESFORCE"
              className="w-full text-sm rounded-xl border border-slate-200 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          </div>

          <label className="flex items-center gap-2 text-xs font-medium text-slate-700 cursor-pointer">
            <input type="checkbox" checked={createNew} onChange={(e) => setCreateNew(e.target.checked)} className="rounded" />
            Create a brand new pipeline for this file
          </label>

          {createNew && (
            <input
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="New pipeline name (e.g. Clinic C Claims)"
              className="w-full text-sm rounded-xl border border-slate-200 px-3 py-2 focus:outline-none focus:ring-2 focus:ring-indigo-200"
            />
          )}

          <label className="flex items-center gap-2 text-xs font-medium text-indigo-700 cursor-pointer">
            <input type="checkbox" checked={autoHeal} onChange={(e) => setAutoHeal(e.target.checked)} className="rounded" />
            Enable Recursive Auto-Heal Brain (loop until clean)
          </label>

          {error && <p className="text-xs text-rose-600 bg-rose-50 border border-rose-200 rounded-xl px-3 py-2">{error}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-600 hover:bg-slate-100 cursor-pointer">
              Cancel
            </button>
            <button
              type="submit"
              disabled={uploading}
              className="px-4 py-2 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-700 text-white disabled:opacity-50 cursor-pointer"
            >
              {uploading ? "Ingesting & Healing..." : "Upload & Run Brain"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
