import { client } from "./client";
import type { Readiness } from "../types/api";
export const healthApi = {
  ready: async () => (await client.get<Readiness>("/health/ready")).data,
};
