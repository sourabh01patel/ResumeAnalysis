import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { UploadCloud, FileText, Trash2, ArrowRight, CheckCircle2 } from "lucide-react";
import { resumeApi } from "../api/client";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function UploadResumePage() {
  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [selectedFile, setSelectedFile] = useState(null);
  const { addToast } = useToast();

  const fetchResumes = useCallback(async () => {
    try {
      const res = await resumeApi.list();
      setResumes(res.data);
    } catch {
      addToast("Could not load resumes.", "error");
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    fetchResumes();
  }, [fetchResumes]);

  const handleUpload = async (file) => {
    if (!file) return;
    const ext = file.name.split(".").pop()?.toLowerCase();
    if (!["pdf", "docx"].includes(ext)) {
      addToast("Only PDF and DOCX files are supported.", "error");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      addToast("File size must be under 5 MB.", "error");
      return;
    }

    setSelectedFile(file.name);
    setUploading(true);
    try {
      await resumeApi.upload(file);
      addToast(`Uploaded and parsed "${file.name}" successfully!`);
      await fetchResumes();
    } catch (err) {
      addToast(err.response?.data?.detail || "Resume upload failed.", "error");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id, name) => {
    try {
      await resumeApi.remove(id);
      addToast(`Deleted "${name}" securely.`);
      setResumes((prev) => prev.filter((r) => r.id !== id));
    } catch {
      addToast("Failed to delete resume.", "error");
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Upload Resume</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Upload your resume in PDF or DOCX format (max 5 MB). Text-based PDFs work best.
        </p>
      </div>

      {/* Dropzone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragActive(false);
          const file = e.dataTransfer.files?.[0];
          if (file) handleUpload(file);
        }}
        className={`card-surface p-10 text-center border-2 border-dashed transition ${
          dragActive
            ? "border-brand-500 bg-brand-50/50 dark:bg-brand-600/10"
            : "border-slate-300 dark:border-slate-700"
        }`}
      >
        <UploadCloud className="w-12 h-12 mx-auto text-brand-600 mb-3" />
        <p className="font-semibold text-base">
          {uploading ? `Parsing ${selectedFile}...` : "Drag & drop your resume here"}
        </p>
        <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 mb-5">
          Supports PDF and DOCX up to 5 MB
        </p>
        <label className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold cursor-pointer transition">
          {uploading ? "Processing..." : "Browse File"}
          <input
            type="file"
            accept=".pdf,.docx"
            className="hidden"
            disabled={uploading}
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) handleUpload(file);
              e.target.value = "";
            }}
          />
        </label>
      </div>

      {/* Uploaded Resumes List */}
      <div className="card-surface p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-bold text-base">Your Uploaded Resumes ({resumes.length})</h2>
          {resumes.length > 0 && (
            <Link
              to="/analyze"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-brand-600 hover:underline"
            >
              Compare with Job Description <ArrowRight className="w-4 h-4" />
            </Link>
          )}
        </div>

        {loading ? (
          <LoadingSpinner label="Loading resumes..." />
        ) : resumes.length === 0 ? (
          <p className="text-sm text-slate-500 py-8 text-center">
            No resumes uploaded yet. Upload your first PDF or DOCX above.
          </p>
        ) : (
          <div className="space-y-3">
            {resumes.map((r) => (
              <div
                key={r.id}
                className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
              >
                <div className="flex items-start gap-3 min-w-0">
                  <div className="w-10 h-10 rounded-xl bg-brand-50 dark:bg-brand-600/15 text-brand-600 flex items-center justify-center shrink-0">
                    <FileText className="w-5 h-5" />
                  </div>
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <p className="font-semibold text-sm truncate">{r.filename}</p>
                      <span className="text-[11px] uppercase px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-semibold">
                        {r.file_type}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
                      {(r.file_size / 1024).toFixed(1)} KB ·{" "}
                      {r.parsed_data?.technical_skills?.length || 0} technical skills detected
                    </p>
                    {r.parsed_data?.technical_skills?.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {r.parsed_data.technical_skills.slice(0, 6).map((skill) => (
                          <span
                            key={skill}
                            className="inline-flex items-center gap-1 text-[11px] px-2 py-0.5 rounded-md bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300"
                          >
                            <CheckCircle2 className="w-3 h-3" />
                            {skill}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    to={`/analyze?resumeId=${r.id}`}
                    className="px-3.5 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold transition"
                  >
                    Analyze
                  </Link>
                  <button
                    onClick={() => handleDelete(r.id, r.filename)}
                    className="p-2 rounded-xl text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/40 transition"
                    aria-label={`Delete ${r.filename}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
