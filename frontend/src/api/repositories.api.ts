import { client } from "./client";
import type { FileStructure, Repository, SourceFile } from "../types/api";
export const repositoriesApi = {
  stack: async (id: string) =>
    (
      await client.get<{ stack: string; manifests: string[] }>(
        `/projects/${id}/stack`,
      )
    ).data,
  github: async (
    id: string,
    data: { url: string; ref: string; token?: string },
  ) => {
    try {
      return (
        await client.post<Repository>(`/projects/${id}/github`, data, {
          timeout: 120_000,
        })
      ).data;
    } finally {
      delete data.token;
    }
  },
  upload: async (
    id: string,
    file: File,
    progress: (percent: number) => void,
  ) => {
    const data = new FormData();
    data.append("file", file);
    return (
      await client.post<Repository>(`/projects/${id}/upload`, data, {
        timeout: 120_000,
        onUploadProgress: (event) => {
          if (event.total)
            progress(Math.round((event.loaded / event.total) * 100));
        },
      })
    ).data;
  },
  structure: async (id: string, repository_id?: string) =>
    (
      await client.get<FileStructure>(`/projects/${id}/structure`, {
        params: { repository_id },
      })
    ).data,
  file: async (id: string, path: string, repository_id: string) =>
    (
      await client.get<SourceFile>(`/projects/${id}/files`, {
        params: { path, repository_id },
      })
    ).data,
};
