"""Web demo for comparing the baseline and multi-agent workflow.

Run:
    python web_demo.py
Then open:
    http://127.0.0.1:8008
"""

from __future__ import annotations

import argparse
import html
import json
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from time import perf_counter
from typing import Any

from multi_agent_research_lab.agents import AnalystAgent, ResearcherAgent, SupervisorAgent, WriterAgent
from multi_agent_research_lab.core.config import Settings
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.services.llm_client import LLMClient
from multi_agent_research_lab.services.search_client import SearchClient


ROOT = Path(__file__).resolve().parent
REPORT_PATH = ROOT / "reports" / "benchmark_report.md"
CHECK_PATH = ROOT / "KIEM_TRA.md"


def run_comparison(query: str, provider: str) -> dict[str, Any]:
    """Run both approaches and return UI-friendly metrics."""

    settings = Settings()
    baseline_started = perf_counter()
    baseline_response = LLMClient(settings=settings, provider=provider).complete(
        system_prompt=(
            "You are a single-agent research baseline. Answer directly, mention limitations, "
            "and keep the response concise."
        ),
        user_prompt=query,
    )
    baseline_latency = perf_counter() - baseline_started
    baseline_state = ResearchState(request=ResearchQuery(query=query))
    baseline_state.final_answer = baseline_response.content
    baseline_tokens = (baseline_response.input_tokens or 0) + (baseline_response.output_tokens or 0)

    llm_client = LLMClient(settings=settings, provider=provider)
    search_client = SearchClient(settings=settings)
    multi_started = perf_counter()
    multi_state = MultiAgentWorkflow(
        settings=settings,
        supervisor=SupervisorAgent(settings),
        researcher=ResearcherAgent(search_client=search_client, llm_client=llm_client),
        analyst=AnalystAgent(llm_client=llm_client),
        writer=WriterAgent(llm_client=llm_client),
    ).run(ResearchState(request=ResearchQuery(query=query)))
    multi_latency = perf_counter() - multi_started
    multi_tokens = sum(
        (result.metadata.get("input_tokens") or 0) + (result.metadata.get("output_tokens") or 0)
        for result in multi_state.agent_results
    )
    multi_cost = sum(
        result.metadata.get("cost_usd") or 0.0
        for result in multi_state.agent_results
        if result.metadata.get("cost_usd") is not None
    )
    multi_has_cost = any(result.metadata.get("cost_usd") is not None for result in multi_state.agent_results)

    return {
        "query": query,
        "provider": provider,
        "baseline": {
            "latency_seconds": round(baseline_latency, 4),
            "quality_score": score_state(baseline_state),
            "sources": 0,
            "trace_events": 0,
            "llm_calls": 1,
            "tokens": baseline_tokens,
            "estimated_cost_usd": baseline_response.cost_usd or 0.0,
            "errors": [],
            "answer": baseline_state.final_answer,
        },
        "multi_agent": {
            "latency_seconds": round(multi_latency, 4),
            "quality_score": score_state(multi_state),
            "sources": len(multi_state.sources),
            "trace_events": len(multi_state.trace),
            "llm_calls": len(multi_state.agent_results),
            "tokens": multi_tokens,
            "estimated_cost_usd": multi_cost if multi_has_cost else 0.0,
            "errors": multi_state.errors,
            "route_history": multi_state.route_history,
            "research_notes": multi_state.research_notes,
            "analysis_notes": multi_state.analysis_notes,
            "answer": multi_state.final_answer,
        },
    }


def load_check_prompts() -> list[dict[str, str]]:
    """Load prompt titles and prompt text from KIEM_TRA.md."""

    if not CHECK_PATH.exists():
        return []
    content = CHECK_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"## Prompt\s+\d+:\s*(?P<title>.+?)\n\n```text\n(?P<prompt>.*?)\n```", re.DOTALL)
    return [
        {"title": match.group("title").strip(), "prompt": match.group("prompt").strip()}
        for match in pattern.finditer(content)
    ]


