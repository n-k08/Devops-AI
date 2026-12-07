import { client } from "./client";
import { downloadBlob } from "./patches.api";
export const reportsApi = {
  download: async (id: string) =>
    downloadBlob(
      (await client.get(`/tasks/${id}/report/export`, { responseType: "blob" }))
        .data,
      `devopsai-${id}.json`,
    ),
};
