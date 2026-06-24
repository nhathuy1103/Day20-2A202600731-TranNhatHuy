# Multi-Agent Research Dashboard UI

Modern React + Tailwind dashboard redesign for the Multi-Agent Research Demo.

## Component hierarchy

```text
App
├─ Header
├─ WorkflowCanvas
│  ├─ AgentNode
│  └─ ProgressRail
├─ ComparisonPanel
│  └─ MetricCard
├─ ResearchNotes
├─ TraceViewer
├─ CheckSuitePanel
└─ ReportPanel
```

## Run

Start the Python API server from the project root:

```bash
python web_demo.py
```

Start the React UI from this folder:

```bash
npm install
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

The Vite dev server proxies `/api/*` to `http://127.0.0.1:8008`.
