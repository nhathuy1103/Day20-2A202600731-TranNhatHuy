"""Command-line entrypoint for the lab starter."""

from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel

from multi_agent_research_lab.agents import AnalystAgent, ResearcherAgent, SupervisorAgent, WriterAgent
from multi_agent_research_lab.core.config import get_settings
from multi_agent_research_lab.core.schemas import ResearchQuery
from multi_agent_research_lab.core.state import ResearchState
from multi_agent_research_lab.graph.workflow import MultiAgentWorkflow
from multi_agent_research_lab.observability.logging import configure_logging
from multi_agent_research_lab.services.llm_client import LLMClient
from multi_agent_research_lab.services.search_client import SearchClient

app = typer.Typer(help="Multi-Agent Research Lab starter CLI")
console = Console()


def _init() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)


@app.command()
def baseline(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
    provider: Annotated[
        str | None,
        typer.Option("--provider", help="LLM provider: auto, openai, or mock"),
    ] = None,
) -> None:
    """Run a single-agent baseline."""

    _init()
    try:
        response = LLMClient(provider=provider).complete(
            system_prompt=(
                "You are a single-agent research baseline. Answer directly, mention limitations, "
                "and keep the response concise."
            ),
            user_prompt=query,
        )
    except Exception as exc:
        _show_provider_error(exc)
        raise typer.Exit(code=1) from exc
    console.print(Panel.fit(response.content, title="Single-Agent Baseline"))


@app.command("multi-agent")
def multi_agent(
    query: Annotated[str, typer.Option("--query", "-q", help="Research query")],
    provider: Annotated[
        str | None,
        typer.Option("--provider", help="LLM provider: auto, openai, or mock"),
    ] = None,
) -> None:
    """Run the multi-agent workflow."""

    _init()
    settings = get_settings()
    llm_client = LLMClient(settings=settings, provider=provider)
    search_client = SearchClient(settings=settings)
    state = ResearchState(request=ResearchQuery(query=query))
    workflow = MultiAgentWorkflow(
        settings=settings,
        supervisor=SupervisorAgent(settings),
        researcher=ResearcherAgent(search_client=search_client, llm_client=llm_client),
        analyst=AnalystAgent(llm_client=llm_client),
        writer=WriterAgent(llm_client=llm_client),
    )
    result = workflow.run(state)
    console.print(result.model_dump_json(indent=2))


def _show_provider_error(exc: Exception) -> None:
    message = str(exc)
    if exc.__class__.__name__ == "AuthenticationError" or "invalid_api_key" in message:
        message = (
            "OpenAI authentication failed. Check OPENAI_API_KEY in .env, or run with "
            "`--provider mock` while testing locally."
        )
    console.print(Panel.fit(message, title="LLM Provider Error", style="red"))


if __name__ == "__main__":
    app()
