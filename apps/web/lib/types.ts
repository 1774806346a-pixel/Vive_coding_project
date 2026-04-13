export type CandleInterval = "1d" | "15m" | "30m" | "60m";
export type DailyRange = "1y" | "3y" | "all";

export interface StockIdentity {
  symbol: string;
  name: string;
  market: string;
  exchange: string;
  updatedAt?: string;
}

export interface QuoteSnapshot {
  symbol: string;
  price: number;
  change: number;
  changePercent: number;
  turnover: number;
  turnoverRate: number;
  marketCap: number;
  timestamp: string;
}

export interface Candle {
  symbol: string;
  interval: CandleInterval;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  amount: number;
  timestamp: string;
}

export interface IndicatorPoint {
  timestamp: string;
  ma5: number | null;
  ma10: number | null;
  ma20: number | null;
  macd: number | null;
  signal: number | null;
  histogram: number | null;
  rsi14: number | null;
}

export interface IndicatorResponse {
  symbol: string;
  interval: CandleInterval;
  points: IndicatorPoint[];
}

export interface NewsItem {
  symbol?: string;
  title: string;
  summary: string;
  publishedAt?: string;
  source: string;
  url: string;
}

export interface AnalysisResponse {
  stock: StockIdentity;
  interval: CandleInterval;
  summary: string;
  evidence: string[];
  disclaimer: string;
  generatedAt: string;
  relevantNews?: NewsItem[];
}

export interface DetailCoreResponse {
  quote: QuoteSnapshot;
  candles: Candle[];
  indicators: IndicatorResponse;
}
