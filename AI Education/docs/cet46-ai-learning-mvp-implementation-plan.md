# CET46 AI Learning MVP Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 基于 `docs/cet46-ai-learning-prd.md` v3.0，交付学生端 CET-4/6 AI 学习 MVP 的第一版后端与 AI 基础设施，覆盖目标设置、学习计划、练习、AI 讲解、写作/翻译评分、周报、badcase 闭环和上线前质量门禁。  

**Architecture:** 采用模块化单体 + AI Orchestrator 的架构。同步主链路以 FastAPI API 为入口，长耗时任务通过 Redis + Worker 异步化；所有 AI 能力统一经过 Model Gateway、Safety、Evaluation 和审计链路，避免 prompt、路由和评估规则散落在业务模块中。  

**Tech Stack:** Python 3.11, FastAPI, Pydantic v2, SQLAlchemy 2.0, PostgreSQL 16, Redis 7, Celery/RQ Worker, S3/OSS compatible storage, pgvector, Prometheus/Grafana, structured JSON logging  

---

## 1. 执行前冻结项

以下内容在开始编码前必须冻结，否则 implementation plan 会继续漂移：

1. PRD 版本：以 [cet46-ai-learning-prd.md](/E:/codex%20test/docs/cet46-ai-learning-prd.md) `v3.0` 为准。
2. 枚举与状态机：
   - `exam_type`: `cet4` / `cet6`
   - `role`: `student` / `teacher` / `admin`
   - `assessment_status`: `queued` / `running` / `completed` / `review_required` / `failed` / `expired`
3. API 错误结构：
   - `code`
   - `message`
   - `trace_id`
   - `retryable`
4. Prompt 版本规则：`{task_type}_v{major}.{minor}`
5. 评分结果版本规则：`submission_id + result_version`
6. 学习计划激活规则：同一用户只允许一条 `active`

---

## 2. 代码目录与职责边界

```text
src/
  api/
    routes/
      auth.py
      profile.py
      learning_plans.py
      questions.py
      question_attempts.py
      ai_explanations.py
      assessments.py
      dashboard.py
      feedback.py
    middleware/
      request_id.py
      auth_guard.py
      tenant_guard.py
  modules/
    auth/
    users/
    learning_plans/
    questions/
    attempts/
    assessments/
    ai/
      orchestrator.py
      prompts/
      routing/
      schemas/
      evaluators/
    analytics/
    audit/
    feedback/
    dashboard/
    config/
  infra/
    db/
    cache/
    queue/
    llm/
    retrieval/
    moderation/
    observability/
    storage/
  jobs/
    assessment_worker.py
    weekly_summary_worker.py
    eval_dataset_builder.py
  tests/
    smoke/
    api/
    integration/
    evals/
    load/
alembic/
  versions/
docs/
  cet46-ai-learning-prd.md
  cet46-ai-learning-technical-design.md
  cet46-ai-learning-mvp-implementation-plan.md
CLAUDE.md
.env.example
docker-compose.yml
```

### 职责原则
1. `api/routes` 只负责 HTTP 协议层，不直接写业务逻辑。
2. `modules/*` 承担领域逻辑和业务规则。
3. `infra/*` 封装数据库、队列、对象存储、模型供应商等外部依赖。
4. `jobs/*` 只负责异步任务编排，不复制业务规则。
5. `tests/evals` 专门用于模型回归和 badcase 回放，不混在普通 API 测试里。

---

## 3. 执行依赖图

```mermaid
flowchart TD
    A[Phase 0 工程底座] --> B[Phase 1 身份与学习目标]
    A --> C[Phase 4 AI基础设施]
    B --> D[Phase 2 题库/作答/错题本]
    B --> E[Phase 3 学习计划]
    C --> F[Phase 5 错题讲解]
    D --> F
    C --> G[Phase 6 写作/翻译评分]
    B --> G
    D --> H[Phase 7 周报/反馈/badcase]
    E --> H
    G --> H
    H --> I[Phase 8 可观测性/灰度/上线准备]
    F --> I
    G --> I
```

---

## 4. Phase 0：工程底座

**Dependencies:** 无  

**Files**
- Create: `src/api/middleware/request_id.py`
- Create: `src/infra/observability/logging.py`
- Create: `src/infra/db/session.py`
- Create: `src/infra/cache/redis_client.py`
- Create: `src/infra/queue/worker_app.py`
- Create: `src/infra/storage/object_store.py`
- Create: `tests/smoke/test_app_bootstrap.py`
- Create: `tests/smoke/test_db_redis_queue_bootstrap.py`
- Modify: `.env.example`
- Modify: `docker-compose.yml`
- Modify: `CLAUDE.md`
- Create: `alembic/versions/0001_init_baseline.py`

