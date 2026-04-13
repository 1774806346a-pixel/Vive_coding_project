import type { AnalysisResponse } from "@/lib/types";

export function AnalysisCard({ analysis }: { analysis: AnalysisResponse }) {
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
        <h2 style={{ margin: 0 }}>近期走势说明</h2>
        <small>生成时间：{analysis.generatedAt}</small>
      </div>
      <p style={{ margin: 0, fontSize: 16, lineHeight: 1.7 }}>{analysis.summary}</p>
      <div style={{ display: "grid", gap: 8 }}>
        <small>主要依据</small>
        <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 6 }}>
          {analysis.evidence.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>
      <div style={{ display: "grid", gap: 8, padding: "14px 16px", borderRadius: "var(--radius-sm)", background: "var(--warning-soft)", border: "1px solid var(--border)" }}>
        <small style={{ fontWeight: 700, color: "var(--foreground)" }}>风险提示</small>
        <small>{analysis.disclaimer}</small>
        <small>以下内容基于公开市场数据、技术指标和近期信息生成，仅用于辅助理解，不构成投资建议。</small>
      </div>
    </section>
  );
}
