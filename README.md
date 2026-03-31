# LangGraph Agent UI — Boilerplate

A full-stack boilerplate for running a [LangGraph](https://github.com/langchain-ai/langgraph) ReAct agent with a real-time chat UI and live tool-trace visibility.

## What's included

- **LangGraph ReAct agent** — loops between LLM reasoning and tool execution
- **FastAPI backend** — SSE streaming endpoint with per-thread conversation memory
- **React + Vite frontend** — split-pane chat UI with live tool trace panel
- **Calculator tool** — safe AST-based evaluator (no API key required)
- **MCP expansion point** — one-function swap to add any MCP server tools

---

## Architecture

```
Frontend (React/Vite :5173)
    │  POST /api/threads        → create conversation thread
    │  POST /api/chat/stream    → SSE stream of tokens + tool events
    ▼
Backend (FastAPI :8000)
    │  astream_events(v2)
    ▼
LangGraph ReAct Graph
    START → [agent/LLM] → [ToolNode] → [agent] → ... → END
                              │
                         calculator tool
                         (+ MCP tools, see below)
```

### SSE Event Types

| Event | Fields |
|-------|--------|
| `token` | `content` |
| `tool_start` | `tool_name`, `tool_input`, `run_id` |
| `tool_end` | `tool_name`, `tool_output`, `run_id` |
| `done` | — |
| `error` | `message` |

---

## Project Structure

```
langchain_agents_ui/
├── backend/
│   ├── agent/
│   │   ├── state.py        # AgentState (extends MessagesState)
│   │   ├── tools.py        # calculator + MCP expansion point
│   │   └── graph.py        # LangGraph ReAct graph
│   ├── api/
│   │   └── routes.py       # FastAPI SSE endpoint
│   ├── main.py
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── components/     # ChatPanel, MessageBubble, ToolTracePanel, ...
    │   ├── hooks/
    │   │   └── useAgentStream.ts
    │   ├── types/
    │   │   └── events.ts
    │   └── App.tsx
    ├── vite.config.ts
    └── package.json
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 20+
- An Anthropic API key (or OpenAI — see `.env.example`)

### Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # fill in your API key
python main.py              # → http://localhost:8000
```

Swagger UI available at `http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev                 # → http://localhost:5173
```

The Vite dev server proxies all `/api/*` requests to FastAPI — no CORS config needed.

---

## Adding MCP Tools

The `get_tools()` function in `backend/agent/tools.py` is the single expansion point.

1. Add `langchain-mcp-adapters` to `requirements.txt`
2. Replace `get_tools()` with `get_tools_async()` using `MultiServerMCPClient`
3. Wire the client into FastAPI's lifespan context in `main.py`

Full step-by-step instructions are in the commented stubs inside `tools.py` and `main.py`.

---

## Key Design Decisions

| Decision | Why |
|----------|-----|
| Calculator over search tool | No API key; deterministic; clean demo of tool pattern |
| `MessagesState` base | `add_messages` reducer deduplicates by ID — safer than `operator.add` |
| `InMemorySaver` checkpointer | Zero-config dev; swap `PostgresSaver` for production (same API) |
| `astream_events(v2)` | Only method that provides `run_id`-linked `tool_start`/`tool_end` pairs |
| `fetch` + `ReadableStream` | `EventSource` is GET-only; `fetch` supports POST with body |
| Vite `/api` proxy | Same code works for dev (proxy) and production (FastAPI serves static build) |

---

## Implementation Phases

See [GitHub Issues](../../issues) for granular task tracking.

| Phase | Description |
|-------|-------------|
| 1 | Project directory scaffold |
| 2 | Backend foundation (requirements, env, main) |
| 3 | Agent core (state, tools, graph) |
| 4 | API layer (threads + SSE streaming) |
| 5 | Frontend scaffold (Vite, tsconfig, HTML) |
| 6 | Frontend types and SSE hook |
| 7 | Frontend components |
| 8 | App layout and styles |
| 9 | MCP expansion stubs |
| 10 | Smoke testing |

---

## License

MIT
