# CET46 PRD / Skill Lessons

## Why This Exists
This project exposed a recurring problem: the documents had good product direction, but the execution contracts were too thin. The result is an implementation plan that reads clearly while still leaving engineering to guess.

## Concrete Misalignments To Prevent Next Time
1. Do not write or approve an implementation plan before the PRD defines the recommended production stack.
2. Do not accept "核心能力 + 任务拆解" as enough. The PRD must also define data model, API schema, permission boundary, and async state machine.
3. Do not mention `RAG`, `低置信度`, `needs_review`, `灰度`, or `回退` without concrete trigger conditions and user-facing behavior.
4. Do not let user essays, answer text, or feedback enter evaluation or tuning flows without anonymization, retention, deletion, and consent rules.
5. Do not treat scoring as a normal synchronous API. It is a job pipeline with timeout, retry, idempotency, and result-versioning concerns.
6. Do not postpone tenant or school isolation thinking just because the school backend is V2. Decide the boundary in V1, even if the UI ships later.

## CET46-Specific Review Checklist
- Is the writing assessment status model explicit?
- Does every core student action have a backing API contract?
- Are weak-point tags, rubric versions, prompt versions, and model routes persisted?
- Is there a clear rule for when explanation uses rules vs LLM vs LLM+RAG?
- Can AI failure degrade gracefully without blocking plan, practice, and dashboard basics?

## Default AI Product PRD Module Going Forward
1. `业务背景以及目标`
2. `竞品分析`
3. `产品方案`
4. `本期需求清单（MoSCoW）`
5. `详细设计`
6. `非功能性需求`
7. `评估系统`
8. `实施与上线门槛`
9. `附录与来源`

## Visual Rule
以后写 AI 产品 PRD，默认补这些 Mermaid 图：
- 系统架构图
- 功能地图
- ER 图
- 关键状态机
- 评估维度框架
- badcase 迭代闭环

## How To Use This
Before updating the CET46 PRD or implementation plan:
1. Read this file.
2. Read the latest `ai-arch-prd` and `prd-generator` skill updates.
3. Check for missing execution skeleton items before polishing wording.
4. Finalize the Markdown PRD first, then export a same-version PDF for sharing and归档.
