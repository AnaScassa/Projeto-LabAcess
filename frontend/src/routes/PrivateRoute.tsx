import type { ReactNode } from "react";
import { Navigate } from "react-router-dom";

type PrivateRouteProps = {
  children: ReactNode;
};

export default function PrivateRoute({ children }: PrivateRouteProps) {
  const token = localStorage.getItem("access");

  const isStaff = localStorage.getItem("is_staff") === "true";
  const isSuperuser = localStorage.getItem("is_superuser") === "true";

  if (!token || (!isStaff && !isSuperuser)) {
    localStorage.removeItem("access");
    localStorage.removeItem("refresh");
    localStorage.removeItem("is_staff");
    localStorage.removeItem("is_superuser");
    return <Navigate to="/login" replace />;
  }

  return children;
}