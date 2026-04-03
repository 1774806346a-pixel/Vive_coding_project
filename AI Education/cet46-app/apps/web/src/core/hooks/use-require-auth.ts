import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useAppStore } from "@/core/state/app-store";

export function useRequireAuth() {
  const navigate = useNavigate();
  const {
    state: { accessToken, isHydrated }
  } = useAppStore();

  useEffect(() => {
    if (isHydrated && !accessToken) {
      navigate("/login", { replace: true });
    }
  }, [accessToken, isHydrated, navigate]);
}
