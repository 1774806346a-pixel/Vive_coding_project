export type AnalyticsProps = Record<string, string | number | boolean | null | undefined>;

declare global {
  interface Window {
    __APP_TRACK__?: (eventName: string, props?: AnalyticsProps) => void;
    dataLayer?: Array<Record<string, unknown>>;
  }
}

export function track(eventName: string, props: AnalyticsProps = {}): void {
  if (typeof window === "undefined") {
    return;
  }

  try {
    if (typeof window.__APP_TRACK__ === "function") {
      window.__APP_TRACK__(eventName, props);
      return;
    }

    if (Array.isArray(window.dataLayer)) {
      window.dataLayer.push({ event: eventName, ...props });
    }

    window.dispatchEvent(new CustomEvent("app:track", { detail: { eventName, props } }));

    if (process.env.NODE_ENV !== "production") {
      console.info("[analytics]", eventName, props);
    }
  } catch {
    // Keep analytics non-blocking.
  }
}
