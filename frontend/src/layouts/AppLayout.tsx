import { useEffect, useState } from "react";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import {
  FolderGit2,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Sun,
  Settings2,
  Workflow,
  Database,
  X,
} from "lucide-react";
import { Navigate, NavLink, Outlet, useLocation } from "react-router-dom";
import { authApi } from "../api/auth.api";
import { errorMessage } from "../api/client";
import { session, useSession } from "../api/session";
import { Brand } from "../components/Brand";
import { ErrorBox } from "../components/Feedback";

export function AppLayout() {
  const current = useSession();
  const cache = useQueryClient();
  const location = useLocation();
  const [open, setOpen] = useState(false);
  const [light, setLight] = useState(
    () => localStorage.getItem("devopsai-theme") === "light",
  );
  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    localStorage.setItem("devopsai-theme", light ? "light" : "dark");
  }, [light]);
  useEffect(() => {
    setOpen(false);
  }, [location.pathname]);
  useEffect(() => {
    if (!current) cache.clear();
  }, [current, cache]);
  const logout = useMutation({
    mutationFn: authApi.logout,
    onSuccess: () => {
      session.set(null);
      cache.clear();
    },
  });
  if (!current) return <Navigate to="/login" replace />;
  return (
    <div className="app-shell">
      {open && (
        <button
          aria-label="Close navigation"
          className="sidebar-backdrop"
          onClick={() => setOpen(false)}
        />
      )}
      <aside className={`sidebar ${open ? "open" : ""}`}>
        <Brand />
        <button
          className="mobile-close icon-button"
          onClick={() => setOpen(false)}
          aria-label="Close navigation"
        >
          <X />
        </button>
        <div className="workspace-label">WORKSPACE</div>
        <nav aria-label="Workspace navigation">
          <NavLink to="/app" end>
            <LayoutDashboard size={18} />
            Overview
          </NavLink>
          <NavLink to="/app/projects">
            <FolderGit2 size={18} />
            Projects
          </NavLink>
          <NavLink to="/app/tasks">
            <Workflow size={18} />
            Engineering tasks
          </NavLink>
          <NavLink to="/app/memory">
            <Database size={18} />
            Memory centre
          </NavLink>
          <NavLink to="/app/settings">
            <Settings2 size={18} />
            Settings
          </NavLink>
        </nav>
        <div className="sidebar-note">
          <FolderGit2 size={20} />
          <strong>Your code. Your control.</strong>
          <p>Every source change requires your approval.</p>
        </div>
        <div className="profile">
          <span className="avatar">{current.user.email[0].toUpperCase()}</span>
          <div>
            <strong>Personal workspace</strong>
            <span title={current.user.email}>{current.user.email}</span>
          </div>
          <button
            className="icon-button"
            disabled={logout.isPending}
            onClick={() => logout.mutate()}
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>
      <div className="app-main">
        <header className="app-header">
          <div>
            <button
              className="mobile-menu icon-button"
              aria-label="Open navigation"
              onClick={() => setOpen(true)}
            >
              <Menu />
            </button>
            <span className="muted">Workspace</span>
            <span className="breadcrumb">/</span>
            <strong>Engineering console</strong>
          </div>
          <button
            className="icon-button"
            onClick={() => setLight(!light)}
            aria-label={light ? "Use dark theme" : "Use light theme"}
          >
            {light ? <Moon size={18} /> : <Sun size={18} />}
          </button>
        </header>
        <main className="page-content">
          {logout.isError && <ErrorBox message={errorMessage(logout.error)} />}
          <Outlet />
        </main>
      </div>
    </div>
  );
}
