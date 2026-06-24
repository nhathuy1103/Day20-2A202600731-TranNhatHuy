"""Optional critic agent implementation for bonus work."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import AgentName, AgentResult
from multi_agent_research_lab.core.state import ResearchState


class CriticAgent(BaseAgent):
    """Optional fact-checking and safety-review agent."""

    name = "critic"

    def run(self, state: ResearchState) -> ResearchState:
        """Validate final answer and append lightweight findings."""

        if not state.final_answer:
            finding = "Critic finding: final answer is missing."
            state.errors.append(finding)
        elif state.sources and "Sources:" not in state.final_answer and "[" not in state.final_answer:
            finding = "Critic finding: final answer should include visible source references."
            state.errors.append(finding)
        else:
            finding = "Critic finding: final answer has the required structure and source visibility."
        state.agent_results.append(AgentResult(agent=AgentName.CRITIC, content=finding))
        state.add_trace_event("critic.complete", {"finding": finding})
        return state
