from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from modules.ai.types import TaskType


class ModelAdapter(Protocol):
    async def generate(
        self,
        *,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None,
    ) -> dict[str, Any]:
        ...


@dataclass(slots=True)
class RegisteredModel:
    model_name: str
    adapter: ModelAdapter


class ModelGateway:
    """Provider/model abstraction layer for routing and fallback."""

    def __init__(self) -> None:
        self._registry: dict[str, RegisteredModel] = {}

    def register(self, model_name: str, adapter: ModelAdapter) -> None:
        self._registry[model_name] = RegisteredModel(model_name=model_name, adapter=adapter)

    def is_registered(self, model_name: str) -> bool:
        return model_name in self._registry

    async def generate(
        self,
        *,
        model: str,
        task_type: TaskType,
        prompt_version: str,
        payload: dict[str, Any],
        context: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if model not in self._registry:
            raise KeyError(f"Model not registered: {model}")
        reg = self._registry[model]
        return await reg.adapter.generate(
            task_type=task_type,
            prompt_version=prompt_version,
            payload=payload,
            context=context,
        )
