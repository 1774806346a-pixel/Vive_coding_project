"use client";

import { useMutation } from "@tanstack/react-query";
import { useMemo, useState } from "react";

import { followUp, type FollowUpTurn } from "@/lib/api";
import { track } from "@/lib/analytics";
import type { CandleInterval, DailyRange } from "@/lib/types";

type FollowUpMessage =
  | { role: "user"; content: string }
  | { role: "assistant"; content: string; generatedAt: string; evidence: string[]; disclaimer: string };

export function FollowUpChat({
  symbol,
  interval,
  dailyRange,
  onQuestionSubmit,
  onQuestionDraftChange,
}: {
  symbol: string;
  interval: CandleInterval;
  dailyRange?: DailyRange;
  onQuestionSubmit?: (question: string) => void;
  onQuestionDraftChange?: (question: string) => void;
}) {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState<FollowUpMessage[]>([]);

  const turns = useMemo<FollowUpTurn[]>(() => {
    const result: FollowUpTurn[] = [];
    for (let index = 0; index < history.length; index += 2) {
      const userMessage = history[index];
      const assistantMessage = history[index + 1];
      if (userMessage?.role !== "user" || assistantMessage?.role !== "assistant") {
        continue;
      }
      result.push({
        question: userMessage.content,
        answer: assistantMessage.content,
      });
    }
    return result;
  }, [history]);

  const mutation = useMutation({
    mutationFn: (nextQuestion: string) => followUp(symbol, interval, nextQuestion, dailyRange, turns),
    onSuccess: (response, submittedQuestion) => {
      track("follow_up_success", { symbol, interval });
      setHistory((current) => [
        ...current,
        { role: "user", content: submittedQuestion },
        {
          role: "assistant",
          content: response.summary,
          generatedAt: response.generatedAt,
          evidence: response.evidence,
          disclaimer: response.disclaimer,
        },
      ]);
      setQuestion("");
      onQuestionDraftChange?.("");
    },
    onError: (error) => {
      const message = error instanceof Error ? error.message : "unknown_error";
      track("follow_up_failure", { symbol, interval, error: message });
    },
  });

  return (
    <section
      style={{
        display: "grid",
        gap: 12,
        padding: "24px",
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius-md)",
        boxShadow: "var(--shadow-sm)",
      }}
    >
      <div style={{ display: "grid", gap: 4 }}>
        <h2 style={{ margin: 0 }}>继续追问</h2>
        <small>围绕当前股票、周期、技术指标与相关新闻继续提问。</small>
      </div>
      <div style={{ display: "grid", gap: 10 }}>
        {history.length === 0 ? (
          <p style={{ margin: 0, color: "var(--foreground-muted)" }}>还没有追问记录，可以继续围绕最近走势、量能或新闻提问。</p>
        ) : null}
        {history.map((item, index) => (
          <article
            key={`${item.role}-${index}`}
            style={{
              display: "grid",
              gap: 6,
              padding: "14px 16px",
              borderRadius: "var(--radius-sm)",
              background: item.role === "user" ? "var(--accent-soft)" : "#f8fafc",
              border: "1px solid var(--border)",
              justifySelf: item.role === "user" ? "end" : "stretch",
            }}
          >
            <strong style={{ fontSize: 13 }}>{item.role === "user" ? "你" : "AI"}</strong>
            <p style={{ margin: 0, lineHeight: 1.7 }}>{item.content}</p>
            {item.role === "assistant" && item.evidence.length > 0 ? (
              <ul style={{ margin: 0, paddingLeft: 18, display: "grid", gap: 4 }}>
                {item.evidence.map((evidence) => (
                  <li key={`${item.generatedAt}-${evidence}`}>{evidence}</li>
                ))}
              </ul>
            ) : null}
            {item.role === "assistant" ? <small>{item.disclaimer}</small> : null}
          </article>
        ))}
        {mutation.isPending ? (
          <p style={{ margin: 0, color: "var(--foreground-muted)" }}>AI 正在生成补充说明...</p>
        ) : null}
        {mutation.isError ? (
          <p style={{ margin: 0, color: "#dc2626" }}>追问失败，请稍后重试。</p>
        ) : null}
      </div>
      <div style={{ display: "grid", gap: 8 }}>
        <input
          placeholder="例如：最近为什么跌？"
          value={question}
          onChange={(event) => {
            setQuestion(event.target.value);
            onQuestionDraftChange?.(event.target.value.trim());
          }}
        />
        <button
          type="button"
          onClick={() => {
            const nextQuestion = question.trim();
            if (!nextQuestion || mutation.isPending) {
              return;
            }
            track("follow_up_send", { symbol, interval });
            onQuestionSubmit?.(nextQuestion);
            mutation.mutate(nextQuestion);
          }}
          disabled={!question.trim() || mutation.isPending}
        >
          {mutation.isPending ? "发送中..." : "发送"}
        </button>
      </div>
    </section>
  );
}
