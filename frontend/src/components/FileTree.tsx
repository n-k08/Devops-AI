import { useState } from "react";
import { ChevronDown, ChevronRight, FileCode2, Folder } from "lucide-react";
import type { FileEntry } from "../types/api";

interface TreeNode {
  name: string;
  path: string;
  file?: FileEntry;
  children: Map<string, TreeNode>;
}
function tree(entries: FileEntry[]) {
  const root: TreeNode = { name: "", path: "", children: new Map() };
  for (const file of entries) {
    let parent = root;
    const parts = file.path.split("/");
    parts.forEach((name, index) => {
      if (!parent.children.has(name))
        parent.children.set(name, {
          name,
          path: parts.slice(0, index + 1).join("/"),
          children: new Map(),
        });
      parent = parent.children.get(name)!;
      if (index === parts.length - 1) parent.file = file;
    });
  }
  return root;
}
function TreeItem({
  node,
  depth,
  selected,
  onSelect,
}: {
  node: TreeNode;
  depth: number;
  selected: string;
  onSelect: (path: string) => void;
}) {
  const [open, setOpen] = useState(depth < 1);
  if (node.file)
    return (
      <button
        className={`tree-file ${selected === node.path ? "selected" : ""}`}
        style={{ paddingLeft: 12 + depth * 14 }}
        onClick={() => onSelect(node.path)}
        title={node.path}
      >
        <FileCode2 size={15} />
        <span>{node.name}</span>
      </button>
    );
  return (
    <div>
      <button
        className="tree-folder"
        style={{ paddingLeft: 12 + depth * 14 }}
        aria-expanded={open}
        onClick={() => setOpen(!open)}
      >
        {open ? <ChevronDown size={14} /> : <ChevronRight size={14} />}
        <Folder size={15} />
        <span>{node.name}</span>
      </button>
      {open &&
        [...node.children.values()].map((child) => (
          <TreeItem
            key={child.path}
            node={child}
            depth={depth + 1}
            selected={selected}
            onSelect={onSelect}
          />
        ))}
    </div>
  );
}
export function FileTree({
  entries,
  selected,
  onSelect,
}: {
  entries: FileEntry[];
  selected: string;
  onSelect: (path: string) => void;
}) {
  return (
    <div className="file-tree">
      {[...tree(entries).children.values()].map((node) => (
        <TreeItem
          key={node.path}
          node={node}
          depth={0}
          selected={selected}
          onSelect={onSelect}
        />
      ))}
    </div>
  );
}
