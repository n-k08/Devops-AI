export interface User {
  id: string;
  email: string;
  created_at: string;
}
export interface Credentials {
  email: string;
  password: string;
}
export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}
export interface Readiness {
  status: string;
  database: string;
}
export interface Repository {
  id: string;
  source_type: string;
  revision: string;
  languages: string[];
  file_count: number;
  total_bytes: number;
  created_at: string;
}
export interface Project {
  id: string;
  name: string;
  description: string;
  created_at: string;
  updated_at: string;
  repository: Repository | null;
}
export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}
export interface FileEntry {
  path: string;
  type: "file";
  language: string | null;
  size: number;
}
export interface FileStructure {
  repository_id: string;
  entries: FileEntry[];
  truncated: boolean;
}
export interface SourceFile {
  repository_id: string;
  path: string;
  content: string;
  sha256: string;
  language: string | null;
}
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: { location: string[]; type: string }[];
  };
  request_id: string;
}
