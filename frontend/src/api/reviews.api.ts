import { client } from "./client";
import type { Verification } from "../types/engineering";
export const reviewsApi = {
  get: async (id: string) =>
    (await client.get<Verification>(`/tasks/${id}/review`)).data,
};
