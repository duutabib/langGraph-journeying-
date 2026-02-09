import asyncio
import argparse
from contextlib import asynccontextmanager
from typing import AsyncGenerator


from langchain_anthropic import ChatAnthropic
from langgraph.checkpoint.memory import MemorySaver

from src.config.settings import get_settings, Container
from src.state.schemas import StoryRequest, create_initial_state, StoryResponse
from src.graph.builder import build_storytelling_graph
from src.agents.narrator import NarratorAgent
from src.agents.editor_agent import EditorAgent
from src.agents.base import AgentRegistry
from src.utils.logging import configure_logging, get_logger, LogContext
from src.utils.metrics import SessionMetrics
from src.utils.error_handling import invoke_with_retry


logger = get_logger(__name__)


# =====================================================
# Application LifeCycle
# =====================================================
@asynccontextmanager
async def lifespan() -> AsyncGenerator[dict, None]:
    """
    Manage application lifecycle.

    Sets up:
     - Logging
     - Model instances
     - Agent registry
     - Graph compilation

     Yields context dict with initialized components.
    """
    settings = get_settings()
    configure_logging(settings.log_level, json_format=False)

    logger.info(
        "application_starting",
        model=settings.model_name,
        log_level=settings.log_level,
    )

    # Initialize model
    model = ChatAnthropic(
        model=settings.model_name,
        api_ley=settings.anthropic_api_key,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature,
    )

    # Initialize and register agents
    agents = {
        "narrator": NarratorAgent(model),
        "editor": EditorAgent(model),
        "character": CharacterAgent(model),
        # Add planner and finalizer agents
    }

    for agent in agents.values():
        AgentRegistry.register(agent)

    # Choose checkpointer baseed on settings
    if settings.checkpoint_backend == "memory":
        checkpointer = MemorySaver()
    elif settings.checkpoint_backend == "postgres":
        # from langgraph.checkpoint.postgres import PostgresSaver
        # checkpointer = PostgresSaver(settings.
        # postgres_connection_string)
        checkpointer = MemorySaver() # Fallback
    else:
        checkpointer = MemorySaver()

    # Build graph
    graph = build_storytelling_graph(checkpointer=checkpointer)


    # Register in container
    Container.register("model", model)
    Container.register("graph", graph)
    Container.register("settings", settings)


    context = {
        "graph": graph,
        "model": model,
        "settings": settings,
    }

    logger.info("application_ready")


    try: 
        yield context

    finally:
        logger.info("application_shutting_down")
        Container.clear()

# ==========================================
# Story Generation
# ==========================================

async def generate_story(
    graph,
    request: StoryRequest,
    session_id: str | None = None,
) -> StoryResponse:
    """
    Generate a complete story from a request.

    Args:
        graph: Complied storytelling graph
        request: Validate story request
        session_id: Optional session ID for tracking
        
    Returns:
        StoryResponse with completed Story
    """
    import uuid

    session_id = sessiod_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": session_id}}
    
    with LogContext(session_id=session_id):
        logger.info(
            "story_generation_started",
            genre=request.genre,
            chapters=request.target_chapters,
        )

        metrics = SessionMetrics(session_id=session_id)

        # Create initial state
        initial_state - create_initial_state(request)
        initial_state["messages"] = [
            {"role": "user", "content": request.prompt}
        ]


        # Run graph with retry
        try:
            final_state = await invoke_with_retry(
                graph,
                initail_state,
                config,
            )

            metrics.chapters_generated = len(final_state.get("chapters", {}))

            logger.info(
                "story_generation_complete",
                **metrics.to_dict(),
            )

            # Format response
            return StoryResponse(
                title=final_state.get("title", "Untitled"),
                genre=final_state.get("genre", request.genre),
                chapters=[
                    {
                        "number": num,
                        "title": f"Chapter {num}",
                        "content": content,
                    }
                    for num, content in sorted(
                        final_state.get("chapters", {}).items()
                    )
                ],
                characters=[
                    char_data
                    for char_data in final_state.get(
                        "characters", {}
                    ).values()
                ],
                total_words=sum(
                    len(c.split())
                    for c in final_state.get("chapters", {}).values()    
                ),
                generation_metadata=metrics.to_dict(),
            )
        
        except Exception as e:
            logger.error("story_generation_failed", error=str(e))
            raise

# =========================================
#  ClI Interface
# =========================================
def parse_args() -> argparse.Namespace:
    """Parse command line args. """
    parser = argparse.ArgumentParser(
        description="Generate storoes using multi-agent AI system"
    )

    parser.add_argument(
        '--prompt', "-p",
        type=str,
        help="Story prompt or concept",
    )
    parser.add_argument(
        "--chapters", "-c",
        type=int,
        default=5,
        help="Number of chapters",
    )
    parser.add_argument(
        "--tone", "-t",
        type=str,
        default="neutral",
        choices=["dark", "light", "neutral", "humorous",
        "dramatic"],
        help="Story tone",
    )
    parser.add_argument(
        "--interactive", "-i",
        action='store_true',
        help="Run in interactive mode",
    )
    parser.add_argument(
        "--output", "-o",
        type=str,
        help="Output file path",
    )

    return parser.parse_args()


async def interactive_mode(graph) -> None:
    """ Run in interactive mode with prompts."""
    print("\n Story Generation System")
    print("=" * 40)

    while True:
        prompt = input("\nEnter story prompt (or 'quit' to exit):").strip()

        if prompt.lower() in ("quit", "exit", "q"):
            break 

        if len(prompt) < 10:
            print("Prompt too short. Please provide more detial.")
            continue

        genre = input("Genre [fantasy]: ").strip() or "fantasy"
        chapters = input("Chapters [5]: ").strip() or "5"

        try:
            request = StoryRequest(
                prompt=prompt,
                genre=genre,
                target_chapters=int(chapters),
            )

            print("\n Generating Story...")
            response = await generate_story(graph, request)

            print(f"\n {response.title}")
            print(f"Genre: {response.genre}")
            print(f"Chapters: {response.chapters}")
            print(f"Words: {response.total_words:,}")


            for chapter in response.chapters:
                print(f"\n--- Chapter {chapter['number']} ---")
                print(chapter["content"][:500] + "...")

        except Exception as e:
            print(f"\n Error: {e}")


async def main() -> None:
    """Main entry point."""
    args = parse_args()

    async with lifespan() as context:
        graph = context['graph']

        if args.interactive_mode:
            await interactive_mode(graph)
        elif args.prompt:
            request = StoryRequest(
                prompt=args.prompt,
                genre=args.genre,
                target_chapters=args.chapters,
                tone=args.tone,
            )

            response = await generate_story(graph, request)

            # Output results
            if args.output:
                import json
                with open(args.output, "w") as f:
                    json.dump(response.model_dump(), f, indent=2)
                print(f"Story saved to {args.output}")
            
            else:
                print(f"\n {response.title}")
                for chapter in response.chapters:
                    print(f"\n--- Chapter {chapter['number']} ---")
                    print(chapter["content"])
        else:
            print("Please provide --prompt or use --interactive mode")
            print("Run with --help for usage information")



if __name__ == "__main__":
    asyncio.run(main())