from __future__ import annotations

from enum import Enum

from .types import TaskType


class AgentRole(str, Enum):
    PLANNER = "planner_agent"
    EXPLAINER = "explainer_agent"
    SCORER = "scorer_agent"
    EVALUATOR = "evaluator_agent"
    SAFETY = "safety_agent"
    REVIEW_ASSISTANT = "review_assistant"


TASK_AGENT_MAP: dict[TaskType, AgentRole] = {
    TaskType.PLAN_GENERATE: AgentRole.PLANNER,
    TaskType.QUESTION_EXPLANATION: AgentRole.EXPLAINER,
    TaskType.WRITING_SCORE: AgentRole.SCORER,
    TaskType.TRANSLATION_SCORE: AgentRole.SCORER,
    TaskType.WEEKLY_SUMMARY: AgentRole.REVIEW_ASSISTANT,
}


def get_agent_for_task(task_type: TaskType) -> AgentRole:
    return TASK_AGENT_MAP.get(task_type, AgentRole.REVIEW_ASSISTANT)

