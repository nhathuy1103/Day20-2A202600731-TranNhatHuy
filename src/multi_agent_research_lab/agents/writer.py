"""Writer agent implementation."""

from multi_agent_research_lab.agents.base import BaseAgent
from multi_agent_research_lab.core.schemas import AgentName, AgentResult
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.services.llm_client import LLMClient


class WriterAgent(BaseAgent):
    """Produces final answer from research and analysis notes."""

    name = "writer"

    def __init__(self, llm_client: LLMClient | None = None) -> None:
        self.llm_client = llm_client or LLMClient()

    def run(self, state: ResearchState) -> ResearchState:
        """Populate `state.final_answer`."""

        citations = "\n".join(
            f"[{index}] {source.title} - {source.url or 'no url'}"
            for index, source in enumerate(state.sources, start=1)
        )
        response = self.llm_client.complete(
            system_prompt=(
                "You are the Writer in a multi-agent research workflow. Produce a clear final "
                "answer for the requested audience and cite source numbers when useful."
            ),
            user_prompt=(
                f"Query: {state.request.query}\n"
                f"Audience: {state.request.audience}\n"
                f"Research notes:\n{state.research_notes or ''}\n\n"
                f"Analysis notes:\n{state.analysis_notes or ''}\n\n"
                f"Available citations:\n{citations}"
            ),
        )
        final = response.content
        if state.sources and "[" not in final:
            final = f"{final}\n\nSources: " + ", ".join(
                f"[{index}] {source.title}" for index, source in enumerate(state.sources, start=1)
            )
        state.final_answer = final
        state.agent_results.append(
            AgentResult(
                agent=AgentName.WRITER,
                content=final,
                metadata={
                    "citation_count": len(state.sources),
                    "input_tokens": response.input_tokens,
                    "output_tokens": response.output_tokens,
                    "cost_usd": response.cost_usd,
                },
            )
        )
        state.add_trace_event("writer.complete", {"has_final_answer": bool(final)})
        return state
