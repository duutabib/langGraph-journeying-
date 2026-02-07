import asyncio
from typing import TypeVar, Callable, any
from functools import wraps
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from langchain_core.exceptions import OutputParserException
from anthropic import (
    APIError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
)
import structlog

logger = structlog.get_logger()

T = TypeVar("T")

# ========================================
# Custom Exceptions
# ========================================
class StoryGenerationError(Exception):
    """ Base exception for story generation errors."""
    pass


class AgentError(StoryGenerationError):
    """Error during agent execution."""
    def __init__(self, agent_name: str, message: str):
        self.agent_name = agent_name
        super().__init__(f"Agent '{agent_name}' failed: {message}")
    
class StateError(StoryGenerationError):
    """ Error related to state management. """
    pass

class MaxIterationsError(StoryGenerationError):
    """Graph exceeded maximum iterations."""
    pass


#=================================================
#  Retry decorators
#=================================================
def retry_on_api_error(
    max_attempts: int = 3,
    min_wait: float = 1,
    max_wait: float = 60,
):
    """
    Decorator for retrying on API errors with 
    exponential backoff.

    Handles:
        - Rate limits (429)
        - Temporary API errors (5xx)
        - Connection issues
    """
    return retry(
        stop=stop_after_attempt(max_attempts),
        wait=wait_exponential(multiplier=1,
        min=min_wait, max=max_wait),
        retry=retry_if_exception_type((
            RateLimitError,
            APIConnectionError,
            APITimeoutError,
        )),
        before_sleep=before_sleep_log(
            logger,
            log_level=20
        )
    )

@retry_on_api_error()
async def invoke_with_retry(
    graph,
    input_state: dict,
    config: dict,
) -> dict:
    """
    Invoke graph with automatic retry on transient
    failures.
    """
    return await graph.ainvoke(input_state, config)


# =============================================
# Circuit Breaker Pattern
# =============================================

class CircuitBreaker:
    """
    Circuit breaker to prevent cascading failures.

    States:
    - CLOSED: Normal operation
    - OPEN: Failing, reject requests
    - HALF_OPEN: Testing if service recovered
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
    ): 
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.failures = 0
        self.last_failure_time: float | None = None
        self.state = "CLOSED"

    async def call(
        self,
        func: Callable[..., T],
        *args,
        **kwargs,
    ) -> T:
        """ Execute function with circuit breaker
        protection."""

        if self.state == "OPEN":
            if self._should_attempt_reset():
                self.state = "HALF_OPEN"
            else:
                raise StoryGenerationError("Circuit breaker is OPEN")

        try:
            result = await func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as e:
            self._on_failure()
            raise
    
    def _should_attempt_reset(self) -> bool:
        if self.last_failure_time is None: 
            return True
        elapsed = asyncio.get_running_loop() - self.last_failure_time
        return elapsed >= self.recovery_timeout

    def _on_success(self) -> None:
        self.failures = 0
        self.state = "CLOSED"
    
    def _on_failure(self) -> None:
        self.failures += 1
        self.last_failure_time = asyncio.get_running_loop()

        if self.failures >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(
                "circuit_breaker_opened",
                failures=self.failures,
            )

#=============================================
# Error Recovery Strategies
#=============================================
class ErrorRecoveryStrategy:
    """ Strategies for recovering from different error types"""

    @staticmethod
    def handle_rate_limit(state: dict, error: RateLimitError) -> dict:
        """ Handle rate limit by marking for retry. """
        return {
            "error": None,
            "next_agent": state.get("current_agent"),
            "_retry_after": getattr(error,
            "retry_after", 60),
        }


    @staticmethod
    def handle_output_parse_error(
        state: dict,
        error: OutputParserException
    ) -> dict:
        """ Handle output parsing errors by
        requesting retry with clearer prompt."""
        return {
            "error": None,
            "next_agent": state.get("current_agent"),
            "messages": state.get("messages", []) + [
                {
                    "role": "user",
                    "content": "Please format your response more clearly."
                }
            ],
        }

    @staticmethod
    def handle_unknown_error(state: dict, error: Exception) -> dict:
        """ Default error handling."""
        error_count = state.get("error_count", 0)

        if error_count >= 3:
            return {
                "error": str(error),
                "next_agent": "__end__",
            }

        return {
            "error": None,
            "error_count": error_count + 1,
            "next_agent": state.get("current_agent"),
        }