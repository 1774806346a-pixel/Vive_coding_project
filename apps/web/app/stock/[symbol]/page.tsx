import { StockDetailScene } from "@/components/stock-detail-scene";

export default async function StockDetailPage({
  params,
}: {
  params: Promise<{ symbol: string }>;
}) {
  const { symbol } = await params;
  return <StockDetailScene symbol={symbol} />;
}
