import {
  createContext,
  Dispatch,
  PropsWithChildren,
  useEffect,
  useContext,
  useMemo,
  useReducer
} from "react";
import { apiClient } from "@/core/api/client";
import type { AuthMeResponse } from "@/core/api/types";

const ACCESS_TOKEN_KEY = "cet46.accessToken";
const CURRENT_USER_KEY = "cet46.currentUser";

type AppState = {
  accessToken: string | null;
  currentUser: AuthMeResponse | null;
  isGlobalLoading: boolean;
  globalError: string | null;
  isDegraded: boolean;
  isHydrated: boolean;
};

type Action =
  | { type: "setToken"; payload: string | null }
  | { type: "setCurrentUser"; payload: AuthMeResponse | null }
  | { type: "setGlobalLoading"; payload: boolean }
  | { type: "setGlobalError"; payload: string | null }
  | { type: "setDegraded"; payload: boolean }
  | { type: "setHydrated"; payload: boolean };

function readCurrentUser(): AuthMeResponse | null {
  try {
    const raw = localStorage.getItem(CURRENT_USER_KEY);
    if (!raw) {
      return null;
    }
    return JSON.parse(raw) as AuthMeResponse;
  } catch {
    return null;
  }
}

const initialState: AppState = {
  accessToken: localStorage.getItem(ACCESS_TOKEN_KEY),
  currentUser: readCurrentUser(),
  isGlobalLoading: false,
  globalError: null,
  isDegraded: false,
  isHydrated: false
};

function reducer(state: AppState, action: Action): AppState {
  switch (action.type) {
    case "setToken":
      return { ...state, accessToken: action.payload };
    case "setCurrentUser":
      return { ...state, currentUser: action.payload };
    case "setGlobalLoading":
      return { ...state, isGlobalLoading: action.payload };
    case "setGlobalError":
      return { ...state, globalError: action.payload };
    case "setDegraded":
      return { ...state, isDegraded: action.payload };
    case "setHydrated":
      return { ...state, isHydrated: action.payload };
    default:
      return state;
  }
}

type AppStoreContextValue = {
  state: AppState;
  dispatch: Dispatch<Action>;
};

const AppStoreContext = createContext<AppStoreContextValue | null>(null);

export function AppStoreProvider({ children }: PropsWithChildren) {
  const [state, dispatch] = useReducer(reducer, initialState);

  useEffect(() => {
    if (state.accessToken) {
      localStorage.setItem(ACCESS_TOKEN_KEY, state.accessToken);
    } else {
      localStorage.removeItem(ACCESS_TOKEN_KEY);
    }
  }, [state.accessToken]);

  useEffect(() => {
    if (state.currentUser) {
      localStorage.setItem(CURRENT_USER_KEY, JSON.stringify(state.currentUser));
    } else {
      localStorage.removeItem(CURRENT_USER_KEY);
    }
  }, [state.currentUser]);

  useEffect(() => {
    async function hydrateSession() {
      if (!state.accessToken || state.currentUser) {
        dispatch({ type: "setHydrated", payload: true });
        return;
      }
      dispatch({ type: "setGlobalLoading", payload: true });
      try {
        const me = await apiClient.getMe(state.accessToken);
        dispatch({ type: "setCurrentUser", payload: me });
      } catch (error) {
        dispatch({ type: "setToken", payload: null });
        dispatch({ type: "setCurrentUser", payload: null });
        dispatch({
          type: "setGlobalError",
          payload: error instanceof Error ? error.message : "Failed to restore session."
        });
      } finally {
        dispatch({ type: "setGlobalLoading", payload: false });
        dispatch({ type: "setHydrated", payload: true });
      }
    }

    void hydrateSession();
  }, [state.accessToken, state.currentUser]);

  const value = useMemo(() => ({ state, dispatch }), [state, dispatch]);
  return <AppStoreContext.Provider value={value}>{children}</AppStoreContext.Provider>;
}

export function useAppStore() {
  const context = useContext(AppStoreContext);
  if (!context) {
    throw new Error("useAppStore must be used inside AppStoreProvider");
  }
  return context;
}
