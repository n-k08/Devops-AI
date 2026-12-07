import { useState, type FormEvent } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { Eye, EyeOff, LockKeyhole } from "lucide-react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { authApi } from "../api/auth.api";
import { errorMessage } from "../api/client";
import { session, useSession } from "../api/session";
import { Brand } from "../components/Brand";
import { ErrorBox } from "../components/Feedback";

export function Auth({ register = false }: { register?: boolean }) {
  const current = useSession();
  const navigate = useNavigate();
  const cache = useQueryClient();
  const [show, setShow] = useState(false);
  const mutation = useMutation({
    mutationFn: async (data: { email: string; password: string }) => {
      if (register) await authApi.register(data);
      return authApi.login(data);
    },
    onSuccess: (result) => {
      cache.clear();
      session.set({
        token: result.access_token,
        user: result.user,
        expiresAt: Date.now() + result.expires_in * 1000,
      });
      navigate("/app", { replace: true });
    },
  });
  if (current) return <Navigate to="/app" replace />;
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    mutation.mutate({
      email: String(data.get("email")),
      password: String(data.get("password")),
    });
  }
  return (
    <div className="auth-page">
      <Brand />
      <main className="auth-card">
        <span className="auth-symbol">
          <LockKeyhole size={25} />
        </span>
        <h1>{register ? "Your engineering workspace." : "Welcome back."}</h1>
        <p>
          {register
            ? "Create an account to start organizing your projects."
            : "Sign in to continue your engineering work."}
        </p>
        {mutation.isError && (
          <ErrorBox message={errorMessage(mutation.error)} />
        )}
        <form onSubmit={submit}>
          <label>
            Email address
            <input
              name="email"
              type="email"
              autoComplete="email"
              required
              placeholder="you@example.com"
              maxLength={320}
            />
          </label>
          <label>
            Password
            <div className="password-input">
              <input
                name="password"
                type={show ? "text" : "password"}
                autoComplete={register ? "new-password" : "current-password"}
                minLength={12}
                maxLength={128}
                required
                placeholder="At least 12 characters"
              />
              <button
                type="button"
                className="icon-button"
                onClick={() => setShow(!show)}
                aria-label={show ? "Hide password" : "Show password"}
              >
                {show ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </label>
          <button className="button primary full" disabled={mutation.isPending}>
            {mutation.isPending
              ? "Please wait…"
              : register
                ? "Create account"
                : "Sign in"}
          </button>
        </form>
        <p className="auth-switch">
          {register ? "Already have an account?" : "New to DevOpsAI?"}{" "}
          <Link to={register ? "/login" : "/register"}>
            {register ? "Sign in" : "Create an account"}
          </Link>
        </p>
        <small>
          Sessions expire after 15 minutes. Reloading requires signing in again.
        </small>
      </main>
      <Link className="muted" to="/">
        Back to DevOpsAI
      </Link>
    </div>
  );
}
