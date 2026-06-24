import { Gauge, LineChart } from "lucide-react";
import MetricCard from "./MetricCard.jsx";

function confidence(system) {
  if (!system) return 0;
  const score = Math.min(100, Math.round((system.quality_score || 0) * 10));
  const penalty = system.errors?.length ? 18 : 0;
  return Math.max(0, score - penalty);
}

export default function ComparisonPanel({ result, running }) {
  const baseline = result?.baseline;
  const multi = result?.multi_agent;

  return (
    <div className="glass-card p-5">
      <div className="mb-5 flex items-center justify-between">
        <div>
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.22em] text-primary">
            <Gauge className="h-4 w-4" />
            Live Comparison
          </p>
          <h2 className="mt-2 text-2xl font-semibold tracking-[-0.03em]">Quality and cost</h2>
        </div>
        <LineChart className="h-5 w-5 text-secondary" />
      </div>

      <div className="space-y-5">
        <SystemBlock
          title="Single Agent"
          subtitle="One model call"
          data={baseline}
          confidenceValue={confidence(baseline)}
          running={running}
          tone="warning"
        />
        <SystemBlock
          title="Multi Agent"
          subtitle="Researcher + Analyst + Writer"
          data={multi}
          confidenceValue={confidence(multi)}
          running={running}
          tone="success"
        />
      </div>
    </div>
  );
}

function SystemBlock({ title, subtitle, data, confidenceValue, running, tone }) {
  const empty = !data && !running;
  return (
    <section className="rounded-2xl border border-white/10 bg-canvas/40 p-4">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">{title}</h3>
          <p className="text-sm text-secondary">{subtitle}</p>
        </div>
        <span className={`rounded-full border px-3 py-1 text-xs font-semibold ${tone === "success" ? "border-success/30 bg-success/10 text-success" : "border-warning/30 bg-warning/10 text-warning"}`}>
          {empty ? "idle" : running ? "running" : "ready"}
        </span>
      </div>

      <div className="grid grid-cols-2 gap-3">
        <MetricCard title="Latency" value={data ? `${data.latency_seconds}s` : "-"} caption="wall-clock" tone={tone} />
        <MetricCard title="Quality" value={data ? `${data.quality_score}/10` : "-"} caption="proxy score" tone={tone} trend="up" />
        <MetricCard title="Sources" value={data ? data.sources : "-"} caption="retrieved docs" tone={tone} />
        <MetricCard title="Confidence" value={data ? `${confidenceValue}%` : "-"} caption="derived from quality/errors" tone={tone} trend="up" />
      </div>

      <div className="mt-4 rounded-xl border border-white/10 bg-white/[0.035] p-3">
        <div className="mb-2 flex items-center justify-between text-sm">
          <span className="text-secondary">Token cost</span>
          <span className="font-mono text-text">{data ? data.tokens : "-"} tokens</span>
        </div>
        <div className="h-2 overflow-hidden rounded-full bg-white/10">
          <div
            className={`h-full rounded-full ${tone === "success" ? "bg-success" : "bg-warning"}`}
            style={{ width: `${Math.min(100, ((data?.tokens || 0) / 500) * 100)}%` }}
          />
        </div>
      </div>
    </section>
  );
}
