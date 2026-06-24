export default function MetricCard({ title, value, caption, tone = "primary", trend = "stable" }) {
  const toneClass = tone === "success" ? "text-success" : tone === "warning" ? "text-warning" : "text-primary";
  return (
    <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-secondary">{title}</p>
        <Sparkline tone={tone} trend={trend} />
      </div>
      <p className={`mt-3 text-3xl font-semibold tracking-[-0.04em] ${toneClass}`}>{value}</p>
      <p className="mt-1 text-xs text-secondary">{caption}</p>
    </div>
  );
}

function Sparkline({ tone, trend }) {
  const color = tone === "success" ? "#10B981" : tone === "warning" ? "#F59E0B" : "#4F46E5";
  const path = trend === "up" ? "M2 18 L10 13 L16 15 L26 6 L34 9" : "M2 12 L10 10 L18 12 L26 9 L34 11";
  return (
    <svg width="38" height="24" viewBox="0 0 38 24" fill="none" aria-hidden="true">
      <path d={path} stroke={color} strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
