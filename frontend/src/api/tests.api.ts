import { client } from "./client";
import type { TestRun } from "../types/engineering";
export const testsApi = {
  list: async (id: string) =>
    (await client.get<{ items: TestRun[] }>(`/tasks/${id}/tests`)).data,
};