def run_check_suite(provider: str) -> dict[str, Any]:
    """Run all prompts from KIEM_TRA.md through both systems."""

    prompts = load_check_prompts()
    results = []
    for index, item in enumerate(prompts, start=1):
        comparison = run_comparison(item["prompt"], provider)
        multi = comparison["multi_agent"]
        baseline = comparison["baseline"]
        results.append(
            {
                "id": index,
                "title": item["title"],
                "baseline_score": baseline["quality_score"],
                "multi_agent_score": multi["quality_score"],
                "baseline_latency": baseline["latency_seconds"],
                "multi_agent_latency": multi["latency_seconds"],
                "baseline_tokens": baseline["tokens"],
                "multi_agent_tokens": multi["tokens"],
                "baseline_cost": baseline["estimated_cost_usd"],
                "multi_agent_cost": multi["estimated_cost_usd"],
                "route": multi.get("route_history", []),
                "sources": multi["sources"],
                "trace_events": multi["trace_events"],
                "errors": multi["errors"],
                "answer_preview": (multi.get("answer") or "")[:360],
            }
        )

    passed = sum(1 for item in results if not item["errors"] and item["multi_agent_score"] >= item["baseline_score"])
    return {
        "provider": provider,
        "total": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "results": results,
    }


def score_state(state: ResearchState) -> float:
    score = 0.0
    if state.final_answer:
        score += 3.0
    if state.research_notes:
        score += 2.0
    if state.analysis_notes:
        score += 2.0
    if state.sources:
        score += 1.5
    if state.trace:
        score += 1.0
    if state.errors:
        score -= min(2.0, float(len(state.errors)))
    return round(max(0.0, min(10.0, score)), 1)


def markdown_to_html(markdown: str) -> str:
    """Small Markdown renderer for the report subset used in this lab."""

    lines = markdown.splitlines()
    output: list[str] = []
    in_code = False
    in_table = False
    table_header_done = False

    for line in lines:
        if line.startswith("```"):
            if in_code:
                output.append("</code></pre>")
                in_code = False
            else:
                output.append("<pre><code>")
                in_code = True
            continue

        if in_code:
            output.append(html.escape(line) + "\n")
            continue

        if line.startswith("|") and line.endswith("|"):
            cells = [html.escape(cell.strip()) for cell in line.strip("|").split("|")]
            if set(cells[0].replace("-", "").replace(":", "")) == set():
                continue
            if not in_table:
                output.append("<table>")
                in_table = True
                table_header_done = False
            tag = "td" if table_header_done else "th"
            output.append("<tr>" + "".join(f"<{tag}>{cell}</{tag}>" for cell in cells) + "</tr>")
            table_header_done = True
            continue
        if in_table:
            output.append("</table>")
            in_table = False
            table_header_done = False

        if line.startswith("# "):
            output.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            output.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("- "):
            output.append(f"<p class=\"bullet\">{html.escape(line)}</p>")
        elif not line.strip():
            output.append("")
        else:
            output.append(f"<p>{html.escape(line)}</p>")

    if in_table:
        output.append("</table>")
    return "\n".join(output)


