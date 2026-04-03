import { PropsWithChildren } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAppStore } from "@/core/state/app-store";

const NAV_ITEMS = [
  { to: "/goal", label: "Goal Setup" },
  { to: "/plans", label: "Study Plan" },
  { to: "/practice", label: "Practice" },
  { to: "/assessments/writing", label: "Writing Score" },
  { to: "/dashboard/weekly", label: "Weekly Dashboard" }
];

export function AppShell({ children }: PropsWithChildren) {
  const navigate = useNavigate();
  const {
    state: { currentUser },
    dispatch
  } = useAppStore();

  return (
    <div className="shell">
      <aside className="shell-nav">
        <div className="brand">
          <p className="brand-title">CET46 AI</p>
          <p className="brand-subtitle">Student Workspace</p>
        </div>

        <nav className="menu">
          {NAV_ITEMS.map((item) => (
            <NavLink
              className={({ isActive }) => `menu-item ${isActive ? "menu-item-active" : ""}`}
              key={item.to}
              to={item.to}
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <button
          className="btn btn-ghost"
          onClick={() => {
            dispatch({ type: "setToken", payload: null });
            dispatch({ type: "setCurrentUser", payload: null });
            dispatch({ type: "setGlobalError", payload: null });
            navigate("/login");
          }}
        >
          Sign out
        </button>
      </aside>

      <main className="shell-main">
        <header className="shell-header">
          <p>Signed in as {currentUser?.email ?? "guest"}</p>
        </header>
        {children}
      </main>
    </div>
  );
}
