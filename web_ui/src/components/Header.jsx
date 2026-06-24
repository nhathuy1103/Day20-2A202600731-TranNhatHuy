import { Bot, Play, Zap } from "lucide-react";

export default function Header({ query, setQuery, provider, setProvider, running, onRun }) {
  return (
    <header className="glass-card px-5 py-4">
      <div className="flex flex-col gap-5 xl:flex-row xl:items-center xl:justify-between">
        <div className="min-w-0">
          <div className="mb-3 inline-flex items-center gap-2 rounded-full border border-success/20 bg-success/10 px-3 py-1 text-xs font-medium text-success">
            <Zap className="h-3.5 w-3.5" />
            Online mock runtime
          </div>
          <h1 className="text-3xl font-semibold tracking-[-0.04em] text-text md:text-4xl">
            Multi-Agent Research Dashboard
          </h1>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-secondary">
            Modern AI platform interface for comparing a single-call baseline with an auditable
            multi-agent research workflow.
          </p>
        </div>

        <div className="grid w-full gap-3 rounded-2xl border border-white/10 bg-white/[0.04] p-3 xl:w-[640px] xl:grid-cols-[1fr_130px_auto]">
          <label className="sr-only" htmlFor="query">
            Query
          </label>
          <input
            id="query"
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            className="h-11 rounded-xl border border-white/10 bg-canvas/70 px-4 text-sm text-text outline-none transition placeholder:text-secondary focus:border-primary"
            placeholder="Enter research query"
          />
          <label className="sr-only" htmlFor="provider">
            Provider
          </label>
          <select
            id="provider"
            value={provider}
            onChange={(event) => setProvider(event.target.value)}
            className="h-11 rounded-xl border border-white/10 bg-canvas/70 px-3 text-sm text-text outline-none transition focus:border-primary"
          >
            <option value="mock">mock</option>
            <option value="openai">openai</option>
          </select>
          <button
            onClick={onRun}
            disabled={running}
            className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-white shadow-glow transition hover:translate-y-[-1px] disabled:cursor-wait disabled:opacity-60"
          >
            <Play className="h-4 w-4" />
            {running ? "Running" : "Run"}
          </button>
        </div>
      </div>
    </header>
  );
}