**Work**
- [ ] 固化运行时配置：数据库、Redis、对象存储、模型 API、日志级别、feature flags。
- [ ] 建立 `trace_id` 中间件，贯穿 HTTP 请求、异步任务和日志。
- [ ] 建立结构化 JSON 日志规范。
- [ ] 配置 PostgreSQL、Redis、Worker、本地对象存储模拟和最小 Docker Compose。
- [ ] 建立 Alembic 迁移基线。
- [ ] 写最小 smoke test，验证 FastAPI + DB + Redis + Queue 组合可运行。

**Verification**
- `pytest tests/smoke/test_app_bootstrap.py -q`
- `pytest tests/smoke/test_db_redis_queue_bootstrap.py -q`
- `alembic upgrade head`

**Exit Criteria**
1. 本地一键启动可用。
2. 每个请求都有 `trace_id`。
3. DB / Redis / Queue / Storage 配置都通过 smoke test。

---

## 5. Phase 1：身份与学习目标

**Dependencies:** Phase 0  

**Files**
- Create: `src/modules/auth/service.py`
- Create: `src/modules/auth/schemas.py`
- Create: `src/modules/users/service.py`
- Create: `src/modules/users/schemas.py`
- Create: `src/api/routes/auth.py`
- Create: `src/api/routes/profile.py`
- Create: `tests/api/test_auth.py`
- Create: `tests/api/test_profile_goal.py`
- Create: `alembic/versions/0002_users_and_profiles.py`

**Work**
- [ ] 实现注册、登录、token 签发和 `GET /api/v1/auth/me`。
- [ ] 实现 `PUT /api/v1/profile/goal` 和考试目标读写。
- [ ] 固化 `role`、`tenant_id`、`profile_completed` 的返回契约。
- [ ] 落地密码哈希、基本限流、统一错误结构。
- [ ] 为后续租户隔离预留 `tenant_id` 过滤中间件。

**Verification**
- `pytest tests/api/test_auth.py -q`
- `pytest tests/api/test_profile_goal.py -q`

**Exit Criteria**
1. 用户注册、登录、`/auth/me`、目标设置接口全部可用。
2. 错误响应结构与 PRD 一致。
3. `student` 用户数据边界已经可验证。

---

## 6. Phase 2：题库、作答、错题本

**Dependencies:** Phase 1  

**Files**
- Create: `src/modules/questions/service.py`
- Create: `src/modules/questions/schemas.py`
- Create: `src/modules/attempts/service.py`
- Create: `src/modules/attempts/schemas.py`
- Create: `src/api/routes/questions.py`
- Create: `src/api/routes/question_attempts.py`
- Create: `tests/api/test_questions.py`
- Create: `tests/api/test_question_attempts.py`
- Create: `alembic/versions/0003_questions_attempts_mistake_books.py`

**Work**
- [ ] 实现题库查询：按 `exam_type/question_type/difficulty/page` 过滤。
- [ ] 实现客观题提交：返回 `is_correct/correct_answer/mistake_tag`。
- [ ] 实现错题本自动收录，并保证 `question_attempt_id` 唯一。
- [ ] 打通漏斗事件：`practice_started`、`practice_submitted`。
- [ ] 为 AI 讲解链路保留 `attempt_id`、题目解析引用和错因标签。

**Verification**
- `pytest tests/api/test_questions.py -q`
- `pytest tests/api/test_question_attempts.py -q`

**Exit Criteria**
1. 题库和作答主链路可用。
2. 错题本不会重复收录。
3. 题目、作答、错因数据足以支撑后续讲解链路。

---

## 7. Phase 3：学习计划链路

**Dependencies:** Phase 1  

**Files**
- Create: `src/modules/learning_plans/service.py`
- Create: `src/modules/learning_plans/schemas.py`
- Create: `src/modules/ai/prompts/planner_v1.yaml`
- Create: `src/api/routes/learning_plans.py`
- Create: `tests/api/test_learning_plans.py`
- Create: `tests/integration/test_learning_plan_activation.py`
- Create: `alembic/versions/0004_learning_plans.py`

**Work**
- [ ] 实现 Planner Agent 的结构化计划生成接口。
- [ ] 固化计划 Schema：`plan_id/status/weeks`。
- [ ] 实现 `draft -> active -> archived` 激活逻辑。
- [ ] 对 `status = active` 建部分唯一约束，防止并发下多条当前计划。
- [ ] 接入 `plan_generated` 事件和基础审计字段。

**Verification**
- `pytest tests/api/test_learning_plans.py -q`
- `pytest tests/integration/test_learning_plan_activation.py -q`

**Exit Criteria**
1. 计划生成与读取稳定。
2. 任一用户只有一条 `active` 计划。
3. Planner Agent 输出与 PRD 的消费字段一致。

---

## 8. Phase 4：AI 基础设施

