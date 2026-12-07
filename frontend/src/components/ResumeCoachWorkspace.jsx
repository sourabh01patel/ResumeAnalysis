import { useEffect, useRef, useState } from "react";
import {
  Bot,
  Send,
  Save,
  RefreshCw,
  PlusCircle,
  Edit3,
  Sparkles,
} from "lucide-react";
import { analysisApi, chatApi, resumeApi } from "../api/client";
import { useToast } from "../context/ToastContext";

const QUICK_PROMPTS = [
  "How do I improve my score?",
  "Draft a Professional Summary",
  "Fix missing skills & keywords",
  "Improve my project bullets",
];

function FormattedText({ text }) {
  const parts = String(text || "").split(/(\*\*[^*]+\*\*)/g);
  return (
    <>
      {parts.map((part, i) =>
        part.startsWith("**") && part.endsWith("**") ? (
          <strong key={i} className="font-semibold">
            {part.slice(2, -2)}
          </strong>
        ) : (
          <span key={i}>{part}</span>
        )
      )}
    </>
  );
}

export default function ResumeCoachWorkspace({
  resumeId,
  analysisId,
  jobTitle,
  overallScore,
  onAnalysisUpdated,
}) {
  const { addToast } = useToast();
  const [resumeText, setResumeText] = useState("");
  const [loadingResume, setLoadingResume] = useState(true);
  const [saving, setSaving] = useState(false);

  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: `Hi! I'm your **ResumeIQ Coach**. Your current score for **${jobTitle}** is **${overallScore}%**. Ask me how to raise your score, or click a quick prompt below—then edit your resume on the left and click **Save & Re-Calculate Score**!`,
      snippets: [],
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const chatEndRef = useRef(null);

  useEffect(() => {
    resumeApi
      .get(resumeId)
      .then((res) => setResumeText(res.data.extracted_text || ""))
      .catch(() => addToast("Could not load resume text for editing.", "error"))
      .finally(() => setLoadingResume(false));
  }, [resumeId, addToast]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const handleSaveAndRecalculate = async () => {
    if (resumeText.trim().length < 40) {
      addToast("Resume text must be at least 40 characters.", "error");
      return;
    }
    setSaving(true);
    try {
      await resumeApi.updateText(resumeId, resumeText);
      const res = await analysisApi.reanalyze(analysisId);
      onAnalysisUpdated(res.data);
      addToast(`Resume saved! New compatibility score: ${res.data.overall_score}%`);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `Updated! Your new compatibility score for **${jobTitle}** is **${res.data.overall_score}%** (Skills Match: ${res.data.skills_match_score}%).`,
          snippets: [],
        },
      ]);
    } catch (err) {
      addToast(err.response?.data?.detail || "Failed to save and re-analyze.", "error");
    } finally {
      setSaving(false);
    }
  };

  const sendMessage = async (textToSend) => {
    const trimmed = (textToSend ?? input).trim();
    if (!trimmed || sending) return;

    const userMsg = { role: "user", content: trimmed };
    setMessages((prev) => [...prev, userMsg]);
    if (!textToSend) setInput("");
    setSending(true);

    try {
      const historyPayload = messages
        .slice(-6)
        .map((m) => ({ role: m.role, content: m.content }));
      const res = await chatApi.assist({
        resume_id: resumeId,
        analysis_id: analysisId,
        message: trimmed,
        history: historyPayload,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: res.data.reply,
          snippets: res.data.suggested_snippets || [],
        },
      ]);
    } catch {
      addToast("Chatbot could not respond right now.", "error");
    } finally {
      setSending(false);
    }
  };

  const handleInsertSnippet = (snippetContent) => {
    setResumeText((prev) => `${snippetContent}\n\n${prev}`);
    addToast("Inserted snippet at top of Resume Editor! Review & click Save & Re-Calculate.");
  };

  return (
    <div className="card-surface p-4 sm:p-6 border-2 border-brand-200 dark:border-brand-800/70">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-5">
        <div className="flex items-center gap-2.5">
          <div className="w-9 h-9 rounded-xl bg-brand-600 text-white flex items-center justify-center shrink-0">
            <Sparkles className="w-5 h-5" />
          </div>
          <div>
            <h2 className="font-bold text-base sm:text-lg">
              Edit Resume & AI Score Coach
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Chat for tailored improvements, edit your resume directly, and re-calculate your score live.
            </p>
          </div>
        </div>

        <button
          onClick={handleSaveAndRecalculate}
          disabled={saving || loadingResume}
          className="w-full sm:w-auto inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-600 hover:bg-emerald-700 disabled:opacity-60 text-white text-sm font-semibold transition shrink-0"
        >
          {saving ? (
            <>
              <RefreshCw className="w-4 h-4 animate-spin" /> Re-calculating...
            </>
          ) : (
            <>
              <Save className="w-4 h-4" /> Save & Re-Calculate Score
            </>
          )}
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Left: Live Resume Editor */}
        <div className="flex flex-col">
          <div className="flex items-center justify-between mb-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600 dark:text-slate-300">
              <Edit3 className="w-3.5 h-3.5 text-brand-600" />
              Resume Text Editor
            </span>
            <span className="text-[11px] text-slate-400">
              {resumeText.length} chars
            </span>
          </div>
          <textarea
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
            disabled={loadingResume}
            rows={16}
            placeholder={loadingResume ? "Loading resume text..." : "Edit your resume content here..."}
            className="w-full flex-1 p-3.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-xs leading-relaxed focus:outline-none focus:ring-2 focus:ring-brand-500 resize-y min-h-[340px]"
          />
        </div>

        {/* Right: AI Resume Coach Chatbot */}
        <div className="flex flex-col rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-950/60 overflow-hidden min-h-[460px] max-h-[540px]">
          <div className="px-4 py-2.5 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 flex items-center gap-2 shrink-0">
            <Bot className="w-4 h-4 text-brand-600" />
            <span className="text-xs font-bold">ResumeIQ AI Coach</span>
          </div>

          <div className="flex-1 overflow-y-auto p-3.5 space-y-3">
            {messages.map((m, idx) => (
              <div
                key={idx}
                className={`flex flex-col ${
                  m.role === "user" ? "items-end" : "items-start"
                }`}
              >
                <div
                  className={`max-w-[92%] rounded-2xl px-3.5 py-2.5 text-xs sm:text-sm leading-relaxed whitespace-pre-line ${
                    m.role === "user"
                      ? "bg-brand-600 text-white rounded-br-sm"
                      : "bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-200 rounded-bl-sm"
                  }`}
                >
                  <FormattedText text={m.content} />
                </div>

                {m.snippets?.length > 0 && (
                  <div className="mt-2 space-y-2 w-full">
                    {m.snippets.map((snip, sIdx) => (
                      <div
                        key={sIdx}
                        className="p-3 rounded-xl bg-white dark:bg-slate-900 border border-brand-200 dark:border-brand-800 text-xs space-y-2"
                      >
                        <div className="flex flex-wrap items-center justify-between gap-2">
                          <span className="font-bold text-brand-600 dark:text-brand-400">
                            {snip.section}: {snip.title}
                          </span>
                          <button
                            type="button"
                            onClick={() => handleInsertSnippet(snip.content)}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-brand-600 hover:bg-brand-700 text-white font-semibold text-[11px] shrink-0"
                          >
                            <PlusCircle className="w-3 h-3" /> Insert into Editor
                          </button>
                        </div>
                        <pre className="whitespace-pre-wrap break-words font-mono text-[11px] text-slate-600 dark:text-slate-300 bg-slate-50 dark:bg-slate-950 p-2.5 rounded-lg">
                          {snip.content}
                        </pre>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="text-xs text-slate-400 italic px-2">Coach is thinking...</div>
            )}
            <div ref={chatEndRef} />
          </div>

          {/* Quick Prompts (wrap cleanly, no horizontal scrollbar) */}
          <div className="px-3 py-2 border-t border-slate-200 dark:border-slate-800 flex flex-wrap gap-1.5 bg-white/60 dark:bg-slate-900/60 shrink-0">
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => sendMessage(q)}
                disabled={sending}
                className="px-2.5 py-1 rounded-full border border-slate-300 dark:border-slate-700 text-[11px] font-medium hover:bg-brand-50 dark:hover:bg-brand-950/50 hover:border-brand-400 transition"
              >
                {q}
              </button>
            ))}
          </div>

          {/* Input Bar */}
          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-2.5 bg-white dark:bg-slate-900 border-t border-slate-200 dark:border-slate-800 flex items-center gap-2"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask how to improve your score..."
              className="flex-1 px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="p-2.5 rounded-xl bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white transition"
              aria-label="Send message"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
