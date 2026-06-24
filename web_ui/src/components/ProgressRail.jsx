const rows = [
  ["Researcher", 70],
  ["Analyst", 30],
  ["Writer", 15],
];

export default function ProgressRail({ running, result }) {
  const completed = Boolean(result) && !running;
  return (
    <div className="rounded-2xl border border-white/10 bg-canvas/55 p-4">
      <p className="text-xs font-semibold uppercase tracking-[0.22em] text-secondary">Execution</p>
      <div className="mt-4 space-y-4">
        {rows.map(([label, activeValue]) => {
          const value = completed ? 100 : running ? activeValue : 0;
          return (
            <div key={label}>
              <div className="mb-2 flex items-center justify-between text-sm">
                <span className="text-text">{label}</span>
                <span className="font-mono text-secondary">{value}%</span>
              </div>
              <div className="h-2 overflow-hidden rounded-full bg-white/10">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-primary to-success transition-all duration-700"
                  style={{ width: `${value}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>
      <p className="mt-5 text-sm leading-6 text-secondary">
        Progress animates while the run is in-flight, then locks to 100% when all worker outputs are present.
      </p>
    </div>
  );
}
