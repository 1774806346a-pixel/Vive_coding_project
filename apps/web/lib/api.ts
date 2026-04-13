import type {
  AnalysisResponse,
  Candle,
  CandleInterval,
  DailyRange,
  DetailCoreResponse,
  IndicatorResponse,
  NewsItem,
  QuoteSnapshot,
  StockIdentity,
} from "@/lib/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "";

async function fetchJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);
  if (!response.ok) {
    throw new Error(`Request failed: ${path}`);
  }
  return (await response.json()) as T;
}

export function searchStocks(query: string): Promise<StockIdentity[]> {
  return fetchJson(`/api/stocks/search?q=${encodeURIComponent(query)}`);
}

export function getQuote(symbol: string): Promise<QuoteSnapshot> {
  return fetchJson(`/api/stocks/${symbol}/quote`);
}

export function getDetailCore(
  symbol: string,
  interval: CandleInterval,
  dailyRange?: DailyRange,
): Promise<DetailCoreResponse> {
  return fetchJson(`/api/stocks/${symbol}/detail-core?interval=${interval}${withDailyRange(interval, dailyRange)}`);
}

function withDailyRange(interval: CandleInterval, dailyRange?: DailyRange): string {
  if (interval !== "1d") {
    return "";
  }
  return `&range=${dailyRange ?? "1y"}`;
}

export function getCandles(
  symbol: string,
  interval: CandleInterval,
  dailyRange?: DailyRange,
): Promise<Candle[]> {
  return fetchJson(`/api/stocks/${symbol}/candles?interval=${interval}${withDailyRange(interval, dailyRange)}`);
}

export function getIndicators(
  symbol: string,
  interval: CandleInterval,
  dailyRange?: DailyRange,
): Promise<IndicatorResponse> {
  return fetchJson(`/api/stocks/${symbol}/indicators?interval=${interval}${withDailyRange(interval, dailyRange)}`);
}

export function getNews(symbol: string): Promise<NewsItem[]> {
  return fetchJson(`/api/stocks/${symbol}/news`);
}

export function getWebNews(symbol: string, query = ""): Promise<NewsItem[]> {
  const suffix = query ? `?q=${encodeURIComponent(query)}` : "";
  return fetchJson(`/api/stocks/${symbol}/web-news${suffix}`);
}

export function getAnalysis(
  symbol: string,
  interval: CandleInterval,
  dailyRange?: DailyRange,
): Promise<AnalysisResponse> {
  return fetchJson(`/api/stocks/${symbol}/analysis?interval=${interval}${withDailyRange(interval, dailyRange)}`);
}

export interface FollowUpTurn {
  question: string;
  answer: string;
}

export function followUp(
  symbol: string,
  interval: CandleInterval,
  question: string,
  dailyRange?: DailyRange,
  history: FollowUpTurn[] = [],
): Promise<AnalysisResponse> {
  return fetchJson(`/api/stocks/${symbol}/analysis/follow-up`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      interval,
      question,
      range: interval === "1d" ? dailyRange ?? "1y" : undefined,
      history,
    }),
  });
}
