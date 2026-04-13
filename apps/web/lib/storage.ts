import type { StockIdentity } from "@/lib/types";

const FAVORITES_KEY = "stockapp:favorites:v1";
const HISTORY_KEY = "stockapp:history:v1";
const HISTORY_LIMIT = 20;

interface PersistedCollection {
  schemaVersion: 1;
  items: StockIdentity[];
}

function safeRead(key: string): PersistedCollection {
  if (typeof window === "undefined") {
    return { schemaVersion: 1, items: [] };
  }

  const raw = window.localStorage.getItem(key);
  if (!raw) {
    return { schemaVersion: 1, items: [] };
  }

  try {
    const parsed = JSON.parse(raw) as PersistedCollection;
    return {
      schemaVersion: 1,
      items: Array.isArray(parsed.items) ? parsed.items : [],
    };
  } catch {
    return { schemaVersion: 1, items: [] };
  }
}

function safeWrite(key: string, payload: PersistedCollection): void {
  if (typeof window === "undefined") {
    return;
  }
  window.localStorage.setItem(key, JSON.stringify(payload));
}

function withUpdatedAt(stock: StockIdentity): StockIdentity {
  return { ...stock, updatedAt: new Date().toISOString() };
}

export function listFavorites(): StockIdentity[] {
  return safeRead(FAVORITES_KEY).items;
}

export function toggleFavorite(stock: StockIdentity): StockIdentity[] {
  const current = listFavorites();
  const exists = current.some((item) => item.symbol === stock.symbol);
  const next = exists
    ? current.filter((item) => item.symbol !== stock.symbol)
    : [withUpdatedAt(stock), ...current];
  safeWrite(FAVORITES_KEY, { schemaVersion: 1, items: next });
  return next;
}

export function listHistory(): StockIdentity[] {
  return safeRead(HISTORY_KEY).items;
}

export function pushHistory(stock: StockIdentity): StockIdentity[] {
  const current = listHistory().filter((item) => item.symbol !== stock.symbol);
  const next = [withUpdatedAt(stock), ...current].slice(0, HISTORY_LIMIT);
  safeWrite(HISTORY_KEY, { schemaVersion: 1, items: next });
  return next;
}
