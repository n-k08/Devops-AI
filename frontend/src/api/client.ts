import axios from "axios";
import type { ApiErrorBody } from "../types/api";
import { session } from "./session";

export const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 20_000,
});
client.interceptors.request.use((config) => {
  const token = session.get()?.token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
client.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && error.config?.headers?.Authorization)
      session.set(null);
    return Promise.reject(error);
  },
);
export function errorMessage(error: unknown): string {
  if (axios.isAxiosError<ApiErrorBody>(error)) {
    return (
      error.response?.data?.error?.message ||
      (error.code === "ECONNABORTED"
        ? "The request timed out. Please try again."
        : "Cannot reach the API. Check that the backend is running.")
    );
  }
  return "Something went wrong. Please try again.";
}
