import { describe, expect, it } from "vitest";
import { AxiosError, AxiosHeaders } from "axios";
import { errorMessage } from "./client";
import { session } from "./session";

describe("API error presentation", () => {
  it("uses safe backend messages without dumping request configuration", () => {
    const error = new AxiosError(
      "internal",
      "ERR_BAD_REQUEST",
      undefined,
      undefined,
      {
        status: 401,
        statusText: "Unauthorized",
        headers: {},
        config: { headers: new AxiosHeaders() },
        data: {
          error: {
            message: "Invalid email or password",
            code: "invalid_credentials",
          },
        },
      },
    );
    expect(errorMessage(error)).toBe("Invalid email or password");
  });
  it("provides a useful network error", () => {
    expect(errorMessage(new AxiosError("Network Error"))).toContain(
      "Cannot reach the API",
    );
  });
});
describe("memory-only session", () => {
  it("notifies consumers and clears the credential on sign out", () => {
    let calls = 0;
    const unsubscribe = session.subscribe(() => {
      calls++;
    });
    session.set({
      token: "test-only",
      user: { id: "1", email: "test@example.com", created_at: "" },
      expiresAt: Date.now() + 1000,
    });
    expect(session.get()?.token).toBe("test-only");
    session.set(null);
    expect(session.get()).toBeNull();
    expect(calls).toBe(2);
    unsubscribe();
  });
});
