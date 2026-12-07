import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layouts/AppLayout";
import { Auth } from "./pages/Auth";
import { Landing } from "./pages/Landing";
import { Overview } from "./pages/Dashboard";
import { Memory } from "./pages/Memory";
import { Projects } from "./pages/Projects";
import { ProjectDetail } from "./pages/ProjectDetail";
import { Settings } from "./pages/Settings";
import { Tasks, NewTask } from "./pages/Tasks";
import { TaskDetail } from "./pages/TaskDetail";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 10_000 } },
});
ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Auth key="login" />} />
          <Route path="/register" element={<Auth key="register" register />} />
          <Route path="/app" element={<AppLayout />}>
            <Route index element={<Overview />} />
            <Route path="projects" element={<Projects />} />
            <Route path="projects/:projectId" element={<ProjectDetail />} />
            <Route path="settings" element={<Settings />} />
            <Route path="tasks" element={<Tasks />} />
            <Route path="tasks/new" element={<NewTask />} />
            <Route path="tasks/:taskId" element={<TaskDetail />} />
            <Route path="memory" element={<Memory />} />
          </Route>
          <Route
            path="*"
            element={
              <div className="auth-page">
                <h1>Page not found</h1>
                <Link className="button primary" to="/">
                  Return home
                </Link>
              </div>
            }
          />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  </React.StrictMode>,
);
