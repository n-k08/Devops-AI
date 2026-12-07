import { client } from "./client";
export interface LLMSettings {
  provider: "gemini" | "groq" | "openrouter";
  model: string;
  key_configured: boolean;
  default_max_attempts: number;
}
export interface ConnectionResult {
  ok: boolean;
  latency_ms: number;
  error_code: string | null;
}
export const settingsApi = {
  get: async () => (await client.get<LLMSettings>("/settings/llm")).data,
  save: async (
    data: Omit<LLMSettings, "key_configured"> & {
      api_key?: string;
      clear_api_key: boolean;
    },
  ) => (await client.put<LLMSettings>("/settings/llm", data)).data,
  test: async () =>
    (
      await client.post<ConnectionResult>(
        "/settings/llm/test",
        {},
        { timeout: 180_000 },
      )
    ).data,
};
