export default function TraceViewer({ result }) {
  const trace = result?.multi_agent?.route_history?.length
    ? {
        route_history: result.multi_agent.route_history,
        sources: result.multi_agent.sources,
        trace_events: result.multi_agent.trace_events,
        errors: result.multi_agent.errors,
      }
    : { message: "Run the workflow to inspect trace output." };

  return (
    <div className="glass-card p-5">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.22em] text-secondary">Trace Viewer</p>
          <h3 className="mt-2 text-xl font-semibold">State snapshot</h3>
        </div>
        <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-xs text-secondary">
          JSON
        </span>
      </div>
      <pre className="code-scroll max-h-[360px] overflow-auto rounded-2xl border border-white/10 bg-black/40 p-4 font-mono text-xs leading-6 text-slate-300">
        {JSON.stringify(trace, null, 2)}
      </pre>
    </div>
  );
}
