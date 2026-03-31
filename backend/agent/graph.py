"""
LangGraph ReAct agent graph.

Graph topology:
    START → [agent] → should_continue → [tools] → [agent] → ... → END

The agent node calls the LLM; if it returns tool_calls the tools node
executes them and loops back. Otherwise the graph ends.
"""

import os

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import BaseMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from agent.state import AgentState
from agent.tools import get_tools


def _should_continue(state: AgentState) -> str:
    """Route to tools if the last message has tool calls, otherwise end."""
    last: BaseMessage = state["messages"][-1]
    if hasattr(last, "tool_calls") and last.tool_calls:
        return "tools"
    return END


def build_graph_with_tools(tools: list):
    """
    Compile and return a LangGraph ReAct graph using the given tools list.

    Accepts an explicit tools list so the same function can be used both
    for the default startup path and the MCP lifespan path (see main.py).
    """
    llm = ChatAnthropic(
        model=os.getenv("LLM_MODEL", "claude-3-5-haiku-20241022"),
        temperature=0,
    ).bind_tools(tools)

    tool_node = ToolNode(tools, handle_tool_errors=True)

    def agent_node(state: AgentState) -> dict:
        response = llm.invoke(state["messages"])
        return {"messages": [response]}

    graph = (
        StateGraph(AgentState)
        .add_node("agent", agent_node)
        .add_node("tools", tool_node)
        .add_edge(START, "agent")
        .add_conditional_edges("agent", _should_continue, ["tools", END])
        .add_edge("tools", "agent")
        .compile(checkpointer=InMemorySaver())
    )
    return graph


# Module-level singleton — loaded once at startup using the default tool list.
# When using MCP tools, main.py's lifespan sets app.state.agent_graph instead
# and routes.py reads from there (see comments in both files).
agent_graph = build_graph_with_tools(get_tools())
