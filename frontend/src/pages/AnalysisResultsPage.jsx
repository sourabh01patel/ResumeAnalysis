import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  FileDown,
  CheckCircle2,
  XCircle,
  Sparkles,
  Info,
  ArrowLeft,
  User,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import { analysisApi } from "../api/client";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";
import ScoreGauge from "../components/ScoreGauge";
import ResumeCoachWorkspace from "../components/ResumeCoachWorkspace";

export default function AnalysisResultsPage() {
  const { id } = useParams();
  const { addToast } = useToast();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    analysisApi
      .get(id)
      .then((res) => setData(res.data))
      .catch(() => addToast("Failed to load analysis report.", "error"))
      .finally(() => setLoading(false));
  }, [id, addToast]);

  const handleDownloadPdf = async () => {
    setDownloading(true);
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
      addToast("PDF report downloaded!");
    } catch {
      addToast("Failed to download PDF report.", "error");
    } finally {
      setDownloading(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading analysis report..." />;
  if (!data) {
    return (
      <div className="card-surface p-8 text-center">
        <p className="font-semibold">Analysis report not found.</p>
        <Link to="/history" className="text-brand-600 text-sm hover:underline mt-2 inline-block">
          Back to History
        </Link>
      </div>
    );
  }

  const metricChartData = [
    { name: "Skills (45%)", score: data.skills_match_score },
    { name: "Semantic (25%)", score: data.semantic_similarity_score },
    { name: "Keywords (15%)", score: data.keyword_coverage_score },
    { name: "Experience (15%)", score: data.experience_score },
  ];

  const parsed = data.parsed_resume || {};

  return (
    <div className="space-y-5 sm:space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="min-w-0">
          <Link
            to="/history"
            className="inline-flex items-center gap-1 text-xs font-semibold text-slate-500 hover:text-brand-600 mb-1"
          >
            <ArrowLeft className="w-3.5 h-3.5" /> Back to History
          </Link>
          <h1 className="text-xl sm:text-2xl font-bold tracking-tight break-words">{data.job_title}</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400 truncate">
            Resume: <span className="font-medium">{data.resume_filename}</span>
          </p>
        </div>
        <button
          onClick={handleDownloadPdf}
          disabled={downloading}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white text-sm font-semibold transition shrink-0"
        >
          <FileDown className="w-4 h-4" />
          {downloading ? "Generating PDF..." : "Download PDF Report"}
        </button>
      </div>

      {/* Disclaimer */}
      <div className="p-3.5 sm:p-4 rounded-xl bg-indigo-50 dark:bg-indigo-950/40 border border-indigo-200 dark:border-indigo-900 flex items-start gap-3 text-xs text-indigo-900 dark:text-indigo-200">
        <Info className="w-4 h-4 shrink-0 mt-0.5" />
        <span>{data.disclaimer}</span>
      </div>

      {/* Direct Red-Highlighted Improvement Topics */}
      {(data.missing_skills.length > 0 || data.weaknesses.length > 0 || data.recommendations.length > 0) && (
        <div className="rounded-2xl border-2 border-red-400 dark:border-red-700 bg-red-50/90 dark:bg-red-950/40 p-4 sm:p-6 shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center justify-center w-7 h-7 rounded-lg bg-red-600 text-white">
                <XCircle className="w-4 h-4" />
              </span>
              <h2 className="font-bold text-base sm:text-lg text-red-800 dark:text-red-200">
                Priority Improvement Topics — Action Needed
              </h2>
            </div>
            <span className="px-2.5 py-1 rounded-full text-[11px] font-bold uppercase tracking-wide bg-red-600 text-white">
              Direct Suggestions
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.recommendations.map((rec, idx) => (
              <div
                key={idx}
                className="p-3.5 sm:p-4 rounded-xl bg-white dark:bg-slate-900 border-l-4 border-l-red-600 border border-red-200 dark:border-red-800/80 shadow-xs"
              >
                <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <span className="inline-flex items-center px-2 py-0.5 rounded-md bg-red-100 dark:bg-red-900/60 text-red-700 dark:text-red-200 text-xs font-bold">
                    {rec.category}
                  </span>
                  <span
                    className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                      rec.priority === "High"
                        ? "bg-red-600 text-white"
                        : "bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-300"
                    }`}
                  >
                    {rec.priority} Priority
                  </span>
                </div>
                <h3 className="font-bold text-sm text-red-700 dark:text-red-300">{rec.title}</h3>
                <p className="text-xs sm:text-sm text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
                  {rec.suggestion}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Top Score & Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="card-surface p-6 flex flex-col items-center justify-center gap-4">
          <ScoreGauge score={data.overall_score} label="Overall Fit" size={160} />
          <div className="w-full space-y-2 pt-2">
            {[
              ["Skills Match", data.skills_match_score],
              ["Semantic Fit", data.semantic_similarity_score],
              ["Keyword Coverage", data.keyword_coverage_score],
              ["Experience & Structure", data.experience_score],
            ].map(([label, val]) => (
              <div key={label}>
                <div className="flex justify-between text-xs font-medium mb-1">
                  <span>{label}</span>
                  <span>{val}%</span>
                </div>
                <div className="w-full h-2 rounded-full bg-slate-200 dark:bg-slate-800 overflow-hidden">
                  <div
                    className="h-full bg-brand-600 rounded-full"
                    style={{ width: `${Math.min(100, val)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-2 card-surface p-4 sm:p-6 flex flex-col justify-between gap-4">
          <div>
            <h2 className="font-bold text-base mb-4">Transparent Score Breakdown</h2>
            <div className="h-60">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={metricChartData}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.2} />
                  <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                  <Tooltip />
                  <Bar dataKey="score" name="Score (%)" fill="#4f46e5" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          {data.score_breakdown?.formula_explanation && (
            <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 text-xs text-slate-700 dark:text-slate-300">
              <span className="font-bold text-slate-900 dark:text-slate-100 block mb-1">
                Scoring Methodology
              </span>
              <span className="font-mono">{data.score_breakdown.formula_explanation}</span>
              {data.score_breakdown.total_required_skills > 0 && (
                <span className="block mt-1 text-slate-500 dark:text-slate-400">
                  Skills Match: {data.score_breakdown.matched_skills_count} of{" "}
                  {data.score_breakdown.total_required_skills} required skills matched · Engine:{" "}
                  {data.score_breakdown.similarity_engine}
                </span>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Matched & Missing Skills */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card-surface p-6">
          <div className="flex items-center gap-2 mb-3">
            <CheckCircle2 className="w-5 h-5 text-emerald-500" />
            <h2 className="font-bold text-base">
              Matched Skills ({data.matched_skills.length})
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {data.matched_skills.length ? (
              data.matched_skills.map((skill) => (
                <span
                  key={skill}
                  className="px-3 py-1 rounded-lg bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 text-xs font-semibold"
                >
                  {skill}
                </span>
              ))
            ) : (
              <p className="text-sm text-slate-500">No direct skill matches detected.</p>
            )}
          </div>
        </div>

        <div className="card-surface p-4 sm:p-6 border-2 border-red-300 dark:border-red-800/80 bg-red-50/40 dark:bg-red-950/20">
          <div className="flex items-center gap-2 mb-3">
            <XCircle className="w-5 h-5 text-red-600" />
            <h2 className="font-bold text-base text-red-700 dark:text-red-300">
              Missing Skills ({data.missing_skills.length})
            </h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {data.missing_skills.length ? (
              data.missing_skills.map((skill) => (
                <span
                  key={skill}
                  className="px-3 py-1 rounded-lg bg-red-600 text-white text-xs font-semibold shadow-xs"
                >
                  + {skill}
                </span>
              ))
            ) : (
              <p className="text-sm text-emerald-600 font-medium">
                All detected job skills are present on your resume!
              </p>
            )}
          </div>
        </div>
      </div>

      {/* Partially Matched Skills (Yellow) */}
      {data.partial_skills?.length > 0 && (
        <div className="card-surface p-4 sm:p-6 border-2 border-amber-300 dark:border-amber-700/80 bg-amber-50/40 dark:bg-amber-950/20">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
            <h2 className="font-bold text-base text-amber-800 dark:text-amber-200">
              Partially Matched / Related Skills ({data.partial_skills.length})
            </h2>
            <span className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full bg-amber-200 dark:bg-amber-900/60 text-amber-900 dark:text-amber-200">
              Related, Not Equivalent
            </span>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.partial_skills.map((item, idx) => (
              <div
                key={idx}
                className="p-3 rounded-xl bg-white dark:bg-slate-900 border-l-4 border-l-amber-500 border border-amber-200 dark:border-amber-800/70 text-xs sm:text-sm"
              >
                <div className="font-semibold text-amber-800 dark:text-amber-200">
                  Required: <span className="underline">{item.required}</span> · Found:{" "}
                  <span>{item.related_found}</span>
                </div>
                <p className="text-xs text-slate-600 dark:text-slate-400 mt-1">{item.reason}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Strengths & Weaknesses */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="card-surface p-4 sm:p-6">
          <h2 className="font-bold text-base mb-3">Resume Strengths</h2>
          <ul className="space-y-2 text-sm text-slate-700 dark:text-slate-300">
            {data.strengths.map((s, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                <span>{s}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="card-surface p-4 sm:p-6 border-2 border-red-300 dark:border-red-800/80 bg-red-50/40 dark:bg-red-950/20">
          <h2 className="font-bold text-base mb-3 text-red-700 dark:text-red-300">
            Areas to Improve (Red-Flagged)
          </h2>
          <ul className="space-y-2.5 text-sm text-slate-800 dark:text-slate-200">
            {data.weaknesses.map((w, idx) => (
              <li
                key={idx}
                className="flex items-start gap-2 p-2.5 rounded-lg bg-red-100/80 dark:bg-red-950/50 border border-red-200 dark:border-red-800"
              >
                <XCircle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                <span>{w}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* AI Recommendations */}
      <div className="card-surface p-6">
        <div className="flex items-center gap-2 mb-4">
          <Sparkles className="w-5 h-5 text-brand-600" />
          <h2 className="font-bold text-base">Actionable Recommendations</h2>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {data.recommendations.map((rec, idx) => (
            <div
              key={idx}
              className="p-4 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/40"
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-xs font-bold text-brand-600 dark:text-brand-400">
                  {rec.category}
                </span>
                <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-slate-200 dark:bg-slate-700">
                  {rec.priority}
                </span>
              </div>
              <h3 className="font-semibold text-sm">{rec.title}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 leading-relaxed">
                {rec.suggestion}
              </p>
            </div>
          ))}
        </div>
      </div>

      {/* Extracted Resume Profile & Categorized Skills */}
      <div className="card-surface p-4 sm:p-6 space-y-5">
        <div className="flex items-center gap-2">
          <User className="w-5 h-5 text-slate-500" />
          <h2 className="font-bold text-base">Extracted Resume Profile & Skills</h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-sm">
          <div>
            <p className="text-xs text-slate-500">Candidate Name</p>
            <p className="font-semibold">{parsed.candidate_name || "Not detected"}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Email</p>
            <p className="font-semibold break-all">{parsed.email || "Not detected"}</p>
          </div>
          <div>
            <p className="text-xs text-slate-500">Estimated Experience</p>
            <p className="font-semibold">
              {parsed.estimated_years_experience ? `${parsed.estimated_years_experience} years` : "N/A"}
            </p>
          </div>
        </div>

        {data.extracted_resume_skills?.length > 0 && (
          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 space-y-3">
            <p className="text-xs font-bold uppercase tracking-wider text-slate-500">
              All Extracted Resume Skills ({data.extracted_resume_skills.length})
            </p>
            <div className="flex flex-wrap gap-1.5">
              {data.extracted_resume_skills.map((skill) => (
                <span
                  key={skill}
                  className="px-2.5 py-1 rounded-lg bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-medium"
                >
                  {skill}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Same-Platform Resume Editor & AI Coach Chatbot */}
      <ResumeCoachWorkspace
        resumeId={data.resume_id}
        analysisId={data.id}
        jobTitle={data.job_title}
        overallScore={data.overall_score}
        onAnalysisUpdated={(updated) => setData(updated)}
      />
    </div>
  );
}
