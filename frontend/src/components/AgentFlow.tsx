import { useMemo } from "react";
import { Background, Controls, ReactFlow, type Node } from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import type { AgentRun } from "../types/engineering";

export const agentRoles = [
  ["supervisor", "Supervisor"],
  ["requirements", "Requirements"],
  ["codebase", "Codebase"],
  ["bug_detection", "Bug detection"],
  ["root_cause", "Root cause"],
  ["code_repair", "Code repair"],
  ["testing", "Testing"],
  ["verification", "Verification"],
];
export function AgentFlow({
  runs,
  onSelect,
}: {
  runs: AgentRun[];
  onSelect: (role: string) => void;
}) {
  const nodes = useMemo<Node[]>(
    () =>
      agentRoles.map(([id, label], index) => {
        const run = runs.filter((item) => item.role === id).at(-1);
        const status = run?.status || "pending";
        return {
          id,
          position: { x: (index % 4) * 230, y: Math.floor(index / 4) * 135 },
          data: {
            label: (
              <div>
                <strong>{label}</strong>
                <span>{status.replaceAll("_", " ")}</span>
                {run && <small>Attempt {run.attempt || "—"}</small>}
              </div>
            ),
          },
          style: {
            width: 195,
            background: "var(--surface)",
            color: "var(--text)",
            borderColor:
              status === "completed"
                ? "var(--accent)"
                : status === "failed"
                  ? "var(--danger)"
                  : "var(--border)",
            borderRadius: 8,
          },
          draggable: false,
          ariaLabel: `${label}: ${status}`,
        };
      }),
    [runs],
  );
  const edges = useMemo(
    () =>
      agentRoles.slice(1).map(([id], index) => ({
        id: `${agentRoles[index][0]}-${id}`,
        source: agentRoles[index][0],
        target: id,
        style: { stroke: "#63755d" },
      })),
    [],
  );
  return (
    <div className="agent-flow">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodeClick={(_, node) => onSelect(node.id)}
        fitView
        fitViewOptions={{ padding: 0.2 }}
        minZoom={0.5}
        maxZoom={1.4}
        nodesConnectable={false}
      >
        <Background color="#354035" gap={22} />
        <Controls showInteractive={false} />
      </ReactFlow>
    </div>
  );
}
