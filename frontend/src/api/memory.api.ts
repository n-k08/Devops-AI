import { client } from "./client";
export interface MemoryRecord {
  id: string;
  task_id: string;
  created_at: string;
  content: {
    description: string;
    outcome: string;
    attempts: number;
    root_cause?: { explanation: string };
  };
}
export const memoryApi = {
  list: async (project: string, q: string) =>
    (
      await client.get<{ items: MemoryRecord[] }>(
        `/projects/${project}/memory`,
        { params: { q } },
      )
    ).data,
  delete: async (project: string, id: string) => {
    await client.delete(`/projects/${project}/memory/${id}`);
  },
};
