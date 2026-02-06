""" Graph builder for the storytelling system."""
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver


from src.state.schemas import StoryState
from src.graph.nodes import (
    create_agent_node,
    planning_node,
    error_handler_node,
    completion_check_node,
)
from src.graph.edges import (
    route_after_planning,
    route_after_narrator,
    route_after_editor,
    route_completion,
    route_from_error,
)
import structlog

logger = structlog.get_logger()


def build_storytelling_graph(
    checkpointer: BaseCheckpointSaver | None = None,
    interrupt_before: list[str] | None = None,
    interrupt_after: list[str] | None = None,
) -> StateGraph:
    """ 
    Build and compile the storytelling multi-agent graph.

    Args:
        checkpointer: State persistence backend
        interrupt_before: Nodes to pause before (for human-in-the-loop)
        interrupt_after: Nodes to pause after

    Returns:
     Complied StateGraph ready for invocation
    """

    # Initialization graph with sate schema
    graph = StateGraph(StoryState)

    # =========================================
    #  Add nodes
    # =========================================
    graph.add_node("planner", planning_node)
    graph.add_node("character", create_agent_node("character"))
    graph.add_node("narrator", create_agent_node("narrator"))
    graph.add_node("editor", create_agent_node("editor"))
    graph.add_node("finalizer", create_agent_node("finalizer"))
    graph.add_node("error_handler", error_handler_node)
    graph.add_node("completion_check", completion_check_node)

    #====================================
    # Add edges 
    #====================================

    # Entry point
    graph.add_edge(START, "planner")

    # Planning -> Character development
    graph.add_conditional_edges(
        "planner",
        route_after_planning,
        {
            "character": "character",
            "error_handler": "error_handler",
        }
    )

    # character -> Narrator (start writing)
    graph.add_edge("character", "narrator")

    # Narrator -> Editor
    graph.add_conditional_edges(
        "narrator",
        route_after_narrator,
        {
            "editor": "editor",
            "completion_check": "completion_check",
            "error_handler": "error_handler",
        }
    )

    # Editor -> completion check
    graph.add_conditional_edges(
        "editor",
        route_after_editor,
        {
            "completion_check": "completion_check",
            "error_handler": "error_handler",
        }
    )

    # Completion check -> Continue or finish
    graph.add_conditional_edges(
        "completion_check",
        route_completion,
        {
            "narrator": "narrator",
            "finalizer": "finalizer",
            END:END,
        }
    )

    # finalizer -> End
    graph.add_edge("finalizer", END)

    # Error handler routing
    graph.add_conditional_edges(
        "error_handler",
        route_from_error,
        {
            "narrator": "narrator",
            "editor": "editor",
            "character": "character",
            "planner": "planner",
            END:END,
        }
    )
    #=================================================
    # Compile
    #=================================================
    logger.info("graph_compiled", nodes=list(graph.nodes.keys()))

    return graph.compile(
        checkpointer=checkpointer or MemorySaver(),
        interrupt_before=interrupt_before,
        interrupt_after=interrupt_after,
    )

def build_simple_graph(checkpointer: BaseCheckpointSaver | None=None):
    """
    Build a simplified linear graph for testing.

    Flow: planner -> narrator -> editor -> END
    """
    graph = StateGraph(StoryState)

    graph.add_node("planner", planning_node)
    graph.add_node("narrator", create_agent_node("narrator"))
    graph.add_node("editor", create_agent_node("editor"))

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "narrator")
    graph.add_edge("narrator", "editor")
    graph.add_edge("editor", END)

    return graph.compile(checkpointer=checkpointer)
    