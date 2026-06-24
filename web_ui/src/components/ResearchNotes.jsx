export default function ResearchNotes({ result }) {
  const notes = result?.multi_agent
    ? [result.multi_agent.research_notes, result.multi_agent.analysis_notes, result.multi_agent.answer].filter(Boolean)
    : ["Run a comparison to view research notes, analysis notes, and the final answer."];

  return (
    <div className="glass-card p-5">
      <div className="mb-4">
        <p className="text-xs font-semibold uppercase tracking-[0.22em] text-secondary">Research Notes</p>
        <h3 className="mt-2 text-xl font-semibold">Generated markdown</h3>
      </div>
      <div className="code-scroll max-h-[360px] space-y-4 overflow-auto rounded-2xl border border-white/10 bg-white/[0.035] p-4">
        {notes.map((item, index) => (
          <article key={index} className="whitespace-pre-wrap text-sm leading-6 text-slate-300">
            {item}
          </article>
        ))}
      </div>
    </div>
  );
}
