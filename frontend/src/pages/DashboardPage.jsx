import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  FileText,
  BarChart3,
  Award,
  TrendingUp,
  ArrowRight,
  Lightbulb,
} from "lucide-react";
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  AreaChart,
  Area,
  CartesianGrid,
  Legend,
} from "recharts";
import { analysisApi } from "../api/client";
import LoadingSpinner from "../components/LoadingSpinner";
import { useToast } from "../context/ToastContext";
import { useTheme } from "../context/ThemeContext";

export default function DashboardPage() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const { addToast } = useToast();
  const { dark } = useTheme();

  const tooltipStyle = {
    backgroundColor: dark ? "#0f172a" : "#ffffff",
    borderColor: dark ? "#334155" : "#e2e8f0",
    borderRadius: "12px",
    color: dark ? "#f1f5f9" : "#0f172a",
    fontSize: "12px",
    boxShadow: "none",
  };

  useEffect(() => {
    analysisApi
      .dashboard()
      .then((res) => setStats(res.data))
      .catch(() => addToast("Failed to load dashboard data.", "error"))
      .finally(() => setLoading(false));
  }, [addToast]);

  if (loading) return <LoadingSpinner label="Loading your dashboard..." />;

  const statCards = [
    {
      label: "Uploaded Resumes",
      value: stats?.total_resumes ?? 0,
      icon: FileText,
      color: "text-brand-600 bg-brand-50 dark:bg-brand-600/15",
    },
    {
      label: "Total Analyses",
      value: stats?.total_analyses ?? 0,
      icon: BarChart3,
      color: "text-indigo-600 bg-indigo-50 dark:bg-indigo-600/15",
    },
    {
      label: "Average Match Score",
      value: `${stats?.average_score ?? 0}%`,
      icon: TrendingUp,
      color: "text-emerald-600 bg-emerald-50 dark:bg-emerald-600/15",
    },
    {
      label: "Highest Score",
      value: `${stats?.highest_score ?? 0}%`,
      icon: Award,
      color: "text-amber-600 bg-amber-50 dark:bg-amber-600/15",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Overview of your resume analyses, skill distribution, and match trends.
          </p>
        </div>
        <div className="flex gap-3">
          <Link
            to="/upload"
            className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-sm font-semibold hover:bg-slate-100 dark:hover:bg-slate-800 transition"
          >
            Upload Resume
          </Link>
          <Link
            to="/analyze"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-brand-600 hover:bg-brand-700 text-white text-sm font-semibold transition"
          >
            New Analysis
            <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      </div>

      {/* Stat Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map(({ label, value, icon: Icon, color }) => (
          <div key={label} className="card-surface p-5 flex items-center gap-4">
            <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color}`}>
              <Icon className="w-5 h-5" />
            </div>
            <div>
              <p className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</p>
              <p className="text-2xl font-bold mt-0.5">{value}</p>
            </div>
          </div>
        ))}
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card-surface p-5 sm:p-6">
          <h2 className="font-bold text-base mb-4">Match Score Trend</h2>
          {stats?.score_trend?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={stats.score_trend} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="overallGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#6366f1" stopOpacity={0.3} />
                      <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
                    </linearGradient>
                    <linearGradient id="skillsGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#10b981" stopOpacity={0.25} />
                      <stop offset="95%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} />
                  <XAxis dataKey="label" tick={{ fontSize: 11, fill: dark ? "#94a3b8" : "#64748b" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: dark ? "#94a3b8" : "#64748b" }} />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    cursor={{ stroke: "#6366f1", strokeWidth: 1, strokeDasharray: "3 3" }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Area
                    type="monotone"
                    dataKey="overall_score"
                    name="Overall Score"
                    stroke="#6366f1"
                    strokeWidth={2.5}
                    fill="url(#overallGrad)"
                    dot={{ r: 4, fill: "#6366f1" }}
                  />
                  <Area
                    type="monotone"
                    dataKey="skills_match"
                    name="Skills Match"
                    stroke="#10b981"
                    strokeWidth={2}
                    fill="url(#skillsGrad)"
                    dot={{ r: 4, fill: "#10b981" }}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-16 text-center">
              Run your first job match analysis to see score trends.
            </p>
          )}
        </div>

        <div className="card-surface p-5 sm:p-6">
          <h2 className="font-bold text-base mb-4">Top Extracted Technical Skills</h2>
          {stats?.skills_distribution?.length ? (
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={stats.skills_distribution} layout="vertical" margin={{ top: 4, right: 16, left: 4, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.15} horizontal={false} />
                  <XAxis
                    type="number"
                    allowDecimals={false}
                    tick={{ fontSize: 11, fill: dark ? "#94a3b8" : "#64748b" }}
                  />
                  <YAxis
                    dataKey="skill"
                    type="category"
                    width={115}
                    tick={{ fontSize: 11, fill: dark ? "#cbd5e1" : "#334155" }}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    cursor={{ fill: dark ? "rgba(99, 102, 241, 0.08)" : "rgba(99, 102, 241, 0.06)" }}
                  />
                  <Bar dataKey="count" name="Resumes" fill="#6366f1" radius={[0, 6, 6, 0]} barSize={18} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-16 text-center">
              Upload a resume to see your extracted skills distribution.
            </p>
          )}
        </div>
      </div>

      {/* Recent Analyses & Top Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 card-surface p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-bold text-base">Recent Analyses</h2>
            <Link to="/history" className="text-xs font-semibold text-brand-600 hover:underline">
              View All
            </Link>
          </div>
          {stats?.recent_analyses?.length ? (
            <div className="divide-y divide-slate-200 dark:divide-slate-800">
              {stats.recent_analyses.map((item) => (
                <Link
                  key={item.id}
                  to={`/results/${item.id}`}
                  className="py-3.5 flex items-center justify-between hover:bg-slate-50 dark:hover:bg-slate-800/40 px-2 rounded-lg transition"
                >
                  <div className="min-w-0">
                    <p className="font-semibold text-sm truncate">{item.job_title}</p>
                    <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                      {item.resume_filename} · {item.matched_skills_count} matched /{" "}
                      {item.missing_skills_count} missing
                    </p>
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-xs font-bold ${
                      item.overall_score >= 75
                        ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                        : item.overall_score >= 50
                        ? "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300"
                        : "bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300"
                    }`}
                  >
                    {item.overall_score}%
                  </span>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-8 text-center">No analyses yet.</p>
          )}
        </div>

        <div className="card-surface p-4 sm:p-6 border-2 border-red-300 dark:border-red-800/80 bg-red-50/30 dark:bg-red-950/20">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="flex items-center gap-2">
              <Lightbulb className="w-4 h-4 text-red-600" />
              <h2 className="font-bold text-base text-red-800 dark:text-red-200">
                Improvement Topics
              </h2>
            </div>
            <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded-full bg-red-600 text-white">
              Priority
            </span>
          </div>
          {stats?.top_recommendations?.length ? (
            <div className="space-y-3">
              {stats.top_recommendations.map((rec, idx) => (
                <div
                  key={idx}
                  className="p-3 rounded-xl bg-white dark:bg-slate-900 border-l-4 border-l-red-600 border border-red-200 dark:border-red-800/70"
                >
                  <p className="text-xs font-bold text-red-600 dark:text-red-400">
                    {rec.category} · {rec.priority}
                  </p>
                  <p className="text-sm font-semibold mt-0.5">{rec.title}</p>
                  <p className="text-xs text-slate-600 dark:text-slate-400 mt-1 line-clamp-3">
                    {rec.suggestion}
                  </p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500 py-8 text-center">
              Suggestions will appear after your first analysis.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}
