import { client } from "./client";
import type { Finding } from "../types/engineering";
export const debuggingApi = {
  bugs: async (id: string) =>
    (await client.get<{ items: Finding[] }>(`/tasks/${id}/bugs`)).data,
};
