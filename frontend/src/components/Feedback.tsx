import { AlertCircle, LoaderCircle } from "lucide-react";
export function Loading({
  children = "Loading…",
}: {
  children?: React.ReactNode;
}) {
  return (
    <div className="feedback" role="status">
      <LoaderCircle className="spin" size={18} />
      {children}
    </div>
  );
}
export function ErrorBox({ message }: { message: string }) {
  return (
    <div className="error-box" role="alert">
      <AlertCircle size={18} />
      <span>{message}</span>
    </div>
  );
}