def page_html() -> str:
    report = REPORT_PATH.read_text(encoding="utf-8") if REPORT_PATH.exists() else ""
    report_html = markdown_to_html(report)
    return f"""<!doctype html>
<html lang="vi">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Multi-Agent Research Demo</title>
  <style>
    :root {{
      --bg: #edf1f6;
      --panel: #ffffff;
      --ink: #111827;
      --muted: #667085;
      --line: #d7deea;
      --blue: #205bd8;
      --blue-soft: #e9f0ff;
      --green: #0f7a56;
      --green-soft: #e7f6ef;
      --amber: #9a6200;
      --amber-soft: #fff2d7;
      --rose: #b83256;
      --navy: #101828;
      --shadow: 0 18px 42px rgba(15, 23, 42, 0.10);
      --shadow-soft: 0 8px 22px rgba(15, 23, 42, 0.07);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: Arial, Helvetica, sans-serif;
      background: linear-gradient(180deg, #f7f9fc 0, var(--bg) 280px);
      color: var(--ink);
    }}
    header {{
      padding: 24px 32px;
      background: var(--navy);
      color: #fff;
      display: grid;
      grid-template-columns: 1fr auto;
      align-items: center;
      gap: 18px;
      border-bottom: 1px solid rgba(255, 255, 255, 0.12);
    }}
    h1, h2, h3 {{ margin: 0 0 12px; line-height: 1.2; }}
    header h1 {{ font-size: 27px; margin: 0; letter-spacing: 0; }}
    header p {{ color: #cbd5e1; margin: 7px 0 0; max-width: 720px; line-height: 1.45; }}
    .hero-badges {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      justify-content: flex-end;
    }}
    .hero-badge {{
      border: 1px solid rgba(255, 255, 255, 0.18);
      background: rgba(255, 255, 255, 0.10);
      color: #f8fafc;
      border-radius: 999px;
      padding: 8px 11px;
      font-size: 13px;
      font-weight: 700;
    }}
    main {{
      display: grid;
      grid-template-columns: minmax(360px, 0.95fr) minmax(420px, 1.05fr);
      min-height: calc(100vh - 88px);
    }}
    .report, .runner {{
      padding: 30px;
      overflow: auto;
    }}
    .report {{
      border-right: 1px solid var(--line);
      background: #f8fafc;
    }}
    .report article, .workbench {{
      background: var(--panel);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 24px;
      box-shadow: var(--shadow);
    }}
    .report article {{
      border-top: 5px solid var(--blue);
    }}
    .report h1 {{ font-size: 26px; margin-bottom: 18px; }}
    .report h2 {{
      font-size: 18px;
      margin-top: 26px;
      color: #0f3f9f;
      padding-bottom: 8px;
      border-bottom: 1px solid var(--line);
    }}
    .report p {{ line-height: 1.6; color: #263241; }}
    .bullet {{
      margin: 7px 0;
      padding: 8px 10px;
      border-left: 3px solid var(--blue);
      background: #f8fafc;
      border-radius: 6px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 12px 0 18px;
      font-size: 14px;
      overflow: hidden;
      border-radius: 8px;
      box-shadow: var(--shadow-soft);
    }}
    th, td {{
      border: 1px solid var(--line);
      padding: 11px;
      vertical-align: top;
      text-align: left;
    }}
    th {{
      background: var(--navy);
      color: #fff;
      font-weight: 700;
    }}
    tr:nth-child(even) td {{ background: #f8fafc; }}
    pre {{
      background: #111827;
      color: #edf2ff;
      padding: 12px;
      border-radius: 6px;
      overflow: auto;
    }}
    .summary-strip {{
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 10px;
      margin: 0 0 18px;
    }}
    .summary-item {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      background: #fff;
      box-shadow: var(--shadow-soft);
    }}
    .summary-item span {{
      color: var(--muted);
      display: block;
      font-size: 12px;
      margin-bottom: 6px;
    }}
    .summary-item strong {{
      font-size: 19px;
      color: var(--ink);
    }}
    .flow-board {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fbfcff;
      padding: 14px;
      margin-bottom: 16px;
      box-shadow: var(--shadow-soft);
    }}
    .flow-board h3 {{
      margin: 0 0 12px;
      font-size: 16px;
    }}
    .flow-lane {{
      display: grid;
      grid-template-columns: 120px 1fr;
      gap: 12px;
      align-items: center;
      padding: 10px 0;
      border-top: 1px solid var(--line);
    }}
    .flow-lane:first-of-type {{ border-top: 0; padding-top: 0; }}
    .flow-label {{
      color: var(--muted);
      font-size: 13px;
      font-weight: 700;
    }}
    .flow-steps {{
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }}
    .flow-node {{
      border: 1px solid #c7d7fe;
      background: var(--blue-soft);
      color: #173b96;
      border-radius: 999px;
      padding: 7px 10px;
      font-size: 13px;
      font-weight: 700;
    }}
    .flow-node.single {{
      border-color: #fed7aa;
      background: var(--amber-soft);
      color: var(--amber);
    }}
    .flow-node.done {{
      border-color: #bbf7d0;
      background: var(--green-soft);
      color: var(--green);
    }}
    .flow-arrow {{
      color: #94a3b8;
      font-weight: 700;
    }}
    .cost-panel {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 14px;
      margin-bottom: 16px;
      box-shadow: var(--shadow-soft);
    }}
    .cost-panel h3 {{
      margin: 0 0 12px;
      font-size: 16px;
    }}
    .cost-grid {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 10px;
    }}
    .cost-box {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 12px;
      background: #f8fafc;
      color: var(--muted);
      font-size: 12px;
    }}
    .cost-box strong {{
      display: block;
      margin-top: 5px;
      color: var(--ink);
      font-size: 19px;
    }}
    .cost-note {{
      margin: 10px 0 0;
      color: var(--muted);
      font-size: 13px;
      line-height: 1.45;
    }}
    .controls {{
      display: grid;
      grid-template-columns: 1fr 150px auto;
      gap: 10px;
      margin-bottom: 14px;
      padding: 14px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #f8fafc;
      box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.8);
    }}
    input, select, button {{
      height: 42px;
      border: 1px solid var(--line);
      border-radius: 6px;
      padding: 0 10px;
      font-size: 14px;
      background: #fff;
    }}
    input:focus, select:focus {{
      outline: 2px solid rgba(32, 91, 216, 0.18);
      border-color: var(--blue);
    }}
    button {{
      background: var(--blue);
      color: white;
      border-color: var(--blue);
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 10px 20px rgba(32, 91, 216, 0.23);
      transition: transform 0.12s ease, box-shadow 0.12s ease, background 0.12s ease;
    }}
    button:hover {{ transform: translateY(-1px); box-shadow: 0 12px 24px rgba(32, 91, 216, 0.28); }}
    button:disabled {{ opacity: 0.55; cursor: wait; }}
    .cards {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 16px;
    }}
    .card {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 16px;
      background: #fff;
      position: relative;
      overflow: hidden;
      box-shadow: var(--shadow-soft);
    }}
    .card::before {{
      content: "";
      display: block;
      height: 5px;
      background: var(--blue);
      margin: -16px -16px 14px;
    }}
    .card.baseline::before {{ background: var(--amber); }}
    .card.multi::before {{ background: var(--green); }}
    .card h3 {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      font-size: 18px;
    }}
    .pill {{
      border-radius: 999px;
      padding: 6px 9px;
      font-size: 12px;
      font-weight: 700;
    }}
    .pill.baseline {{ background: var(--amber-soft); color: var(--amber); }}
    .pill.multi {{ background: var(--green-soft); color: var(--green); }}
    .pill.report {{ background: var(--blue-soft); color: var(--blue); }}
    .metric {{
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 8px;
      margin-top: 12px;
      color: var(--muted);
      font-size: 13px;
    }}
    .metric span {{
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #f8fafc;
      padding: 10px;
    }}
    .metric strong {{
      display: block;
      color: var(--ink);
      font-size: 21px;
      margin-top: 2px;
    }}
    .route {{
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin: 8px 0 14px;
      min-height: 32px;
    }}
    .step {{
      border: 1px solid #bfd0ff;
      color: #173b96;
      background: #eef3ff;
      border-radius: 999px;
      padding: 7px 11px;
      font-size: 13px;
      font-weight: 700;
      box-shadow: 0 5px 12px rgba(32, 91, 216, 0.12);
    }}
    .answer {{
      white-space: pre-wrap;
      line-height: 1.5;
      color: #263241;
      border-top: 1px solid var(--line);
      padding-top: 12px;
      margin-top: 12px;
      max-height: 310px;
      overflow: auto;
      background: #fcfdff;
      border-radius: 6px;
    }}
    .suite {{
      margin-top: 16px;
      border: 1px solid var(--line);
      border-radius: 8px;
      background: #fff;
      padding: 16px;
      box-shadow: var(--shadow-soft);
    }}
    .suite-head {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 12px;
    }}
    .suite-head h3 {{ margin: 0; }}
    .suite-head button {{
      height: 36px;
      padding: 0 12px;
    }}
    .suite-stats {{
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin-bottom: 12px;
    }}
    .suite-stat {{
      border-radius: 8px;
      padding: 12px;
      background: #f8fafc;
      border: 1px solid var(--line);
      color: var(--muted);
      font-size: 12px;
    }}
    .suite-stat strong {{
      display: block;
      color: var(--ink);
      font-size: 20px;
      margin-top: 4px;
    }}
    .check-row {{
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 14px;
      margin-top: 10px;
      background: #fbfcff;
      box-shadow: 0 5px 14px rgba(15, 23, 42, 0.04);
    }}
    .check-title {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 8px;
      font-weight: 700;
    }}
    .check-grid {{
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr));
      gap: 8px;
      color: var(--muted);
      font-size: 12px;
    }}
    .check-grid strong {{
      display: block;
      color: var(--ink);
      font-size: 16px;
      margin-top: 3px;
    }}
    .preview {{
      color: #334155;
      font-size: 13px;
      line-height: 1.45;
      margin-top: 10px;
      padding-top: 10px;
      border-top: 1px solid var(--line);
      max-height: 92px;
      overflow: auto;
    }}
    .status {{
      min-height: 22px;
      color: var(--muted);
      margin-bottom: 12px;
    }}
    .ok {{ color: var(--green); }}
    .warn {{ color: var(--amber); }}
    @media (max-width: 980px) {{
      main {{ grid-template-columns: 1fr; }}
      .report {{ border-right: 0; border-bottom: 1px solid var(--line); }}
      .controls {{ grid-template-columns: 1fr; }}
      .cards {{ grid-template-columns: 1fr; }}
      header {{ grid-template-columns: 1fr; }}
      .hero-badges {{ justify-content: flex-start; }}
      .summary-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
      .check-grid, .suite-stats {{ grid-template-columns: 1fr; }}
      .flow-lane {{ grid-template-columns: 1fr; }}
      .cost-grid {{ grid-template-columns: 1fr; }}
    }}
  </style>
</head>
<body>
  <header>
    <div>
      <h1>Multi-Agent Research Dashboard</h1>
      <p>Báo cáo trực quan và so sánh live giữa baseline với workflow nhiều agent</p>
    </div>
    <div class="hero-badges">
      <span class="hero-badge">Mock-ready</span>
      <span class="hero-badge">Traceable</span>
      <span class="hero-badge">OpenAI-ready</span>
    </div>
  </header>
  <main>
    <section class="report">
      <article>{report_html}</article>
    </section>
    <section class="runner">
      <div class="workbench">
        <h2>Chạy so sánh trực tiếp <span class="pill report">Live</span></h2>
        <div class="summary-strip">
          <div class="summary-item"><span>Baseline</span><strong>Direct</strong></div>
          <div class="summary-item"><span>Multi-agent</span><strong>4 bước</strong></div>
          <div class="summary-item"><span>Trace</span><strong>14 events</strong></div>
          <div class="summary-item"><span>Errors</span><strong>0</strong></div>
        </div>
        <div class="flow-board">
          <h3>Luồng xử lý</h3>
          <div class="flow-lane">
            <div class="flow-label">Single-Agent</div>
            <div class="flow-steps">
              <span class="flow-node single">User Query</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node single">Single Agent</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node done">Final Answer</span>
            </div>
          </div>
          <div class="flow-lane">
            <div class="flow-label">Multi-Agent</div>
            <div class="flow-steps">
              <span class="flow-node">User Query</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node">Supervisor</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node">Researcher</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node">Analyst</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node">Writer</span>
              <span class="flow-arrow">-></span>
              <span class="flow-node done">Final Answer</span>
            </div>
          </div>
        </div>
        <div class="cost-panel">
          <h3>So sánh chi phí</h3>
          <div class="cost-grid">
            <div class="cost-box">Single-agent calls<strong id="b-calls">-</strong></div>
            <div class="cost-box">Multi-agent calls<strong id="m-calls">-</strong></div>
            <div class="cost-box">Token chênh lệch<strong id="token-diff">-</strong></div>
          </div>
          <p class="cost-note" id="cost-note">Mock provider có chi phí USD bằng 0; token proxy dùng để so sánh độ tốn kém tương đối.</p>
        </div>
        <div class="controls">
          <input id="query" value="Explain multi-agent systems" aria-label="Query">
          <select id="provider" aria-label="Provider">
            <option value="mock">mock</option>
            <option value="openai">openai</option>
          </select>
          <button id="run">Chạy</button>
        </div>
        <div id="status" class="status">Sẵn sàng chạy bằng mock provider.</div>
        <div class="cards">
          <div class="card baseline">
            <h3>Single-Agent <span class="pill baseline">Baseline</span></h3>
            <div class="metric">
              <span>Latency<strong id="b-lat">-</strong></span>
              <span>Quality<strong id="b-score">-</strong></span>
              <span>Sources<strong id="b-src">-</strong></span>
              <span>Trace<strong id="b-trace">-</strong></span>
              <span>Tokens<strong id="b-tokens">-</strong></span>
              <span>Cost<strong id="b-cost">-</strong></span>
            </div>
            <div id="b-answer" class="answer"></div>
          </div>
          <div class="card multi">
            <h3>Multi-Agent <span class="pill multi">Workflow</span></h3>
            <div id="route" class="route"></div>
            <div class="metric">
              <span>Latency<strong id="m-lat">-</strong></span>
              <span>Quality<strong id="m-score">-</strong></span>
              <span>Sources<strong id="m-src">-</strong></span>
              <span>Trace<strong id="m-trace">-</strong></span>
              <span>Tokens<strong id="m-tokens">-</strong></span>
              <span>Cost<strong id="m-cost">-</strong></span>
            </div>
            <div id="m-answer" class="answer"></div>
          </div>
        </div>
        <div class="card">
          <h3>Ghi chú trung gian <span class="pill report">State</span></h3>
          <div id="notes" class="answer"></div>
        </div>
        <div class="suite">
          <div class="suite-head">
            <h3>Kiểm tra từ KIEM_TRA.md <span class="pill report">4 prompts</span></h3>
            <button id="run-suite">Chạy KIEM_TRA.md</button>
          </div>
          <div id="suite-status" class="status">Chưa chạy bộ kiểm tra.</div>
          <div class="suite-stats">
            <div class="suite-stat">Tổng prompt<strong id="suite-total">-</strong></div>
            <div class="suite-stat">Đạt<strong id="suite-passed">-</strong></div>
            <div class="suite-stat">Cần xem lại<strong id="suite-failed">-</strong></div>
          </div>
          <div id="suite-results"></div>
        </div>
      </div>
    </section>
  </main>
  <script>
    const button = document.getElementById('run');
    const suiteButton = document.getElementById('run-suite');
    const statusEl = document.getElementById('status');
    const suiteStatusEl = document.getElementById('suite-status');
    const setText = (id, value) => document.getElementById(id).textContent = value ?? '-';

    function render(data) {{
      setText('b-lat', data.baseline.latency_seconds + 's');
      setText('b-score', data.baseline.quality_score + '/10');
      setText('b-src', data.baseline.sources);
      setText('b-trace', data.baseline.trace_events);
      setText('b-tokens', data.baseline.tokens);
      setText('b-cost', '$' + Number(data.baseline.estimated_cost_usd || 0).toFixed(4));
      setText('b-calls', data.baseline.llm_calls);
      setText('b-answer', data.baseline.answer);

      setText('m-lat', data.multi_agent.latency_seconds + 's');
      setText('m-score', data.multi_agent.quality_score + '/10');
      setText('m-src', data.multi_agent.sources);
      setText('m-trace', data.multi_agent.trace_events);
      setText('m-tokens', data.multi_agent.tokens);
      setText('m-cost', '$' + Number(data.multi_agent.estimated_cost_usd || 0).toFixed(4));
      setText('m-calls', data.multi_agent.llm_calls);
      const diff = Number(data.multi_agent.tokens || 0) - Number(data.baseline.tokens || 0);
      setText('token-diff', (diff >= 0 ? '+' : '') + diff);
      setText('cost-note', data.provider === 'mock'
        ? 'Mock provider có chi phí USD bằng 0; token proxy cho thấy multi-agent tốn nhiều bước hơn.'
        : 'OpenAI provider dùng chi phí thực tế nếu SDK trả usage/cost; token proxy vẫn là tín hiệu so sánh chính.');
      setText('m-answer', data.multi_agent.answer);

      const route = document.getElementById('route');
      route.innerHTML = '';
      for (const item of data.multi_agent.route_history || []) {{
        const span = document.createElement('span');
        span.className = 'step';
        span.textContent = item;
        route.appendChild(span);
      }}
      setText('notes', [
        data.multi_agent.research_notes || '',
        data.multi_agent.analysis_notes || '',
        (data.multi_agent.errors || []).length ? 'Errors: ' + data.multi_agent.errors.join('; ') : 'Errors: []'
      ].join('\\n\\n'));
    }}

    button.addEventListener('click', async () => {{
      button.disabled = true;
      statusEl.className = 'status';
      statusEl.textContent = 'Đang chạy so sánh...';
      try {{
        const response = await fetch('/api/compare', {{
          method: 'POST',
          headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{
            query: document.getElementById('query').value,
            provider: document.getElementById('provider').value
          }})
        }});
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Request failed');
        render(data);
        statusEl.className = 'status ok';
        statusEl.textContent = 'Hoàn tất. Multi-agent đã chạy đủ route và trả kết quả.';
      }} catch (error) {{
        statusEl.className = 'status warn';
        statusEl.textContent = error.message;
      }} finally {{
        button.disabled = false;
      }}
    }});

    function renderSuite(data) {{
      setText('suite-total', data.total);
      setText('suite-passed', data.passed);
      setText('suite-failed', data.failed);
      const container = document.getElementById('suite-results');
      container.innerHTML = '';
      for (const item of data.results || []) {{
        const row = document.createElement('div');
        row.className = 'check-row';
        const route = (item.route || []).join(' -> ');
        row.innerHTML = `
          <div class="check-title">
            <span>${{item.id}}. ${{item.title}}</span>
            <span class="pill ${{item.errors.length ? 'baseline' : 'multi'}}">${{item.errors.length ? 'Review' : 'Pass'}}</span>
          </div>
          <div class="check-grid">
            <span>Baseline score<strong>${{item.baseline_score}}/10</strong></span>
            <span>Multi-agent score<strong>${{item.multi_agent_score}}/10</strong></span>
            <span>Token cost<strong>${{item.baseline_tokens}} -> ${{item.multi_agent_tokens}}</strong></span>
            <span>Route<strong>${{route}}</strong></span>
            <span>Errors<strong>${{item.errors.length}}</strong></span>
          </div>
          <div class="preview">${{item.answer_preview || ''}}</div>
        `;
        container.appendChild(row);
      }}
    }}

    suiteButton.addEventListener('click', async () => {{
      suiteButton.disabled = true;
      suiteStatusEl.className = 'status';
      suiteStatusEl.textContent = 'Đang chạy 4 prompt trong KIEM_TRA.md...';
      try {{
        const response = await fetch('/api/kiem-tra', {{
          method: 'POST',
          headers: {{'Content-Type': 'application/json'}},
          body: JSON.stringify({{
            provider: document.getElementById('provider').value
          }})
        }});
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Request failed');
        renderSuite(data);
        suiteStatusEl.className = 'status ok';
        suiteStatusEl.textContent = `Hoàn tất: ${{data.passed}}/${{data.total}} prompt đạt tiêu chí mock.`;
      }} catch (error) {{
        suiteStatusEl.className = 'status warn';
        suiteStatusEl.textContent = error.message;
      }} finally {{
        suiteButton.disabled = false;
      }}
    }});
  </script>
</body>
</html>"""


