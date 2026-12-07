import type { Credentials, TokenResponse, User } from "../types/api";
import { client } from "./client";

export const authApi = {
  register: async (data: Credentials) =>
    (await client.post<User>("/auth/register", data)).data,
  login: async (data: Credentials) =>
    (await client.post<TokenResponse>("/auth/login", data)).data,
  me: async () => (await client.get<User>("/auth/me")).data,
  logout: async () => {
    await client.post("/auth/logout");
  },
};
