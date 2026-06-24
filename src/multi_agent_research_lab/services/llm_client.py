"""LLM client abstraction.

Production note: agents should depend on this interface instead of importing an SDK directly.
The default behavior is a deterministic local mock so tests and demos run without API keys.
Set ``OPENAI_API_KEY`` to use the real OpenAI provider.
"""

from dataclasses import dataclass
from typing import Any

from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from multi_agent_research_lab.core.config import Settings, get_settings


@dataclass(frozen=True)
class LLMResponse:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None


class LLMClient:
    """Provider-agnostic LLM client with OpenAI and local mock backends."""

    def __init__(self, settings: Settings | None = None, provider: str | None = None) -> None:
        self.settings = settings or get_settings()
        requested_provider = provider or self.settings.llm_provider
        if requested_provider == "auto":
            requested_provider = "openai" if self.settings.openai_api_key else "mock"
        if requested_provider not in {"openai", "mock"}:
            raise ValueError("LLM provider must be one of: auto, openai, mock")
        self.provider = requested_provider

    def complete(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Return a model completion from the configured provider."""

        if self.provider == "openai":
            return self._complete_openai(system_prompt, user_prompt)
        return self._complete_mock(system_prompt, user_prompt)

    @retry(
        retry=retry_if_exception(lambda exc: _is_retryable_provider_error(exc)),
        wait=wait_exponential(multiplier=1, min=1, max=8),
        stop=stop_after_attempt(3),
        reraise=True,
    )
    def _complete_openai(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Call OpenAI Chat Completions with retry and usage capture."""

        try:
            from openai import OpenAI
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise RuntimeError("Install the llm extra to use OpenAI: pip install -e .[llm]") from exc

        client = OpenAI(api_key=self.settings.openai_api_key, timeout=self.settings.timeout_seconds)
        response = client.chat.completions.create(
            model=self.settings.openai_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.2,
        )
        message = response.choices[0].message.content or ""
        usage: Any = getattr(response, "usage", None)
        return LLMResponse(
            content=message.strip(),
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
            cost_usd=None,
        )

    def _complete_mock(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        """Produce deterministic content for offline tests and classroom demos."""

        role_prompt = system_prompt.lower()
        tokens = max(1, len(user_prompt.split()))
        if "researcher" in role_prompt:
            content = (
                "Research notes:\n"
                "- Multi-agent systems split work into specialized roles with explicit handoffs.\n"
                "- Reliable implementations keep shared state, max-iteration guardrails, tracing, "
                "and fallback behavior.\n"
                "- Benchmarks should compare quality, latency, cost, citation coverage, and failures."
            )
        elif "analyst" in role_prompt:
            content = (
                "Analysis notes:\n"
                "- Use multi-agent workflows when tasks need search, critique, synthesis, or auditability.\n"
                "- Single-agent baselines are faster and cheaper for simple questions.\n"
                "- The main risks are routing loops, stale evidence, and unclear ownership between agents."
            )
        elif "writer" in role_prompt:
            content = (
                "Final answer:\n"
                "A strong multi-agent research assistant uses a Supervisor to route work, a Researcher "
                "to gather evidence, an Analyst to structure trade-offs, and a Writer to produce the final "
                "response. The design is most valuable for complex research tasks because every step is "
                "visible in shared state and trace logs. For simple tasks, a single-agent baseline remains "
                "a useful comparison because it usually has lower latency and cost."
            )
        else:
            content = (
                "Baseline answer:\n"
                "A single-agent baseline can answer directly, but it should still record latency, trace data, "
                "and source limitations so it can be compared fairly with the multi-agent workflow."
            )

        return LLMResponse(content=content, input_tokens=tokens, output_tokens=len(content.split()))


def _is_retryable_provider_error(exc: BaseException) -> bool:
    """Retry transient provider failures, but fail fast for invalid credentials or bad requests."""

    non_retryable = {"AuthenticationError", "BadRequestError", "PermissionDeniedError", "NotFoundError"}
    return exc.__class__.__name__ not in non_retryable
