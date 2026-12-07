import { client } from "./client";
import type { Page, Project } from "../types/api";
export const projectsApi = {
  list: async (page = 1, page_size = 20) =>
    (
      await client.get<Page<Project>>("/projects", {
        params: { page, page_size },
      })
    ).data,
  get: async (id: string) =>
    (await client.get<Project>(`/projects/${id}`)).data,
  create: async (data: { name: string; description: string }) =>
    (await client.post<Project>("/projects", data)).data,
  rename: async (id: string, data: { name: string; description: string }) =>
    (await client.patch<Project>(`/projects/${id}`, data)).data,
  delete: async (id: string) => {
    await client.delete(`/projects/${id}`);
  },
};