**Dependencies:** Phase 0  

**Files**
- Create: `src/modules/ai/orchestrator.py`
- Create: `src/modules/ai/routing/route_table.py`
- Create: `src/modules/ai/schemas/explanation.py`
- Create: `src/modules/ai/schemas/assessment.py`
- Create: `src/modules/ai/evaluators/quality_gate.py`
- Create: `src/infra/llm/model_gateway.py`
- Create: `src/infra/retrieval/retrieval_service.py`
- Create: `src/infra/moderation/safety_service.py`
- Create: `src/modules/audit/service.py`
- Create: `tests/integration/test_ai_route_table.py`
- Create: `tests/integration/test_ai_quality_gate.py`

**Work**
- [ ] 建立统一 AI Orchestrator，所有 AI 请求先经过这里。
- [ ] 固化任务级路由：计划、讲解、评分、周报。
- [ ] 实现 Model Gateway：供应商抽象、参数模板、重试、熔断、成本记录。
- [ ] 实现 Retrieval Service：题目解析、考纲、rubric、范文样例检索。
- [ ] 实现 Safety Service：内容审核和学术诚信拦截。
- [ ] 实现 Evaluation Gate：JSON Schema 校验、低置信度规则、结果一致性检查。
- [ ] 把 `prompt_version/model_route/retrieval_version/latency_ms/confidence` 写入 `ai_interactions`。

**Verification**
- `pytest tests/integration/test_ai_route_table.py -q`
- `pytest tests/integration/test_ai_quality_gate.py -q`

**Exit Criteria**
1. AI 能力不再散落在业务模块里。
2. 所有任务都有明确 route / prompt / fallback。
3. 审计和评估字段完整可追踪。

---

## 9. Phase 5：错题讲解链路

**Dependencies:** Phase 2, Phase 4  

**Files**
- Create: `src/modules/ai/explanations/service.py`
- Create: `src/api/routes/ai_explanations.py`
- Create: `src/modules/ai/prompts/explanation_v1.yaml`
- Create: `tests/api/test_ai_explanations.py`
- Create: `tests/integration/test_explanation_degraded_fallback.py`
- Create: `tests/evals/test_explanation_regression.py`

**Work**
- [ ] 实现 `POST /api/v1/ai/explanations`。
- [ ] 将 `attempt_id/question_id/follow_up_question` 绑定到检索和讲解上下文。
- [ ] 强制输出 `summary/steps/mistake_analysis/next_action/confidence`。
- [ ] 讲解失败或检索命中不足时，回退到标准解析模板。
- [ ] 接入 `explanation_requested`、`explanation_received` 事件。
- [ ] 建立讲解回归集和 badcase 标注入口。

**Verification**
- `pytest tests/api/test_ai_explanations.py -q`
- `pytest tests/integration/test_explanation_degraded_fallback.py -q`
- `pytest tests/evals/test_explanation_regression.py -q`

**Exit Criteria**
1. 讲解 API 返回结构稳定。
2. RAG 失败不致使用户卡死。
3. 讲解质量已进入回归测试体系。

---

## 10. Phase 6：写作/翻译评分链路

**Dependencies:** Phase 1, Phase 4  

**Files**
- Create: `src/modules/assessments/service.py`
- Create: `src/modules/assessments/schemas.py`
- Create: `src/modules/ai/prompts/writing_score_v1.yaml`
- Create: `src/modules/ai/prompts/translation_score_v1.yaml`
- Create: `src/jobs/assessment_worker.py`
- Create: `src/api/routes/assessments.py`
- Create: `tests/api/test_assessments_api.py`
- Create: `tests/integration/test_assessment_state_machine.py`
- Create: `tests/integration/test_assessment_idempotency.py`
- Create: `tests/evals/test_writing_regression.py`
- Create: `alembic/versions/0005_writing_submissions_and_assessments.py`

**Work**
- [ ] 实现写作/翻译提交接口，要求 `idempotency_key`。
- [ ] 提交后立即返回 `assessment_id + status`。
- [ ] Worker 消费评分任务，状态流转遵循 PRD：`queued/running/completed/review_required/failed/expired`。
- [ ] 引入 `result_version`，防止旧结果覆盖新结果。
- [ ] 低置信度或双评分差异超阈值时进入 `review_required`。
- [ ] 接入对象存储引用，避免把大段原文直接写进日志和埋点。
- [ ] 记录 `writing_submitted`、`assessment_completed` 事件。

**Verification**
- `pytest tests/api/test_assessments_api.py -q`
- `pytest tests/integration/test_assessment_state_machine.py -q`
- `pytest tests/integration/test_assessment_idempotency.py -q`
- `pytest tests/evals/test_writing_regression.py -q`

