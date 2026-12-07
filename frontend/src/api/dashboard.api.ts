import { client } from "./client";
import type { Project } from "../types/api";
import type { Task } from "../types/engineering";
export interface Dashboard {
  total_projects: number;
  total_tasks: number;
  bugs_detected: number;
  verified_patches: number;
  failed_repairs: number;
  completed_tasks: number;
  recent_projects: Project[];
  recent_tasks: Task[];
  status_distribution: Record<string, number>;
  language_distribution: Record<string, number>;
}
export const dashboardApi = {
  get: async () => (await client.get<Dashboard>("/dashboard")).data,
};
