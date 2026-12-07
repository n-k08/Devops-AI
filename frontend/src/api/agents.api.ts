import { client } from "./client";
import type { AgentRun } from "../types/engineering";
export const agentsApi = {
  list: async (id: string) =>
    (await client.get<{ items: AgentRun[] }>(`/tasks/${id}/agents`)).data,
  subscribe: async (
    id: string,
    signal: AbortSignal,
    cursor: number,
    onEvent: (id: number) => void,
  ) => {
    const response = await client.get<ReadableStream<Uint8Array>>(
      `/tasks/${id}/events`,
      {
        adapter: "fetch",
        responseType: "stream",
        timeout: 0,
        signal,
        headers: { "Last-Event-ID": String(cursor) },
      },
    );
    const reader = response.data.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    try {
      while (!signal.aborted) {
        const result = await reader.read();
        if (result.done) break;
        buffer += decoder.decode(result.value, { stream: true });
        const parts = buffer.split("\n\n");
        buffer = parts.pop() || "";
        for (const event of parts) {
          const match = event.match(/^id: (\d+)/m);
          if (match) onEvent(Number(match[1]));
        }
      }
    } finally {
      reader.cancel().catch(() => undefined);
      reader.releaseLock();
    }
  },
};
