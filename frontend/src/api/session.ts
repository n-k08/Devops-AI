import { useSyncExternalStore } from "react";
import type { User } from "../types/api";

type Session = { token: string; user: User; expiresAt: number } | null;
let current: Session = null;
let expiration: ReturnType<typeof setTimeout> | undefined;
const listeners = new Set<() => void>();
export const session = {
  get: () => current,
  set(value: Session) {
    clearTimeout(expiration);
    current = value;
    if (value)
      expiration = setTimeout(
        () => session.set(null),
        Math.max(0, value.expiresAt - Date.now()),
      );
    listeners.forEach((listener) => listener());
  },
  subscribe(listener: () => void) {
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  },
};
export function useSession() {
  return useSyncExternalStore(session.subscribe, session.get);
}
