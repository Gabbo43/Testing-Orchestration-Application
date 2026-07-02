import { useEffect, useState, type ReactNode } from "react";
import { Navigate } from "react-router-dom";
import { getCurrentUser } from "../api/client";
import { roleHomePath } from "../roleHome";

interface RequireRoleProps {
  role: string;
  children: ReactNode;
}

type Status =
  | { kind: "loading" }
  | { kind: "authorized" }
  | { kind: "unauthenticated" }
  | { kind: "wrong-role"; actualRole: string };

export default function RequireRole({ role, children }: RequireRoleProps) {
  const [status, setStatus] = useState<Status>({ kind: "loading" });

  useEffect(() => {
    let cancelled = false;
    setStatus({ kind: "loading" });
    getCurrentUser()
      .then((user) => {
        if (cancelled) return;
        setStatus(
          user.role === role ? { kind: "authorized" } : { kind: "wrong-role", actualRole: user.role }
        );
      })
      .catch(() => {
        if (cancelled) return;
        setStatus({ kind: "unauthenticated" });
      });
    return () => {
      cancelled = true;
    };
  }, [role]);

  if (status.kind === "loading") {
    return <p>Loading...</p>;
  }
  if (status.kind === "unauthenticated") {
    return <Navigate to="/login" replace />;
  }
  if (status.kind === "wrong-role") {
    return <Navigate to={roleHomePath(status.actualRole)} replace />;
  }
  return <>{children}</>;
}
