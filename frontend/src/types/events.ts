// ---------------------------------------------------------------------------
// SSE event types — discriminated union matching backend payloads
// ---------------------------------------------------------------------------

export type TokenEvent = {
  type: "token";
  content: string;
};

export type ToolStartEvent = {
  type: "tool_start";
  tool_name: string;
  tool_input: Record<string, unknown>;
  run_id: string;
};

export type ToolEndEvent = {
  type: "tool_end";
  tool_name: string;
  tool_output: string;
  run_id: string;
};

export type DoneEvent = { type: "done" };

export type ErrorEvent = {
  type: "error";
  message: string;
};

export type AgentEvent =
  | TokenEvent
  | ToolStartEvent
  | ToolEndEvent
  | DoneEvent
  | ErrorEvent;

// ---------------------------------------------------------------------------
// UI state types
// ---------------------------------------------------------------------------

export type MessageRole = "user" | "assistant";

export type Message = {
  id: string;
  role: MessageRole;
  content: string;
  isStreaming: boolean;
};

export type ToolTraceStatus = "pending" | "complete";

export type ToolTrace = {
  run_id: string;
  tool_name: string;
  tool_input: Record<string, unknown>;
  tool_output?: string;
  status: ToolTraceStatus;
};
