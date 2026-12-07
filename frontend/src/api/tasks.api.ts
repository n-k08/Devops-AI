import { client } from "./client";
import type { CreateTask, Task, TaskPage } from "../types/engineering";
export const tasksApi = {
  list: async (page = 1) =>
    (await client.get<TaskPage>("/tasks", { params: { page } })).data,
  get: async (id: string) => (await client.get<Task>(`/tasks/${id}`)).data,
  create: async (data: CreateTask) =>
    (await client.post<Task>("/tasks", data)).data,
  clarify: async (id: string, answer: string) =>
    (await client.post<Task>(`/tasks/${id}/clarification`, { answer })).data,
};
