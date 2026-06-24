import { ChevronDown } from "lucide-react";
import { useState } from "react";

function getStatus({ node, running, completed, active, route }) {
  if (node.id === "query") return "ready";
  if (node.id === "done" && completed) return "complete";
  if (completed && ["supervisor", "researcher", "analyst", "writer"].includes(node.id)) return "complete";
  if (running && active) return "running";
  if (route?.includes(node.id)) return "complete";
  return "waiting";
}

function getOutputSummary(node, result) {
  if (!result) return "Waiting for run";
  if (node.id === "query") return result.query;
  if (node.id === "supervisor") return (result.multi_agent?.route_history || []).join(" -> ");
  if (node.id === "researcher") return `${result.multi_agent?.sources || 0} sources collected`;
  if (node.id === "analyst") return result.multi_agent?.analysis_notes ? "Analysis notes generated" : "Pending";
  if (node.id === "writer") return result.multi_agent?.answer ? "Final answer composed" : "Pending";
  return result.multi_agent?.errors?.length ? "Completed with warnings" : "Completed successfully";
}

export default function AgentNode({ node, running, completed, active, route, result }) {
  const [open, setOpen] = useState(false);
  const Icon = node.icon;
  const status = getStatus({ node, running, completed, active, route });
  const statusClass =
    status === "complete"
      ? "border-success/30 bg-success/10 text-success"
      : status === "running"
        ? "border-primary/40 bg-primary/15 text-primary"
        : "border-white/10 bg-white/[0.04] text-secondary";

  return (
    <div className="group rounded-2xl border border-white/10 bg-white/[0.035] p-4 transition hover:border-primary/40 hover:bg-white/[0.055]">
      <button
        type="button"
        onClick={() => setOpen((value) => !value)}
        className="flex w-full items-start gap-4 text-left"
      >
        <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl border border-white/10 bg-canvas/80 text-primary shadow-glow">
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0 flex-1">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-text">{node.role}</h3>
              <p className="mt-1 text-sm leading-5 text-secondary">{node.summary}</p>
            </div>
            <span className={`rounded-full border px-3 py-1 text-xs font-semibold ${statusClass}`}>
              {status}
            </span>
          </div>
          <p className="mt-3 truncate rounded-xl border border-white/10 bg-canvas/50 px-3 py-2 font-mono text-xs text-secondary">
            Output: {getOutputSummary(node, result)}
          </p>
        </div>
        <ChevronDown className={`mt-3 h-4 w-4 text-secondary transition ${open ? "rotate-180" : ""}`} />
      </button>
      {open && (
        <div className="mt-4 rounded-xl border border-white/10 bg-canvas/55 p-3 text-sm leading-6 text-secondary">
          <p>
            <span className="text-text">Role:</span> {node.role}
          </p>
          <p>
            <span className="text-text">State output:</span> {node.output}
          </p>
        </div>
      )}
    </div>
  );
}
