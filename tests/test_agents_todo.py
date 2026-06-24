from multi_agent_research_lab.agents import AnalystAgent, ResearcherAgent, SupervisorAgent, WriterAgent
from multi_agent_research_lab.core.config import Settings
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.services.llm_client import LLMClient
from multi_agent_research_lab.services.search_client import SearchClient


def test_supervisor_routes_to_researcher_first() -> None:
    state = ResearchState(request=ResearchQuery(query="Explain multi-agent systems"))
    result = SupervisorAgent(Settings(_env_file=None)).run(state)
    assert result.route_history == ["researcher"]


def test_worker_agents_populate_shared_state() -> None:
    settings = Settings(_env_file=None)
    llm_client = LLMClient(settings=settings, provider="mock")
    search_client = SearchClient(settings=settings)
    state = ResearchState(request=ResearchQuery(query="Explain multi-agent systems"))
    state = ResearcherAgent(search_client=search_client, llm_client=llm_client).run(state)
    state = AnalystAgent(llm_client=llm_client).run(state)
    state = WriterAgent(llm_client=llm_client).run(state)

    assert state.sources
    assert state.research_notes
    assert state.analysis_notes
    assert state.final_answer
    assert [item.agent for item in state.agent_results]


def test_workflow_completes_with_mock_clients() -> None:
    settings = Settings(_env_file=None)
    llm_client = LLMClient(settings=settings, provider="mock")
    search_client = SearchClient(settings=settings)
    state = ResearchState(request=ResearchQuery(query="Explain multi-agent systems"))
    result = MultiAgentWorkflow(
        settings=settings,
        supervisor=SupervisorAgent(settings),
        researcher=ResearcherAgent(search_client=search_client, llm_client=llm_client),
        analyst=AnalystAgent(llm_client=llm_client),
        writer=WriterAgent(llm_client=llm_client),
    ).run(state)

    assert result.final_answer
    assert result.route_history == ["researcher", "analyst", "writer", "done"]
    assert not result.errors
