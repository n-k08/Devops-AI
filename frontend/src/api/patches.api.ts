import { client } from "./client";
import type { Patch } from "../types/engineering";
export function downloadBlob(blob: Blob, name: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export const patchesApi = {
  list: async (id: string) =>
    (await client.get<{ items: Patch[] }>(`/tasks/${id}/patches`)).data,
  approve: async (patch: Patch) =>
    (
      await client.post(`/patches/${patch.id}/approve`, {
        expected_digest: patch.patch_digest,
        expected_revision: patch.base_digest,
      })
    ).data,
  reject: async (id: string) =>
    (await client.post(`/patches/${id}/reject`)).data,
  rollback: async (id: string, revision: string) =>
    (
      await client.post(`/patches/${id}/rollback`, {
        expected_applied_revision: revision,
      })
    ).data,
  download: async (id: string) =>
    downloadBlob(
      (await client.get(`/patches/${id}/download`, { responseType: "blob" }))
        .data,
      `${id}.patch`,
    ),
};
