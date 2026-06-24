import { ClipboardCheck } from "lucide-react";

export default function CheckSuitePanel({ suite, running, onRun }) {
  return (
    <div className="glass-card p-5">
      <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.22em] text-success">
            <ClipboardCheck className="h-4 w-4" />
            KIEM_TRA.md
          </p>
          <h2 className="mt-2 text-2xl font-semibold tracking-[-0.03em]">Evaluation prompts</h2>
        </div>
        <button
          onClick={onRun}
          disabled={running}
          className="rounded-full bg-success px-4 py-2 text-sm font-semibold text-canvas transition hover:translate-y-[-1px] disabled:cursor-wait disabled:opacity-60"
        >
          {running ? "Running suite" : "Run suite"}
        </button>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        <Stat label="Total" value={suite?.total ?? "-"} />
        <Stat label="Passed" value={suite?.passed ?? "-"} tone="success" />
        <Stat label="Review" value={suite?.failed ?? "-"} tone="warning" />
      </div>

      <div className="mt-5 grid gap-3 lg:grid-cols-2">
        {(suite?.results || []).map((item) => (
          <div key={item.id} className="rounded-2xl border border-white/10 bg-white/[0.035] p-4">
            <div className="flex items-start justify-between gap-3">
              <h3 className="text-sm font-semibold leading-5">{item.id}. {item.title}</h3>
              <span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${item.errors.length ? "bg-warning/10 text-warning" : "bg-success/10 text-success"}`}>
                {item.errors.length ? "Review" : "Pass"}
              </span>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-2 text-xs text-secondary">
              <MiniMetric label="Baseline" value={`${item.baseline_score}/10`} />
              <MiniMetric label="Multi-agent" value={`${item.multi_agent_score}/10`} />
              <MiniMetric label="Tokens" value={`${item.baseline_tokens} -> ${item.multi_agent_tokens}`} />
              <MiniMetric label="Sources" value={item.sources} />
            </div>
            <p className="mt-3 line-clamp-3 text-sm leading-6 text-secondary">{item.answer_preview}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function Stat({ label, value, tone = "primary" }) {
  const color = tone === "success" ? "text-success" : tone === "warning" ? "text-warning" : "text-primary";
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-4">
      <p className="text-sm text-secondary">{label}</p>
      <p className={`mt-2 text-3xl font-semibold ${color}`}>{value}</p>
    </div>
  );
}

function MiniMetric({ label, value }) {
  return (
    <div className="rounded-xl border border-white/10 bg-canvas/45 px-3 py-2">
      <span>{label}</span>
      <strong className="mt-1 block text-sm text-text">{value}</strong>
    </div>
  );
}
