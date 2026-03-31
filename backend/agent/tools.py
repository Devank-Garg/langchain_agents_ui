"""
Agent tools — standard tools + MCP expansion point.

To add MCP tools, see the commented block in get_tools() below.
"""

import ast
import operator as op
from langchain_core.tools import tool


# ---------------------------------------------------------------------------
# Standard tool: calculator
# ---------------------------------------------------------------------------

_SAFE_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.USub: op.neg,
}


def _safe_eval(node: ast.AST) -> float:
    """Recursively evaluate an AST node using only allowed operations."""
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp):
        op_fn = _SAFE_OPS.get(type(node.op))
        if op_fn is None:
            raise ValueError(f"Unsupported operator: {type(node.op).__name__}")
        return op_fn(_safe_eval(node.left), _safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return op.neg(_safe_eval(node.operand))
    raise ValueError(f"Unsupported expression node: {type(node).__name__}")


@tool
def calculator(expression: str) -> str:
    """Evaluates a mathematical expression and returns the numeric result.

    Supports: addition (+), subtraction (-), multiplication (*),
    division (/), exponentiation (**), parentheses, and unary minus.

    Args:
        expression: A mathematical expression string, e.g. '2 + 2' or '(10 * 5) / 2'

    Returns:
        The result as a string, or an error message if the expression is invalid.
    """
    try:
        tree = ast.parse(expression.strip(), mode="eval")
        result = _safe_eval(tree.body)
        # Return int representation when the result is a whole number
        if isinstance(result, float) and result.is_integer():
            return str(int(result))
        return str(result)
    except ZeroDivisionError:
        return "Error: division by zero"
    except Exception as e:
        return f"Error: {e}"


# ---------------------------------------------------------------------------
# Tool registry — MCP expansion point
# ---------------------------------------------------------------------------

def get_tools() -> list:
    """
    Returns the list of tools available to the agent.

    This is the single expansion point for adding new tools.
    Swap the return value here to change what tools the agent can use.

    =========================================================================
    MCP EXPANSION — replace this function body to load MCP tools:

        Step 1 — add to requirements.txt:
            langchain-mcp-adapters

        Step 2 — replace get_tools() with an async version:

            from langchain_mcp_adapters.client import MultiServerMCPClient

            MCP_SERVER_CONFIG = {
                # stdio transport: spawns a local process
                "filesystem": {
                    "command": "npx",
                    "args": ["-y", "@modelcontextprotocol/server-filesystem", "/tmp"],
                    "transport": "stdio",
                },
                # SSE transport: connects to a running MCP server
                # "brave-search": {
                #     "url": "http://localhost:3001/sse",
                #     "transport": "sse",
                # },
            }

            async def get_tools_async() -> list:
                async with MultiServerMCPClient(MCP_SERVER_CONFIG) as client:
                    return client.get_tools()

        Step 3 — wire into FastAPI lifespan in main.py (see comment there).
        Step 4 — use request.app.state.agent_graph in routes.py (see comment there).

        The LLM binding (bind_tools) and ToolNode work identically whether
        tools come from @tool decorators or the MCP adapter — same BaseTool interface.
    =========================================================================
    """
    return [calculator]
