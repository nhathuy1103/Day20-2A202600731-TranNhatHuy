"""Benchmark helpers for single-agent vs multi-agent."""

from time import perf_counter
from typing import Callable

from multi_agent_research_lab.core.schemas import BenchmarkMetrics
from multi_agent_research_lab.core.state import ResearchState


Runner = Callable[[str], ResearchState]


def run_benchmark(run_name: str, query: str, runner: Runner) -> tuple[ResearchState, BenchmarkMetrics]:
    """Measure latency, cost, citation visibility, and a simple quality proxy."""

    started = perf_counter()
    state = runner(query)
    latency = perf_counter() - started
    total_cost = sum(
        result.metadata.get("cost_usd") or 0.0
        for result in state.agent_results
        if result.metadata.get("cost_usd") is not None
    )
    has_cost = any(result.metadata.get("cost_usd") is not None for result in state.agent_results)
    quality = _score_quality(state)
    notes = (
        f"sources={len(state.sources)}; trace_events={len(state.trace)}; "
        f"errors={len(state.errors)}; final_answer={bool(state.final_answer)}"
    )
    metrics = BenchmarkMetrics(
        run_name=run_name,
        latency_seconds=latency,
        estimated_cost_usd=total_cost if has_cost else None,
        quality_score=quality,
        notes=notes,
    )
    return state, metrics


def _score_quality(state: ResearchState) -> float:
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
    return max(0.0, min(10.0, score))
