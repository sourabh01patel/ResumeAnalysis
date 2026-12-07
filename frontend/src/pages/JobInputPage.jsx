import { useEffect, useState } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import { Sparkles, FileText, ArrowRight } from "lucide-react";
import { analysisApi, resumeApi } from "../api/client";
import { useToast } from "../context/ToastContext";
import LoadingSpinner from "../components/LoadingSpinner";

const JOB_TITLE_OPTIONS = [
  "Python Backend Engineer",
  "Senior Python Backend Engineer",
  "Full Stack Developer (React + FastAPI)",
  "Frontend React Developer",
  "Data Scientist / ML Engineer",
  "AI / NLP Engineer",
  "DevOps / Cloud Engineer",
  "Java / Spring Boot Developer",
  "Node.js Backend Developer",
  "Software Engineer",
];

export default function JobInputPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { addToast } = useToast();

  const [resumes, setResumes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [resumeId, setResumeId] = useState(searchParams.get("resumeId") || "");
  const [selectedRole, setSelectedRole] = useState(JOB_TITLE_OPTIONS[0]);
  const [customJobTitle, setCustomJobTitle] = useState("");
  const [jobDescription, setJobDescription] = useState("");
  const [analyzing, setAnalyzing] = useState(false);

  const jobTitle = selectedRole === "__custom__" ? customJobTitle : selectedRole;

  useEffect(() => {
    resumeApi
      .list()
      .then((res) => {
        setResumes(res.data);
        if (!resumeId && res.data.length > 0) {
          setResumeId(String(res.data[0].id));
        }
      })
      .catch(() => addToast("Failed to load your resumes.", "error"))
      .finally(() => setLoading(false));
  }, [addToast, resumeId]);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!resumeId) {
      addToast("Please select or upload a resume first.", "error");
      return;
    }
    if (jobDescription.trim().length < 30) {
      addToast("Please paste a longer job description (at least 30 characters).", "error");
      return;
    }

    setAnalyzing(true);
    try {
      const res = await analysisApi.analyze({
        resume_id: Number(resumeId),
        job_title: jobTitle.trim(),
        job_description: jobDescription.trim(),
      });
      addToast("Analysis complete!");
      navigate(`/results/${res.data.id}`);
    } catch (err) {
      addToast(err.response?.data?.detail || "Analysis failed.", "error");
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading your resumes..." />;

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Job Description Match</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Select an uploaded resume and paste the target job description to calculate compatibility.
        </p>
      </div>

      {resumes.length === 0 ? (
        <div className="card-surface p-10 text-center space-y-4">
          <FileText className="w-12 h-12 mx-auto text-slate-400" />
          <h2 className="font-bold text-lg">No resumes uploaded yet</h2>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Upload a PDF or DOCX resume before running a job match analysis.
          </p>
          <Link
            to="/upload"
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-brand-600 text-white text-sm font-semibold"
          >
            Upload Resume <ArrowRight className="w-4 h-4" />
          </Link>
        </div>
      ) : (
        <form onSubmit={handleAnalyze} className="card-surface p-6 sm:p-8 space-y-5">
          <div>
            <label className="block text-sm font-semibold mb-1.5">Select Resume</label>
            <select
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.filename} ({r.parsed_data?.technical_skills?.length || 0} skills)
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-sm font-semibold mb-1.5">Target Job Title</label>
            <select
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-brand-500"
            >
              {JOB_TITLE_OPTIONS.map((title) => (
                <option key={title} value={title}>
                  {title}
                </option>
              ))}
              <option value="__custom__">Other (Enter Custom Job Title)</option>
            </select>

            {selectedRole === "__custom__" && (
              <input
                type="text"
                required
                minLength={2}
                value={customJobTitle}
                onChange={(e) => setCustomJobTitle(e.target.value)}
                placeholder="Enter custom job title..."
                className="mt-2.5 w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            )}
          </div>

          <div>
            <label className="block text-sm font-semibold mb-1.5">Job Description</label>
            <textarea
              required
              rows={9}
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
              placeholder="Paste the full job description including responsibilities, required skills, and qualifications..."
              className="w-full px-3.5 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-950 focus:outline-none focus:ring-2 focus:ring-brand-500 text-sm"
            />
          </div>

          <button
            type="submit"
            disabled={analyzing}
            className="w-full inline-flex items-center justify-center gap-2 py-3 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold transition"
          >
            <Sparkles className="w-4 h-4" />
            {analyzing ? "Analyzing Resume..." : "Run AI Compatibility Analysis"}
          </button>
        </form>
      )}
    </div>
  );
}
