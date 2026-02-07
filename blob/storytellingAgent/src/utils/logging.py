import sys
import logging
from typing import any
import structlog
from structlog.types import Processor


def configure_logging(
    log_level: str = "INFO",
    json_format: bool = True,
) -> None:
    """
     Configure structured logging for the application.

     Args:
        log_level: Minimum log level
        json_format: If True, output JSON; if False
        console-friendly format
    """

    # Shared processors for both structlog and stdlib
    shared_processors: list[Processor] = [
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
    ]

    if json_format:
        renderer = structlog.processors.JSONRenderer()
    else:
        # Development: Console-friendly output
        renderer = structlog.dev.ConsoleRenderer(colors=True)
    
    structlog.configure(
        processors=[
            *shared_processors,
            structlog.processors.format_exc_info,
            structlog.processors.UnicodeDecoder(),
            renderer,
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )

    # Configure stdlib logging to use structlog
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level),
    )


def get_logger(name: str | None = None) -> structlog.BounderLogger:
    """Get a logger instance."""
    return structlog.get_logger(name)


# ===================================================
# Logging Context Manager
# ===================================================
class LogContext:
    """Context manager for addding context to all logs within 
    scope."""

    def __init__(self, **context: any):
        self.context = context
        self.token = None

    def __enter__(self):
        self.token = structlog.contextvars.bind_contextvars(
            **self.context
        )
        return self
    
    def __exit__(self, *args):
        structlog.contextvars.unbind_contextvars(*self.context.keys())

    