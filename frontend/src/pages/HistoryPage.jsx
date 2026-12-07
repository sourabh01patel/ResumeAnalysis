import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Trash2, Eye, Search, FileDown } from "lucide-react";
import { analysisApi } from "../api/client";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

export default function HistoryPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [query, setQuery] = useState("");
  const { addToast } = useToast();

  const loadHistory = useCallback(async () => {
    try {
      const res = await analysisApi.history();
      setItems(res.data);
    } catch {
      addToast("Failed to load analysis history.", "error");
    } finally {
      setLoading(false);
    }
  }, [addToast]);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleDelete = async (id) => {
    try {
      await analysisApi.remove(id);
      setItems((prev) => prev.filter((item) => item.id !== id));
      addToast("Analysis deleted.");
    } catch {
      addToast("Could not delete analysis.", "error");
    }
  };

  const handlePdf = async (id) => {
    try {
      const res = await analysisApi.downloadPdf(id);
      const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", `resume_analysis_${id}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      addToast("PDF export failed.", "error");
    }
  };

  const filtered = items.filter(
    (i) =>
      i.job_title.toLowerCase().includes(query.toLowerCase()) ||
      i.resume_filename.toLowerCase().includes(query.toLowerCase())
  );

  if (loading) return <LoadingSpinner label="Loading history..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Analysis History</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Review past resume comparisons, download PDFs, or remove old records.
          </p>
        </div>

        <div className="relative w-full sm:w-72">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter by job or filename..."
            className="w-full pl-9 pr-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      <div className="card-surface overflow-hidden">
        {filtered.length === 0 ? (
          <div className="p-10 text-center text-sm text-slate-500">
            No matching analysis records found.
          </div>
        ) : (
          <>
            {/* Mobile Card View */}
            <div className="md:hidden divide-y divide-slate-200 dark:divide-slate-800">
              {filtered.map((item) => (
                <div key={item.id} className="p-4 space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <p className="font-semibold text-sm truncate">{item.job_title}</p>
                      <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                        {item.resume_filename}
                      </p>
                    </div>
                    <span className="px-2.5 py-1 rounded-full text-xs font-bold bg-brand-50 dark:bg-brand-600/20 text-brand-700 dark:text-brand-200 shrink-0">
                      {item.overall_score}%
                    </span>
                  </div>
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>Skills: {item.skills_match_score}%</span>
                    <span>{new Date(item.created_at).toLocaleDateString()}</span>
                  </div>
                  <div className="flex items-center gap-2 pt-1">
                    <Link
                      to={`/results/${item.id}`}
                      className="flex-1 text-center py-2 rounded-xl bg-brand-600 text-white text-xs font-semibold"
                    >
                      View Report
                    </Link>
                    <button
                      onClick={() => handlePdf(item.id)}
                      className="p-2 rounded-xl border border-slate-200 dark:border-slate-700"
                      title="Download PDF"
                    >
                      <FileDown className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(item.id)}
                      className="p-2 rounded-xl text-rose-600 border border-rose-200 dark:border-rose-900"
                      title="Delete"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            {/* Desktop Table View */}
            <div className="hidden md:block overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 dark:bg-slate-800/60 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="px-5 py-3.5">Job Title</th>
                    <th className="px-5 py-3.5">Resume</th>
                    <th className="px-5 py-3.5">Overall Score</th>
                    <th className="px-5 py-3.5">Skills Match</th>
                    <th className="px-5 py-3.5">Date</th>
                    <th className="px-5 py-3.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                  {filtered.map((item) => (
                    <tr key={item.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/30">
                      <td className="px-5 py-4 font-semibold">{item.job_title}</td>
                      <td className="px-5 py-4 text-slate-600 dark:text-slate-400">
                        {item.resume_filename}
                      </td>
                      <td className="px-5 py-4">
                        <span className="font-bold text-brand-600 dark:text-brand-400">
                          {item.overall_score}%
                        </span>
                      </td>
                      <td className="px-5 py-4">{item.skills_match_score}%</td>
                      <td className="px-5 py-4 text-xs text-slate-500">
                        {new Date(item.created_at).toLocaleDateString()}
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex items-center justify-end gap-2">
                          <Link
                            to={`/results/${item.id}`}
                            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-brand-600"
                            title="View Report"
                          >
                            <Eye className="w-4 h-4" />
                          </Link>
                          <button
                            onClick={() => handlePdf(item.id)}
                            className="p-2 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300"
                            title="Download PDF"
                          >
                            <FileDown className="w-4 h-4" />
                          </button>
                          <button
                            onClick={() => handleDelete(item.id)}
                            className="p-2 rounded-lg hover:bg-rose-50 dark:hover:bg-rose-950/40 text-rose-600"
                            title="Delete"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