**Exit Criteria**
1. 评分链路已经异步化，不阻塞主线程。
2. 状态机、幂等、结果版本控制全部落地。
3. 低置信度和 review_required 行为可验证。

---

## 11. Phase 7：周报、反馈、badcase 闭环

**Dependencies:** Phase 2, Phase 3, Phase 6  

**Files**
- Create: `src/modules/dashboard/service.py`
- Create: `src/api/routes/dashboard.py`
- Create: `src/modules/feedback/service.py`
- Create: `src/api/routes/feedback.py`
- Create: `src/jobs/weekly_summary_worker.py`
- Create: `src/jobs/eval_dataset_builder.py`
- Create: `tests/api/test_dashboard.py`
- Create: `tests/api/test_feedback.py`
- Create: `tests/integration/test_badcase_pipeline.py`

**Work**
- [ ] 实现周报基础统计接口。
- [ ] AI 周报总结作为异步增强能力，失败时不阻断基础周报。
- [ ] 实现 `POST /api/v1/feedback/ai-output`，把纠错反馈落到 `feedback_items`。
- [ ] 建立 badcase 分类：评分偏差、解释错误、结构失败、安全问题、成本异常。
- [ ] 实现 `eval_dataset_builder`，把脱敏后的样本转入回归集。
- [ ] 接入 `weekly_summary_viewed`、`ai_output_flagged` 事件。

**Verification**
- `pytest tests/api/test_dashboard.py -q`
- `pytest tests/api/test_feedback.py -q`
- `pytest tests/integration/test_badcase_pipeline.py -q`

**Exit Criteria**
1. 周报基础统计稳定可用。
2. 纠错反馈已进入正式数据流，而非人工备注。
3. badcase 已能进入评测集和回归链路。

---

## 12. Phase 8：可观测性、灰度发布、上线准备

**Dependencies:** Phase 4, Phase 5, Phase 6, Phase 7  

**Files**
- Create: `src/modules/config/service.py`
- Create: `src/infra/observability/metrics.py`
- Create: `src/infra/observability/alerts.py`
- Create: `tests/integration/test_model_rollout_config.py`
- Create: `tests/load/locustfile.py`
- Create: `docs/runbooks/go-live-checklist.md`

**Work**
- [ ] 暴露延迟、成功率、低置信度、结构失败率、单请求成本、队列积压等指标。
- [ ] 建立模型路由灰度开关和回滚配置。
- [ ] 配置告警：评分失败率、结构失败率、成本异常、模型不可用、队列积压。
- [ ] 编写上线前检查清单和回滚 Runbook。
- [ ] 准备压力测试脚本，验证讲解接口与评分队列。

**Verification**
- `pytest tests/integration/test_model_rollout_config.py -q`
- `locust -f tests/load/locustfile.py --headless --users 50 --spawn-rate 10 --run-time 2m`

**Exit Criteria**
1. 核心指标全部可观测。
2. 模型灰度和快速回滚可执行。
3. 上线和回滚 Runbook 已准备完成。

---

## 13. 阶段验收与上线门禁

### 阶段级验收原则
1. 每个 phase 完成时，API 契约、状态机、事件埋点和测试都必须同步更新。
2. 所有 AI 相关 phase 都必须同时更新：
   - `prompt_version`
   - `model_route`
   - `fallback`
   - `eval regression`
3. badcase 处理和评测集维护是正式交付内容，不是附录。

### 上线阻塞项
以下任一项未通过，不得上线：
1. `GET /api/v1/auth/me`、目标设置、计划生成、题目提交、讲解、评分、周报接口未通过集成测试。
2. 评分状态机未通过全链路测试。
3. `trace_id`、结构化日志和敏感信息脱敏未就位。
4. 低置信度规则和回退策略未落地。
5. 讲解与评分回归集不可执行。
6. 告警与回滚机制未确认。

### 最终验证清单
- `pytest tests/smoke -q`
- `pytest tests/api -q`
- `pytest tests/integration -q`
- `pytest tests/evals -q`
- `locust -f tests/load/locustfile.py --headless --users 50 --spawn-rate 10 --run-time 2m`

---

## 14. 风险前置

1. 如果题库解析质量不足，RAG 链路会先失真，再拖累讲解满意度。
2. 如果 rubric 和 few-shot 样例不稳定，评分链路会出现“结果可用但不可信”的风险。
3. 如果 `review_required` 只在接口层定义而没有运营处理路径，低置信度设计会流于形式。
4. 如果 badcase 回流没有固定节奏，评估系统会停留在一次性验收，而不是持续迭代。

---

## 15. 交付物

1. 可运行的后端与异步任务代码。
2. 数据库迁移脚本。
3. Prompt、model route、fallback 配置。
4. 结构化日志、指标、告警与上线 Runbook。
5. 讲解/评分回归集、badcase 样本池和回归脚本。
