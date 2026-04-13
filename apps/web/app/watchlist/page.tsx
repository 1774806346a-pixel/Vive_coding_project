import { WatchlistTable } from "@/components/watchlist-table";

export default function WatchlistPage() {
  return (
    <main style={{ margin: "0 auto", maxWidth: 960, padding: "48px 20px", display: "grid", gap: 16 }}>
      <h1>自选股</h1>
      <WatchlistTable />
    </main>
  );
}
