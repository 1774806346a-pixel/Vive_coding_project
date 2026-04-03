import { AppRouter } from "@/router";
import { AppStoreProvider } from "@/core/state/app-store";
import { ErrorCard, LoadingCard } from "@/core/components/async-state";
import { useAppStore } from "@/core/state/app-store";

function AppContents() {
  const {
    state: { isHydrated, isGlobalLoading, globalError }
  } = useAppStore();

  if (!isHydrated && isGlobalLoading) {
    return <LoadingCard title="Restoring session" />;
  }

  return (
    <>
      {globalError ? <ErrorCard message={globalError} /> : null}
      <AppRouter />
    </>
  );
}

export function App() {
  return (
    <AppStoreProvider>
      <AppContents />
    </AppStoreProvider>
  );
}
