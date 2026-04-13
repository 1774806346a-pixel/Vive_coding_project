import type { NewsItem } from "@/lib/types";

export function NewsSection({
  items,
  isLoading,
  isError,
}: {
  items: NewsItem[] | undefined;
  isLoading: boolean;
  isError: boolean;
}) {
  return (
    <section
      style={{
        display: "grid",
        gap: 14,
        padding: "24px",
        background: "linear-gradient(180deg, #f8fafc 0%, #ffffff 100%)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "grid", gap: 4 }}>
        <h2 style={{ margin: 0 }}>相关新闻</h2>
        <small>用于辅助理解近期波动与消息面变化。</small>
      </div>
      {isLoading ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--info-soft)", borderLeft: "4px solid var(--accent)" }}>
          新闻加载中...
        </p>
      ) : null}
      {isError ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--danger-soft)", borderLeft: "4px solid #dc2626" }}>
          新闻加载失败，请稍后重试。
        </p>
      ) : null}
      {!isLoading && !isError && (items?.length ?? 0) === 0 ? (
        <p style={{ margin: 0, padding: "12px 14px", borderRadius: "var(--radius-sm)", background: "var(--warning-soft)", borderLeft: "4px solid #f59e0b" }}>
          暂无相关新闻。
        </p>
      ) : null}
      {!isLoading && !isError ? (
        <ul style={{ display: "grid", gap: 12, padding: 0, listStyle: "none", margin: 0 }}>
          {items?.map((item) => (
            <li
              key={`${item.url}-${item.publishedAt}`}
              style={{
                display: "grid",
                gap: 8,
                padding: "16px",
                borderRadius: "var(--radius-sm)",
                background: "var(--surface)",
                border: "1px solid var(--border)",
              }}
            >
              <a href={item.url} target="_blank" rel="noreferrer noopener" style={{ fontWeight: 700, color: "var(--foreground)" }}>
                {item.title}
              </a>
              <small>
                <span style={{ display: "inline-flex", padding: "2px 8px", borderRadius: 999, background: "var(--accent-soft)", color: "var(--accent)", fontWeight: 600 }}>
                  {item.source}
                </span>
                <span style={{ marginLeft: 8 }}>{item.publishedAt}</span>
              </small>
              {item.summary ? <p style={{ margin: 0, color: "var(--foreground-muted)" }}>{item.summary}</p> : null}
            </li>
          ))}
        </ul>
      ) : null}
    </section>
  );
}
