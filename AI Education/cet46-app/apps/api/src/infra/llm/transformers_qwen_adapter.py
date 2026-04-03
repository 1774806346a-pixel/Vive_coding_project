from __future__ import annotations

import asyncio
import os
from pathlib import Path
from typing import Any

import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

from infra.llm.local_qwen_adapter import LocalQwenAdapter
from modules.ai.types import TaskType


DEFAULT_LOCAL_MODEL_PATH = r"E:\codex test\cet46-app\models\Qwen2.5-3B-Instruct"
DEFAULT_LOCAL_MODEL_DEVICE = "cuda:0"
DEFAULT_LOCAL_MODEL_DTYPE = "float16"
DEFAULT_LOCAL_MODEL_MAX_NEW_TOKENS = 256


class TransformersQwenAdapter:
    """Run a downloaded local Qwen model directly via Transformers."""

    def __init__(
        self,
        *,
        model_path: str | None = None,
        device: str | None = None,
        dtype: str | None = None,
        max_new_tokens: int | None = None,
    ) -> None:
        self.model_path = model_path or os.getenv("LOCAL_LLM_MODEL_PATH", DEFAULT_LOCAL_MODEL_PATH)
        self.device = device or os.getenv("LOCAL_LLM_DEVICE", DEFAULT_LOCAL_MODEL_DEVICE)
        self.dtype_name = dtype or os.getenv("LOCAL_LLM_DTYPE", DEFAULT_LOCAL_MODEL_DTYPE)
        self.max_new_tokens = int(
            os.getenv("LOCAL_LLM_MAX_NEW_TOKENS", str(max_new_tokens or DEFAULT_LOCAL_MODEL_MAX_NEW_TOKENS))
        )
        self._tokenizer = None
        self._model = None

    async def generate(
        self,
        *,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        return await asyncio.to_thread(
            self._generate_sync,
            task_type,
            prompt_version,
            payload,
            context,
        )

    def _ensure_loaded(self) -> tuple[Any, Any]:
        if self._tokenizer is not None and self._model is not None:
            return self._tokenizer, self._model

        model_path = Path(self.model_path)
        if not model_path.exists():
            raise FileNotFoundError(f"Local Qwen model path not found: {self.model_path}")

        tokenizer = AutoTokenizer.from_pretrained(model_path, trust_remote_code=True)
        dtype = self._resolve_dtype()
        model = AutoModelForCausalLM.from_pretrained(
            model_path,
            dtype=dtype,
            device_map=self.device,
            trust_remote_code=True,
        )
        self._tokenizer = tokenizer
        self._model = model
        return tokenizer, model

    def _generate_sync(
        self,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        tokenizer, model = self._ensure_loaded()
        messages = [
            {"role": "system", "content": "Return concise structured JSON only."},
            {
                "role": "user",
                "content": LocalQwenAdapter._build_prompt(
                    task_type=task_type,
                    prompt_version=prompt_version,
                    payload=payload,
                    context=context,
                ),
            },
        ]

        prompt = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        model_inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            generated = model.generate(
                **model_inputs,
                max_new_tokens=self.max_new_tokens,
                do_sample=False,
            )
        output_tokens = generated[0][model_inputs.input_ids.shape[-1] :]
        content = tokenizer.decode(output_tokens, skip_special_tokens=True)
        output = LocalQwenAdapter._coerce_output(
            task_type=task_type,
            content=content,
            payload=payload,
            context=context,
        )
        output.setdefault("confidence", 0.74)
        output.setdefault("provider", "local-qwen-transformers")
        output.setdefault("model_name", model.config.name_or_path)
        return output

    def _resolve_dtype(self) -> torch.dtype:
        name = self.dtype_name.lower()
        if name in {"float16", "fp16"}:
            return torch.float16
        if name in {"bfloat16", "bf16"}:
            return torch.bfloat16
        if name in {"float32", "fp32"}:
            return torch.float32
        raise ValueError(f"Unsupported LOCAL_LLM_DTYPE: {self.dtype_name}")