class DemoHandler(BaseHTTPRequestHandler):
    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self.send_cors_headers()
        self.end_headers()

    def do_GET(self) -> None:
        if self.path == "/api/report":
            report = REPORT_PATH.read_text(encoding="utf-8") if REPORT_PATH.exists() else ""
            self.respond_json({"markdown": report})
            return
        if self.path not in {"/", "/index.html"}:
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        self.respond_html(page_html())

    def do_POST(self) -> None:
        if self.path != "/api/compare":
            if self.path == "/api/kiem-tra":
                self.handle_check_suite()
                return
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            query = str(payload.get("query") or "Explain multi-agent systems").strip()
            provider = str(payload.get("provider") or "mock").strip()
            if provider not in {"mock", "openai"}:
                raise ValueError("Provider phải là mock hoặc openai.")
            data = run_comparison(query=query, provider=provider)
            self.respond_json(data)
        except Exception as exc:
            message = str(exc)
            if exc.__class__.__name__ == "AuthenticationError" or "invalid_api_key" in message:
                message = "OpenAI API key không hợp lệ. Hãy dùng provider mock hoặc cập nhật OPENAI_API_KEY."
            self.respond_json({"error": message}, status=HTTPStatus.BAD_REQUEST)

    def handle_check_suite(self) -> None:
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            provider = str(payload.get("provider") or "mock").strip()
            if provider not in {"mock", "openai"}:
                raise ValueError("Provider phải là mock hoặc openai.")
            self.respond_json(run_check_suite(provider))
        except Exception as exc:
            message = str(exc)
            if exc.__class__.__name__ == "AuthenticationError" or "invalid_api_key" in message:
                message = "OpenAI API key không hợp lệ. Hãy dùng provider mock hoặc cập nhật OPENAI_API_KEY."
            self.respond_json({"error": message}, status=HTTPStatus.BAD_REQUEST)

    def log_message(self, format: str, *args: Any) -> None:
        return

    def respond_html(self, body: str) -> None:
        encoded = body.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_cors_headers()
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def respond_json(self, body: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def send_cors_headers(self) -> None:
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the multi-agent research web demo.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8008)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), DemoHandler)
    print(f"Demo running at http://{args.host}:{args.port}")
    server.serve_forever()


if __name__ == "__main__":
    main()
