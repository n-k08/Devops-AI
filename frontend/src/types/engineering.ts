import type { Page } from "./api";
export interface Task {
  id: string;
  project_id: string;
  repository_id: string;
  description: string;
  type: string;
  status: string;
  autonomy: string;
  max_attempts: number;
  current_attempt: number;
  created_at: string;
  started_at: string | null;
  completed_at: string | null;
  error: string | null;
  state: {
    requirements?: {
      summary: string;
      acceptance_criteria: string[];
      clarification: string | null;
    };
    root_cause?: {
      explanation: string;
      evidence: string[];
      repair_strategy: string;
    };
    execution_mode?: string;
  };
}
export interface AgentRun {
  id: string;
  role: string;
  attempt: number;
  status: string;
  output: Record<string, unknown>;
  started_at: string;
  completed_at: string | null;
}
export interface Finding {
  path: string;
  line: number;
  severity: string;
  confidence: number;
  status: string;
  description: string;
  evidence: string;
}
export interface Change {
  path: string;
  before: string;
  after: string;
  explanation: string;
}
export interface Patch {
  id: string;
  version: number;
  status: string;
  patch_digest: string;
  base_digest: string;
  unified_diff: string;
  files: Change[];
  explanation: string;
}
export interface ExecutionResult {
  operation: string;
  command: string[];
  status: string;
  exit_code: number;
  duration_ms: number;
  stdout: string;
  stderr: string;
  truncated: boolean;
  coverage_percent: number | null;
  counts: { passed: number; failed: number; skipped: number } | null;
}
export interface TestRun {
  id: string;
  patch_id: string;
  category: string;
  result: ExecutionResult;
}
export interface Verification {
  status: string;
  confidence_score?: number | null;
  earned_points?: number;
  available_weight?: number;
  complete_score?: boolean;
  scoring_note?: string;
  blockers?: string[];
  signals?: {
    category: string;
    available: boolean;
    passed: boolean;
    weight: number;
  }[];
  independent_review?: {
    recommendation: string;
    requirement_results: string[];
    critical_security_issue: boolean;
    findings: string[];
    evidence: string[];
  };
}
export interface CreateTask {
  project_id: string;
  repository_id: string;
  type: string;
  description: string;
  max_attempts: number;
  autonomy: string;
}
export type TaskPage = Page<Task>;
