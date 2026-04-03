from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

from modules.ai.types import TaskType


DEFAULT_LOCAL_LLM_BASE_URL = "http://127.0.0.1:11434/v1"
DEFAULT_LOCAL_LLM_MODEL = "qwen2.5:4b-instruct"
DEFAULT_LOCAL_LLM_TIMEOUT_SECONDS = 60.0


class LocalQwenAdapter:
    """Minimal adapter for a local OpenAI-compatible endpoint serving Qwen 4B."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        model_name: str | None = None,
        api_key: str | None = None,
        timeout_seconds: float = DEFAULT_LOCAL_LLM_TIMEOUT_SECONDS,
    ) -> None:
        self.base_url = (base_url or os.getenv("LOCAL_LLM_BASE_URL", DEFAULT_LOCAL_LLM_BASE_URL)).rstrip("/")
        self.model_name = model_name or os.getenv("LOCAL_LLM_MODEL_NAME", DEFAULT_LOCAL_LLM_MODEL)
        self.api_key = api_key or os.getenv("LOCAL_LLM_API_KEY", "")
        self.timeout_seconds = self._resolve_timeout(timeout_seconds)

    async def generate(
        self,
        *,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        prompt = self._build_prompt(task_type=task_type, prompt_version=prompt_version, payload=payload, context=context)
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.post(
                f"{self.base_url}/chat/completions",
                headers=headers,
                json={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": "Return concise structured JSON only."},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.2,
                },
            )
            response.raise_for_status()
            payload_json = response.json()

        content = (
            payload_json.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        output = self._coerce_output(task_type=task_type, content=content, payload=payload, context=context)
        output.setdefault("confidence", 0.76)
        output.setdefault("provider", "local-qwen")
        output.setdefault("model_name", self.model_name)
        return output

    @staticmethod
    def _build_prompt(
        *,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> str:
        if task_type == TaskType.QUESTION_EXPLANATION:
            return LocalQwenAdapter._build_explanation_prompt(
                prompt_version=prompt_version,
                payload=payload,
                context=context,
            )
        return (
            f"task_type={task_type.value}\n"
            f"prompt_version={prompt_version}\n"
            f"payload={payload}\n"
            f"context={context}\n"
            "Return JSON aligned to the task schema."
        )

    @staticmethod
    def _build_explanation_prompt(
        *,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> str:
        question_subtype = payload.get("question_subtype", "reading_mcq")
        passage = payload.get("passage", "")
        stem = payload.get("stem", "")
        user_answer = payload.get("user_answer", "")
        reference_answer = payload.get("reference_answer") or payload.get("answer_key") or ""
        key_points = payload.get("key_points", [])
        retrieval_chunks = (context or {}).get("chunks", [])
        retrieval_text = "\n".join(
            f"- {chunk.get('content', '')}" for chunk in retrieval_chunks if chunk.get("content")
        )

        return (
            "You are a CET reading explanation assistant.\n"
            "Task: explain why the user's answer is right or wrong using passage evidence.\n"
            "Rules:\n"
            "1. Return JSON only.\n"
            "2. Do NOT wrap JSON in markdown fences.\n"
            "3. Do NOT use a top-level `response` object.\n"
            "4. Output exactly these keys: summary, steps, mistake_analysis, next_action, confidence.\n"
            "5. steps must be a JSON array of 3 short strings.\n"
            "6. confidence must be a number between 0 and 1.\n"
            "7. next_action must tell the student how to solve similar questions next time.\n"
            "8. For short-answer questions, compare the user answer against key points.\n\n"
            f"prompt_version: {prompt_version}\n"
            f"question_subtype: {question_subtype}\n"
            f"passage: {passage}\n"
            f"stem: {stem}\n"
            f"user_answer: {user_answer}\n"
            f"reference_answer: {reference_answer}\n"
            f"key_points: {key_points}\n"
            f"retrieval_context:\n{retrieval_text or '- none'}\n\n"
            "Example JSON shape:\n"
            '{'
            '"summary":"This question tests ...",'
            '"steps":["Step 1 ...","Step 2 ...","Step 3 ..."],'
            '"mistake_analysis":"Your answer missed ...",'
            '"next_action":"Next time, first check ...",'
            '"confidence":0.82'
            '}\n'
        )

    @staticmethod
    def _resolve_timeout(explicit: float) -> float:
        raw_timeout = os.getenv("LOCAL_LLM_TIMEOUT_SECONDS")
        if not raw_timeout:
            return explicit
        try:
            parsed = float(raw_timeout)
        except ValueError as exc:
            raise ValueError(
                f"LOCAL_LLM_TIMEOUT_SECONDS must be a number, got {raw_timeout!r}"
            ) from exc
        if parsed <= 0:
            raise ValueError("LOCAL_LLM_TIMEOUT_SECONDS must be positive")
        return parsed

    @classmethod
    def _coerce_output(
        cls,
        *,
        task_type: TaskType,
        content: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        parsed = cls._parse_json_block(content)
        if isinstance(parsed, dict):
            normalized = cls._normalize_output(task_type=task_type, parsed=parsed)
            if normalized:
                return normalized
        return cls._fallback_output(task_type=task_type, content=content, payload=payload, context=context)

    @staticmethod
    def _parse_json_block(content: str) -> dict[str, Any] | None:
        text = (content or "").strip()
        if not text:
            return None

        candidates = [text]
        fenced = re.findall(r"```json\s*(.*?)```", text, flags=re.IGNORECASE | re.DOTALL)
        candidates.extend(fenced)

        first = text.find("{")
        last = text.rfind("}")
        if first != -1 and last != -1 and last > first:
            candidates.append(text[first : last + 1])

        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
            except json.JSONDecodeError:
                continue
            if isinstance(parsed, dict):
                return parsed
        return None

    @staticmethod
    def _normalize_output(task_type: TaskType, parsed: dict[str, Any]) -> dict[str, Any]:
        if "response" in parsed and isinstance(parsed["response"], dict):
            parsed = parsed["response"]

        if task_type == TaskType.QUESTION_EXPLANATION:
            if {"answer", "explanation", "key_points", "feedback"}.issubset(parsed):
                parsed = {
                    "summary": str(parsed.get("answer", ""))[:280] or "The answer should follow the key evidence in the passage.",
                    "steps": [
                        "Locate the sentence or evidence that answers the question.",
                        "Compare your answer against the reference answer or key points.",
                        "Keep the final answer focused on the asked information only.",
                    ],
                    "mistake_analysis": str(parsed.get("feedback", "")) or str(parsed.get("explanation", "")),
                    "next_action": (
                        f"Use these key points next time: {', '.join(parsed.get('key_points', []))}"
                        if parsed.get("key_points")
                        else "Next time, answer with passage evidence first and then explain briefly."
                    ),
                    "confidence": parsed.get("confidence", 0.74),
                }

            required = {"summary", "steps", "mistake_analysis", "next_action"}
            if required.issubset(parsed):
                parsed["steps"] = [str(step) for step in parsed.get("steps", [])]
                return parsed
            return {}

        if task_type in (TaskType.WRITING_SCORE, TaskType.TRANSLATION_SCORE):
            required = {"score_band", "dimensions", "issues", "revision_suggestions"}
            if required.issubset(parsed):
                return parsed
            return {}

        if task_type == TaskType.WEEKLY_SUMMARY:
            if "summary" in parsed:
                return parsed
            return {}

        return parsed

    @staticmethod
    def _fallback_output(
        *,
        task_type: TaskType,
        content: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if task_type == TaskType.QUESTION_EXPLANATION:
            question_subtype = payload.get("question_subtype", "reading_mcq")
            user_answer = payload.get("user_answer", "")
            reference_answer = payload.get("reference_answer") or payload.get("answer_key") or "参考答案待确认"
            key_points = payload.get("key_points", [])
            subtype_hint = "问答题关键点" if question_subtype == "reading_short_answer" else "选项排除与上下文线索"
            return {
                "summary": f"本题重点在于理解上下文并抓住{str(subtype_hint)}。",
                "steps": [
                    "先回到原文定位与题干最相关的证据句。",
                    "再比较你的回答和参考答案/关键点之间的差异。",
                    "最后总结下次遇到同类题时优先检查的线索。",
                ],
                "mistake_analysis": (
                    f"你的当前回答是：{user_answer or '未作答'}。"
                    f" 更稳的答案方向应围绕：{reference_answer}。"
                ),
                "next_action": (
                    f"下次做类似题时，优先检查这些关键点：{', '.join(key_points) if key_points else '题干限制、原文证据、答案范围'}。"
                ),
                "raw_content": content,
            }

        if task_type in (TaskType.WRITING_SCORE, TaskType.TRANSLATION_SCORE):
            return {
                "score_band": 10.5,
                "dimensions": {
                    "content": 2.8,
                    "structure": 2.6,
                    "grammar": 2.4,
                    "vocab": 2.7,
                },
                "issues": ["本地模型未返回严格 JSON，已使用降级结构化结果。"],
                "revision_suggestions": ["先检查主旨是否完整，再检查语法和衔接。"],
                "raw_content": content,
            }

        if task_type == TaskType.WEEKLY_SUMMARY:
            return {
                "summary": "本周已完成基础统计，AI 总结使用本地模型降级文本。",
                "completed_tasks": payload.get("completed_tasks", 0),
                "completion_rate": payload.get("completion_rate", 0.0),
                "accuracy_trend": payload.get("accuracy_trend", 0.0),
                "raw_content": content,
            }

        return {"raw_content": content}
