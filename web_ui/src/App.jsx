import { useMemo, useState } from "react";
import { Activity, Play, RadioTower, Sparkles } from "lucide-react";
import { compareSystems, runCheckSuite } from "./lib/api.js";
import Header from "./components/Header.jsx";
import WorkflowCanvas from "./components/WorkflowCanvas.jsx";
import ComparisonPanel from "./components/ComparisonPanel.jsx";
import TraceViewer from "./components/TraceViewer.jsx";
import ResearchNotes from "./components/ResearchNotes.jsx";
import CheckSuitePanel from "./components/CheckSuitePanel.jsx";
import ReportPanel from "./components/ReportPanel.jsx";

const defaultQuery = "Explain multi-agent systems";

export default function App() {
  const [query, setQuery] = useState(defaultQuery);
  const [provider, setProvider] = useState("mock");
  const [result, setResult] = useState(null);
  const [suite, setSuite] = useState(null);
  const [running, setRunning] = useState(false);
  const [suiteRunning, setSuiteRunning] = useState(false);
  const [error, setError] = useState("");

  const workflowStatus = useMemo(() => {
    if (running) return "running";
    if (result?.multi_agent?.errors?.length) return "warning";
    if (result) return "complete";
    return "idle";
  }, [running, result]);

  async function handleRun() {
    setError("");
    setRunning(true);
    try {
      const data = await compareSystems({ query, provider });
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setRunning(false);
    }
  }

  async function handleSuite() {
    setError("");
    setSuiteRunning(true);
    try {
      const data = await runCheckSuite({ provider });
      setSuite(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setSuiteRunning(false);
    }
  }

  return (
    <div className="min-h-screen overflow-hidden bg-canvas text-text">
      <div className="pointer-events-none fixed inset-0 opacity-80">
        <div className="absolute left-[-10%] top-[-20%] h-[420px] w-[420px] rounded-full bg-primary/20 blur-3xl" />
        <div className="absolute bottom-[-15%] right-[-10%] h-[460px] w-[460px] rounded-full bg-success/10 blur-3xl" />
      </div>

      <div className="relative mx-auto flex min-h-screen w-full max-w-[1600px] flex-col px-5 py-5 lg:px-8">
        <Header
          query={query}
          setQuery={setQuery}
          provider={provider}
          setProvider={setProvider}
          running={running}
          onRun={handleRun}
        />

        {error && (
          <div className="mt-4 rounded-2xl border border-warning/30 bg-warning/10 px-4 py-3 text-sm text-warning">
            {error}
          </div>
        )}

        <main className="mt-6 grid flex-1 gap-6 xl:grid-cols-[minmax(0,1.45fr)_minmax(380px,0.9fr)]">
          <section className="space-y-6">
            <div className="gradient-border">
              <div className="glass-card p-5 lg:p-6">
                <div className="mb-5 flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
                  <div>
                    <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.22em] text-primary">
                      <RadioTower className="h-4 w-4" />
                      Research Workflow
                    </p>
                    <h2 className="mt-2 text-2xl font-semibold tracking-[-0.02em] text-text">
                      Agent execution graph
                    </h2>
                  </div>
                  <div className="rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-sm text-secondary">
                    Status: <span className="font-medium text-text">{workflowStatus}</span>
                  </div>
                </div>
                <WorkflowCanvas result={result} running={running} />
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-2">
              <ResearchNotes result={result} />
              <TraceViewer result={result} />
            </div>

            <CheckSuitePanel suite={suite} running={suiteRunning} onRun={handleSuite} />
          </section>

          <aside className="space-y-6">
            <ComparisonPanel result={result} running={running} />

            <div className="glass-card p-5">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.22em] text-success">
                    <Activity className="h-4 w-4" />
                    Run Controls
                  </p>
                  <h3 className="mt-2 text-xl font-semibold">Live benchmark</h3>
                </div>
                <button
                  onClick={handleRun}
                  disabled={running}
                  className="inline-flex items-center gap-2 rounded-full bg-primary px-4 py-2 text-sm font-semibold text-white shadow-glow transition hover:translate-y-[-1px] disabled:cursor-wait disabled:opacity-60"
                >
                  <Play className="h-4 w-4" />
                  {running ? "Running" : "Run"}
                </button>
              </div>
              <p className="text-sm leading-6 text-secondary">
                Chạy baseline và multi-agent trên cùng query, sau đó so sánh latency, quality,
                source count, confidence và chi phí token.
              </p>
            </div>

            <ReportPanel />

            <div className="glass-card p-5">
              <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.22em] text-primary">
                <Sparkles className="h-4 w-4" />
                Design system
              </p>
              <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
                {["Dark SaaS", "Glass cards", "Gradient borders", "Responsive"].map((item) => (
                  <div key={item} className="rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-secondary">
                    {item}
                  </div>
                ))}
              </div>
            </div>
          </aside>
        </main>
      </div>
    </div>
  );
}
