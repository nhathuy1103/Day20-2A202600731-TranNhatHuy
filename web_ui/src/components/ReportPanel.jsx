import { useEffect, useState } from "react";
import { fetchReport } from "../lib/api.js";

const timeline = [
  ["Supervisor", "Routing decision", "route_history"],
  ["Researcher", "Gather sources", "research_notes"],
  ["Analyst", "Evaluate evidence", "analysis_notes"],
  ["Writer", "Compose final answer", "final_answer"],
];

export default function ReportPanel() {
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    fetchReport().finally(() => setLoaded(true));
  }, []);

  return (
    <div className="glass-card p-5">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] text-secondary">Report</p>
      <h3 className="mt-2 text-xl font-semibold">Role timeline</h3>
      <div className="mt-5 space-y-3">
        {timeline.map(([role, action, output]) => (
          <div key={role} className="rounded-2xl border border-white/10 bg-white/[0.035] p-4">
            <div className="flex items-center justify-between gap-3">
              <h4 className="font-semibold">{role}</h4>
              <span className="rounded-full bg-primary/10 px-3 py-1 text-xs font-semibold text-primary">{output}</span>
            </div>
            <p className="mt-2 text-sm text-secondary">{action}</p>
          </div>
        ))}
      </div>
      <p className="mt-4 text-xs text-secondary">
        {loaded ? "Loaded from reports/benchmark_report.md" : "Loading report metadata..."}
      </p>
    </div>
  );
}
