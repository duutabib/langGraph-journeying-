import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Generator
import structlog


logger = structlog.get_logger()


@dataclass
class AgentMetrics:
    """Metrics for a single agent invocation."""
    agent_name: str
    start_time: float
    end_time: float | None = None   
    tokens_used: int = 0
    success: bool = True
    error: str | None = None

    @property
    def duration_ms(self) -> float:
        if self.end_time is None:
            return 0
        return (self.end_time - self.start_time) * 1000

@dataclass
class SessionMetrics:
    """Metrics for an entire story generation session."""
    session_id: str
    start_time: float = field(default_factory=time.time)
    agent_invocations: list[AgentMetrics] = field(default_factory=list)
    total_tokens: int = 0
    chapters_generated: int = 0
    errors: int = 0


    def add_agent_metrics(self, metrics: AgentMetrics) -> None:
        self.agent_invocations.append(metrics)
        self.total_tokens +=metrics.tokens_used
        if not metrics.success:
            self.errors += 1

    @property
    def duration_seconds(self) -> float:
        return time.time() - self.start_time
    
    def to_dict(self) -> dict:
        return {
            "session_id": self.session_id,
            "duration_seconds": self.duration_seconds,
            "total_tokens": self.total_tokens,
            "chapters_generated": self.chapters_generated,
            "errors": self.errors,
            "agent_count": len(self.agent_invocations),
        }

@contextmanager
def track_agent_execution(
    agent_name: str,
    session_metrics: SessionMetrics | None = None,
) -> Generator[AgentMetrics, None, None]:
    """ 
    Context Manager to track agent execution metrics.

    Usage:
        with track_agent_execution("narrator", session) as 
        metrics:
            result = agent.invoke(state)
            metrics.tokens_used = result.get("tokens", 0)
    """
    metrics = AgentMetrics(
        agent_name=agent_name,
        start_time=time.time(),
    )

    try:
        yield metrics
        metrics.succes = True
    except Exception as e:
        metrics.success = False
        metrics.error = str(e)
        raise
    finally:
        metrics.end_time = time.time()

        if session_metrics:
            session_metrics.add_agent_metrics(metrics)

        logger.info(
            "agent_execution_complete",
            agent=agent_name,
            duration_ms=metrics.duration_ms,
            success=metrics.success,
            tokens=metrics.tokens_used,
        )


