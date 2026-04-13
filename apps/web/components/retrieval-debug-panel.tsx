import type { NewsItem } from "@/lib/types";

export function RetrievalDebugPanel({
  providerNews,
  webNews,
  relevantNews,
  activeQuestion,
}: {
  providerNews: NewsItem[] | undefined;
  webNews: NewsItem[] | undefined;
  relevantNews: NewsItem[] | undefined;
  activeQuestion?: string;
}) {
  const sections = [
    { title: "Provider News", items: providerNews },
    { title: "Web News", items: webNews },
    { title: "Selected Relevant News", items: relevantNews },
  ];

  return (
    <details
      style={{
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        background: "var(--surface)",
        padding: "16px 18px",
      }}
    >
      <summary style={{ cursor: "pointer", fontWeight: 700 }}>检索调试面板</summary>
      <div style={{ display: "grid", gap: 16, marginTop: 16 }}>
        <div style={{ display: "grid", gap: 4 }}>
          <small style={{ color: "var(--foreground-muted)" }}>当前调试问题</small>
          <strong>{activeQuestion || "默认分析"}</strong>
        </div>
        {sections.map((section) => (
          <section key={section.title} style={{ display: "grid", gap: 10 }}>
            <h3 style={{ margin: 0, fontSize: 15 }}>{section.title}</h3>
            {(section.items?.length ?? 0) === 0 ? (
              <p style={{ margin: 0, color: "var(--foreground-muted)" }}>暂无数据。</p>
            ) : (
              <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 8 }}>
                {section.items?.map((item) => (
                  <li key={`${section.title}-${item.url}-${item.title}`}>
                    <strong>{item.title}</strong>
                    <div style={{ fontSize: 13, color: "var(--foreground-muted)" }}>{item.source}</div>
                    {item.summary ? <div style={{ fontSize: 13 }}>{item.summary}</div> : null}
                  </li>
                ))}
              </ul>
            )}
          </section>
        ))}
      </div>
    </details>
  );
}
