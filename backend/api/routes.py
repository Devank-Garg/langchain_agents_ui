"""
FastAPI routes:
    POST /api/threads          — create a new conversation thread
    POST /api/chat/stream      — SSE stream of agent events
"""

import json
import uuid

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from langchain_core.messages import HumanMessage
from pydantic import BaseModel

from agent.graph import agent_graph

router = APIRouter(prefix="/api")


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class ChatRequest(BaseModel):
    thread_id: str
    message: str


# ---------------------------------------------------------------------------
# Thread management
# ---------------------------------------------------------------------------

@router.post("/threads")
def create_thread():
    """Create a new conversation thread and return its ID."""
    return {"thread_id": str(uuid.uuid4())}


# ---------------------------------------------------------------------------
# Streaming chat endpoint
# ---------------------------------------------------------------------------

@router.post("/chat/stream")
async def stream_chat(body: ChatRequest, request: Request):
    """
    Stream agent events as Server-Sent Events.

    Event types emitted (each is a JSON object on a 'data:' line):
        {"type": "token",      "content": str}
        {"type": "tool_start", "tool_name": str, "tool_input": dict, "run_id": str}
        {"type": "tool_end",   "tool_name": str, "tool_output": str, "run_id": str}
        {"type": "done"}
        {"type": "error",      "message": str}

    MCP EXPANSION NOTE:
        When using MCP tools via the lifespan pattern, replace `agent_graph` with:
            graph = request.app.state.agent_graph
        and use that variable below instead of the module-level singleton.
    """
    # graph = request.app.state.agent_graph  # ← uncomment for MCP lifespan path

    async def event_generator():
        config = {"configurable": {"thread_id": body.thread_id}}
        input_state = {"messages": [HumanMessage(content=body.message)]}

        def sse(payload: dict) -> str:
            return f"data: {json.dumps(payload)}\n\n"

        try:
            async for event in agent_graph.astream_events(
                input_state, config=config, version="v2"
            ):
                kind = event["event"]

                if kind == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    # Only emit non-empty text content (skip tool-call chunks)
                    if chunk.content and isinstance(chunk.content, str):
                        yield sse({"type": "token", "content": chunk.content})

                elif kind == "on_tool_start":
                    yield sse({
                        "type": "tool_start",
                        "tool_name": event["name"],
                        "tool_input": event["data"].get("input", {}),
                        "run_id": event["run_id"],
                    })

                elif kind == "on_tool_end":
                    output = event["data"].get("output", "")
                    # ToolMessage objects have a .content attribute
                    if hasattr(output, "content"):
                        output = output.content
                    yield sse({
                        "type": "tool_end",
                        "tool_name": event["name"],
                        "tool_output": str(output),
                        "run_id": event["run_id"],
                    })

                elif kind == "on_chain_end" and event.get("name") == "LangGraph":
                    yield sse({"type": "done"})

        except Exception as e:
            yield sse({"type": "error", "message": str(e)})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
            "Connection": "keep-alive",
        },
    )
