from dotenv import load_dotenv

# Must load env vars before any LangChain imports so API keys are available
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import router

# =============================================================================
# MCP EXPANSION — lifespan pattern (uncomment when switching to MCP tools)
# =============================================================================
# from contextlib import asynccontextmanager
# from langchain_mcp_adapters.client import MultiServerMCPClient
# from agent.graph import build_graph_with_tools
# from agent.tools import MCP_SERVER_CONFIG
#
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     async with MultiServerMCPClient(MCP_SERVER_CONFIG) as client:
#         tools = client.get_tools()
#         app.state.agent_graph = build_graph_with_tools(tools)
#         yield  # app runs here; client stays open
#
# app = FastAPI(title="LangGraph Agent API", lifespan=lifespan)
# =============================================================================

app = FastAPI(title="LangGraph Agent API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite dev server
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
