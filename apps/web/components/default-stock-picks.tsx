import Link from "next/link";

const DEFAULT_STOCK_PICKS = [
  { symbol: "000001", name: "平安银行" },
  { symbol: "600519", name: "贵州茅台" },
  { symbol: "300750", name: "宁德时代" },
  { symbol: "000002", name: "万科A" },
];

export function DefaultStockPicks() {
  return (
    <section
      style={{
        display: "grid",
        gap: 14,
        padding: "24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "grid", gap: 4 }}>
        <h2 style={{ margin: 0 }}>默认股票快捷入口</h2>
        <p style={{ margin: 0, color: "var(--foreground-muted)", fontSize: 14 }}>快速进入热门 A 股股票详情页。</p>
      </div>
      <ul
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: 12,
          padding: 0,
          margin: 0,
          listStyle: "none",
        }}
      >
        {DEFAULT_STOCK_PICKS.map((item) => (
          <li key={item.symbol}>
            <Link
              href={`/stock/${item.symbol}`}
              style={{
                display: "grid",
                gap: 4,
                minHeight: 86,
                padding: "16px",
                borderRadius: "var(--radius-sm)",
                background: "var(--surface-muted)",
                border: "1px solid var(--border)",
              }}
            >
              <strong style={{ color: "var(--foreground)" }}>{item.name}</strong>
              <span style={{ color: "var(--foreground-muted)", fontSize: 14 }}>{item.symbol}</span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
