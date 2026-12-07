import { Blocks } from "lucide-react";
import { Link } from "react-router-dom";
export function Brand() {
  return (
    <Link to="/" className="brand" aria-label="DevOpsAI home">
      <span className="brand-icon">
        <Blocks size={21} />
      </span>
      <span>
        DevOps<span className="accent">AI</span>
      </span>
    </Link>
  );
}
