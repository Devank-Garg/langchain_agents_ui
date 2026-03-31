import { useRef, useState } from "react";
import type { AgentEvent, Message, ToolTrace } from "../types/events";

let _idCounter = 0;
const uid = () => String(++_idCounter);

export function useAgentStream() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [toolTraces, setToolTraces] = useState<ToolTrace[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const threadIdRef = useRef<string | null>(null);

  // Lazily create a thread on first message send
  async function ensureThread(): Promise<string> {
    if (!threadIdRef.current) {
      const res = await fetch("/api/threads", { method: "POST" });
      if (!res.ok) throw new Error("Failed to create thread");
      const data = await res.json();
      threadIdRef.current = data.thread_id as string;
    }
    return threadIdRef.current;
  }

  async function sendMessage(userText: string) {
    const threadId = await ensureThread();

    // Add user message immediately
    setMessages((prev) => [
      ...prev,
      { id: uid(), role: "user", content: userText, isStreaming: false },
    ]);

    // Placeholder for the streaming assistant reply
    const assistantId = uid();
    setMessages((prev) => [
      ...prev,
      { id: assistantId, role: "assistant", content: "", isStreaming: true },
    ]);

    setIsStreaming(true);

    const response = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ thread_id: threadId, message: userText }),
    });

    if (!response.ok || !response.body) {
      setMessages((prev) =>
        prev.map((m) =>
          m.id === assistantId
            ? { ...m, content: "Error: failed to connect to agent.", isStreaming: false }
            : m
        )
      );
      setIsStreaming(false);
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    // eslint-disable-next-line no-constant-condition
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      buffer += decoder.decode(value, { stream: true });

      // SSE frames are separated by double newlines
      const frames = buffer.split("\n\n");
      buffer = frames.pop() ?? ""; // last (possibly partial) frame stays in buffer

      for (const frame of frames) {
        if (!frame.startsWith("data: ")) continue;
        let event: AgentEvent;
        try {
          event = JSON.parse(frame.slice(6)) as AgentEvent;
        } catch {
          continue;
        }
        handleEvent(event, assistantId);
      }
    }
  }

  function handleEvent(event: AgentEvent, assistantId: string) {
    switch (event.type) {
      case "token":
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, content: m.content + event.content }
              : m
          )
        );
        break;

      case "tool_start":
        setToolTraces((prev) => [
          ...prev,
          {
            run_id: event.run_id,
            tool_name: event.tool_name,
            tool_input: event.tool_input,
            status: "pending",
          },
        ]);
        break;

      case "tool_end":
        setToolTraces((prev) =>
          prev.map((t) =>
            t.run_id === event.run_id
              ? { ...t, tool_output: event.tool_output, status: "complete" }
              : t
          )
        );
        break;

      case "done":
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId ? { ...m, isStreaming: false } : m
          )
        );
        setIsStreaming(false);
        break;

      case "error":
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, content: `Error: ${event.message}`, isStreaming: false }
              : m
          )
        );
        setIsStreaming(false);
        break;
    }
  }

  return { messages, toolTraces, isStreaming, sendMessage };
}
