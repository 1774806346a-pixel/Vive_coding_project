from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .types import TaskType


PROMPT_VERSION_PATTERN = re.compile(r"^[a-z_]+_v\d+\.\d+$")


@dataclass(slots=True)
class PromptTemplate:
    task_type: TaskType
    prompt_version: str
    system_rules: list[str]
    required_output: list[str]
    body: dict[str, Any]


class PromptRegistry:
    """In-memory prompt registry with strict version format checks."""

    def __init__(self) -> None:
        self._by_version: dict[str, PromptTemplate] = {}
        self._latest_by_task: dict[TaskType, PromptTemplate] = {}

    def register(self, template: PromptTemplate) -> None:
        if not PROMPT_VERSION_PATTERN.match(template.prompt_version):
            raise ValueError(
                f"Invalid prompt version '{template.prompt_version}'. "
                "Expected format: {task_type}_v{major}.{minor}"
            )
        self._by_version[template.prompt_version] = template
        current = self._latest_by_task.get(template.task_type)
        if current is None or current.prompt_version < template.prompt_version:
            self._latest_by_task[template.task_type] = template

    def get(self, prompt_version: str) -> PromptTemplate:
        if prompt_version not in self._by_version:
            raise KeyError(f"Prompt version not found: {prompt_version}")
        return self._by_version[prompt_version]

    def get_latest_for_task(self, task_type: TaskType) -> PromptTemplate:
        if task_type not in self._latest_by_task:
            raise KeyError(f"No prompt registered for task: {task_type}")
        return self._latest_by_task[task_type]

    def resolve(self, task_type: TaskType, prompt_version: str | None) -> PromptTemplate:
        if prompt_version:
            return self.get(prompt_version)
        return self.get_latest_for_task(task_type)

    def register_defaults(self, prompts_dir: Path) -> None:
        """Register built-in prompt defaults from local YAML-like files.

        This loader intentionally avoids third-party dependencies and only supports
        a small subset used by our prompt templates.
        """
        mapping: dict[str, TaskType] = {
            "planner_v1.yaml": TaskType.PLAN_GENERATE,
            "explanation_v1.yaml": TaskType.QUESTION_EXPLANATION,
            "writing_score_v1.yaml": TaskType.WRITING_SCORE,
            "translation_score_v1.yaml": TaskType.TRANSLATION_SCORE,
            "weekly_summary_v1.yaml": TaskType.WEEKLY_SUMMARY,
        }
        for filename, task_type in mapping.items():
            path = prompts_dir / filename
            if not path.exists():
                continue
            raw = self._parse_minimal_yaml(path.read_text(encoding="utf-8"))
            prompt_version = str(raw.get("prompt_version", ""))
            system_rules = list(raw.get("system_rules", []))
            required_output = list(raw.get("required_output", []))
            if not prompt_version:
                continue
            template = PromptTemplate(
                task_type=task_type,
                prompt_version=prompt_version,
                system_rules=system_rules,
                required_output=required_output,
                body=raw,
            )
            self.register(template)

    @staticmethod
    def _parse_minimal_yaml(text: str) -> dict[str, Any]:
        data: dict[str, Any] = {}
        current_list_key: str | None = None
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            if stripped.startswith("- ") and current_list_key:
                data.setdefault(current_list_key, []).append(stripped[2:].strip())
                continue
            current_list_key = None
            if ":" in stripped:
                key, value = stripped.split(":", 1)
                key = key.strip()
                value = value.strip()
                if not value:
                    data[key] = []
                    current_list_key = key
                else:
                    data[key] = value
        return data

