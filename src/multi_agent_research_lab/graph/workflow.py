"""Workflow orchestration for the multi-agent research system."""

from collections.abc import Callable

from multi_agent_research_lab.agents import AnalystAgent, ResearcherAgent, SupervisorAgent, WriterAgent
from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.config import Settings, get_settings
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.observability.tracing import trace_span


class MultiAgentWorkflow:
    """Builds and runs the multi-agent workflow.

    Keep orchestration here; keep agent internals in `agents/`.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        supervisor: SupervisorAgent | None = None,
        researcher: ResearcherAgent | None = None,
        analyst: AnalystAgent | None = None,
        writer: WriterAgent | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.supervisor = supervisor or SupervisorAgent(self.settings)
        self.workers: dict[str, BaseAgent] = {
            "researcher": researcher or ResearcherAgent(),
            "analyst": analyst or AnalystAgent(),
            "writer": writer or WriterAgent(),
        }

    def build(self) -> dict[str, Callable[[ResearchState], ResearchState]]:
        """Create a lightweight graph mapping.

        LangGraph can be swapped in later, but this explicit runner keeps the lab usable
        without optional dependencies.
        """

        return {"supervisor": self.supervisor.run, **{name: agent.run for name, agent in self.workers.items()}}

    def run(self, state: ResearchState) -> ResearchState:
        """Execute the graph and return final state."""

        graph = self.build()
        while True:
            with trace_span("supervisor", {"iteration": state.iteration}) as span:
                state = graph["supervisor"](state)
            state.add_trace_event("span.supervisor", span)

            route = state.route_history[-1]
            if route == "done":
                break

            worker = graph.get(route)
            if worker is None:
                state.errors.append(f"Unknown route from supervisor: {route}")
                break

            try:
                with trace_span(route, {"iteration": state.iteration}) as span:
                    state = worker(state)
                state.add_trace_event(f"span.{route}", span)
            except Exception as exc:
                state.errors.append(f"{route} failed: {exc}")
                state.add_trace_event("workflow.error", {"route": route, "error": str(exc)})
                break

            if state.iteration >= self.settings.max_iterations:
                state.errors.append("Workflow stopped by max-iteration guardrail.")
                break

        return state
