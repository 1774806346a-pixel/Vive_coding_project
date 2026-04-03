# AI 英语四/六级学习产品技术设计

## 1. 目标与范围
- 为 `CET-4/6` AI 学习产品提供可落地的 MVP 技术设计。
- 支持学生端先上线，同时保留后续学校端采购和租户化扩展位。
- 覆盖 4 类内容：架构图文字版、服务/API 拆分、核心数据表、事件埋点。

## 2. 架构图文字版
### 2.1 系统上下文
```text
Student App / Web
  -> API Gateway
    -> Auth & User Service
    -> Learning Service
    -> Practice Service
    -> Assessment Service
    -> AI Orchestrator
      -> Retrieval Service
      -> Model Gateway
      -> Safety Service
      -> Evaluation Service
    -> Analytics/Event Ingest
  -> Primary DB
  -> Cache
  -> Vector Index
  -> Object Storage
  -> Audit Log Store
```

### 2.2 学习问答链路
```text
用户提问
  -> API Gateway 鉴权/限流
  -> AI Orchestrator 识别任务类型 = explanation
  -> Retrieval Service 检索题库解析/知识点/历史错题
  -> Model Gateway 调用低成本模型生成结构化讲解
  -> Evaluation Service 检查字段完整性/低置信度
  -> Safety Service 审核输出
  -> 返回讲解结果
  -> 写入问答日志、学习记录、埋点
```

### 2.3 写作评分链路
```text
用户提交作文
  -> API Gateway 鉴权/限流
  -> Assessment Service 创建评分任务
  -> AI Orchestrator 识别任务类型 = writing_score
  -> Retrieval Service 载入评分 rubric、样例、考试要求
  -> Model Gateway 调用高质量模型生成结构化评分 JSON
  -> Evaluation Service 校验分数字段、扣分项、建议完整性
  -> 若低置信度则触发二次评分或异步回退
  -> Safety Service 审核结果与学术诚信提示
  -> 返回评分结果
  -> 写入评分记录、审计日志、评测样本池
```

### 2.4 学校端预留扩展位
- API Gateway 保留 `tenant_id` 识别能力。
- 核心业务表预留 `tenant_id` 字段，个人用户默认使用平台公共租户。
- 审计日志和导出接口按租户隔离。
- 班级、教师、作业批改等能力不进入 MVP，但不阻塞后续扩展。

## 3. 服务拆分
### 3.1 API Gateway
**职责**
- JWT/Session 鉴权
- 限流、幂等键、租户识别
- 路由到学习、练习、评分、AI 服务

**接口边界**
- 不处理业务规则
- 不直接调模型

### 3.2 Auth & User Service
**职责**
- 用户注册/登录
- 用户画像和考试目标
- 权限与基础租户映射

### 3.3 Learning Service
**职责**
- 学习计划生成结果存储
- 学习任务状态
- 周报和学习进展读取

### 3.4 Practice Service
**职责**
- 题目列表、题目详情
- 客观题提交与判分
- 错题本、重练记录

### 3.5 Assessment Service
**职责**
- 写作/翻译提交
- 评分任务状态机
- 评分结果标准化存储

**状态流转**
- `submitted` -> `processing` -> `completed`
- `submitted` -> `processing` -> `needs_retry`
- `submitted` -> `processing` -> `needs_review`
- `submitted` -> `processing` -> `failed`

### 3.6 AI Orchestrator
**职责**
- 统一编排 AI 任务
- 根据任务类型选择模型路由
- 调 Retrieval、Safety、Evaluation 和 Model Gateway

**任务类型**
- `plan_generation`
- `question_explanation`
- `mistake_analysis`
- `writing_score`
- `translation_score`
- `weekly_summary`

### 3.7 Retrieval Service
**职责**
- 管理题库解析、rubric、知识点、范文样例检索
- 混合检索：关键词 + 向量
- 返回来源片段和版本号

### 3.8 Model Gateway
**职责**
- 封装多模型厂商调用
- 统一请求格式、超时、重试、回退
- 输出结构化 JSON

### 3.9 Safety Service
**职责**
- 输入内容审核
- 输出内容审核
- 学术诚信策略拦截

### 3.10 Evaluation Service
**职责**
- 字段完整性校验
- 规则打分
- 低置信度判断
- 模型升级回归评测

## 4. API 草案
### 4.1 用户与目标
#### `POST /api/v1/auth/register`
**请求**
```json
{
  "email": "user@example.com",
  "password": "******"
}
```

#### `POST /api/v1/profile/goal`
**请求**
```json
{
  "exam_type": "cet6",
  "target_score": 520,
  "exam_date": "2026-06-15"
}
```

### 4.2 学习计划
#### `POST /api/v1/learning-plans/generate`
**请求**
```json
{
  "user_id": "u_123",
  "exam_type": "cet4",
  "daily_minutes": 45,
  "weakness_tags": ["writing", "reading"]
}
```

**响应**
```json
{
  "plan_id": "plan_123",
  "status": "completed",
  "weeks": [
    {
      "week_index": 1,
      "focus": "写作结构与阅读速度",
      "tasks": [
        {"day": 1, "task_type": "writing", "duration_minutes": 30},
        {"day": 1, "task_type": "vocab", "duration_minutes": 15}
      ]
    }
  ]
}
```

### 4.3 题目练习
#### `GET /api/v1/questions`
**查询参数**
- `exam_type`
- `question_type`
- `difficulty`
- `page`

#### `POST /api/v1/question-attempts`
**请求**
```json
{
  "question_id": "q_001",
  "user_answer": "B",
  "elapsed_seconds": 42
}
```

**响应**
```json
{
  "attempt_id": "attempt_001",
  "is_correct": false,
  "correct_answer": "C",
  "mistake_tag": "审题偏差"
}
```

### 4.4 AI 讲解
#### `POST /api/v1/ai/explanations`
**请求**
```json
{
  "attempt_id": "attempt_001",
  "question_id": "q_001",
  "mode": "step_by_step",
  "follow_up_question": "为什么这里不能选 B？"
}
```

**响应**
```json
{
  "explanation_id": "exp_001",
  "confidence": 0.82,
  "summary": "本题核心考查转折关系识别。",
  "steps": [
    "先定位转折连接词",
    "再判断上下文语义冲突",
    "最后排除与语境不符的选项"
  ],
  "mistake_analysis": "你忽略了句尾限定信息。",
  "next_action": "建议再做 3 道同类阅读题。"
}
```

### 4.5 写作/翻译评分
#### `POST /api/v1/assessments/writing`
**请求**
```json
{
  "prompt_id": "wp_001",
  "submission_text": "The importance of learning English is...",
  "source": "student_manual_submit"
}
```

**响应**
```json
{
  "assessment_id": "asmt_001",
  "status": "processing"
}
```

#### `GET /api/v1/assessments/{assessment_id}`
**响应**
```json
{
  "assessment_id": "asmt_001",
  "status": "completed",
  "score_band": 11.5,
  "confidence": 0.76,
  "dimensions": {
    "content": 3.5,
    "structure": 3.0,
    "grammar": 2.5,
    "vocabulary": 2.5
  },
  "strengths": ["观点完整", "段落结构基本清晰"],
  "issues": ["语法错误较多", "连接词使用重复"],
  "revision_suggestions": [
    "先统一时态",
    "增加因果连接词多样性"
  ],
  "needs_review": false
}
```

### 4.6 周报与看板
#### `GET /api/v1/dashboard/weekly-summary`
**响应**
```json
{
  "week_range": "2026-03-25/2026-03-31",
  "completed_tasks": 12,
  "completion_rate": 0.67,
  "accuracy_trend": 0.09,
  "weakness_tags": ["writing", "translation"],
  "ai_summary": "本周阅读稳定提升，但写作语法仍需强化。"
}
```

### 4.7 反馈与纠错
#### `POST /api/v1/feedback/ai-output`
**请求**
```json
{
  "target_type": "writing_assessment",
  "target_id": "asmt_001",
  "feedback_type": "incorrect_score",
  "comment": "这个扣分点不合理"
}
```

## 5. 核心数据表草案
### 5.1 `users`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| tenant_id | bigint | 租户 ID，个人用户默认平台租户 |
| email | varchar | 登录账号 |
| password_hash | varchar | 密码摘要 |
| role | varchar | `student` / `teacher` / `admin` |
| status | varchar | `active` / `disabled` |
| created_at | datetime | 创建时间 |

### 5.2 `user_exam_profiles`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| exam_type | varchar | `cet4` / `cet6` |
| target_score | int | 目标分数 |
| exam_date | date | 考试日期 |
| daily_minutes | int | 每日学习时长 |
| current_level | varchar | 初始水平 |

### 5.3 `questions`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| tenant_id | bigint | 内容所属租户 |
| exam_type | varchar | 考试类型 |
| question_type | varchar | 阅读/写作/翻译/词汇 |
| stem | text | 题干 |
| answer_key | text | 标准答案 |
| explanation_ref_id | bigint | 解析资源 ID |
| difficulty | varchar | 难度 |
| status | varchar | 上线状态 |

### 5.4 `question_attempts`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| question_id | bigint | 题目 ID |
| user_answer | text | 用户作答 |
| is_correct | boolean | 是否正确 |
| elapsed_seconds | int | 用时 |
| mistake_tag | varchar | 错因标签 |
| created_at | datetime | 作答时间 |

### 5.5 `writing_submissions`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| prompt_id | varchar | 写作题目 ID |
| submission_text | text | 作文内容 |
| word_count | int | 字数 |
| source | varchar | 提交来源 |
| created_at | datetime | 提交时间 |

### 5.6 `assessment_results`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| tenant_id | bigint | 租户 ID |
| submission_type | varchar | `writing` / `translation` |
| submission_id | bigint | 提交记录 ID |
| status | varchar | 状态机 |
| model_route | varchar | 使用的模型链路 |
| score_band | decimal | 分数 |
| confidence | decimal | 置信度 |
| result_json | json | 结构化评分结果 |
| needs_review | boolean | 是否需要复核 |
| created_at | datetime | 创建时间 |

### 5.7 `learning_plans`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| plan_version | int | 计划版本 |
| status | varchar | `draft` / `active` / `archived` |
| plan_json | json | 周计划内容 |
| generated_by | varchar | `ai` / `manual` |
| created_at | datetime | 创建时间 |

### 5.8 `mistake_books`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| question_attempt_id | bigint | 作答记录 ID |
| mistake_tag | varchar | 错因标签 |
| retry_status | varchar | `new` / `retrying` / `mastered` |
| created_at | datetime | 创建时间 |

### 5.9 `ai_interactions`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| user_id | bigint | 用户 ID |
| task_type | varchar | AI 任务类型 |
| input_ref_id | varchar | 输入对象引用 |
| retrieval_version | varchar | 检索版本 |
| model_route | varchar | 模型路由 |
| prompt_version | varchar | Prompt 版本 |
| output_json | json | 输出结构化结果 |
| confidence | decimal | 置信度 |
| created_at | datetime | 创建时间 |

### 5.10 `audit_logs`
| 字段 | 类型 | 说明 |
|---|---|---|
| id | bigint | 主键 |
| tenant_id | bigint | 租户 ID |
| actor_id | bigint | 操作人 |
| action_type | varchar | 事件类型 |
| target_type | varchar | 目标对象类型 |
| target_id | varchar | 目标对象 ID |
| metadata_json | json | 扩展元数据 |
| created_at | datetime | 创建时间 |

## 6. 事件埋点草案
### 6.1 埋点原则
- 所有事件统一包含：`event_id`、`user_id`、`tenant_id`、`session_id`、`event_time`、`platform`。
- AI 相关事件额外记录：`task_type`、`model_route`、`prompt_version`、`latency_ms`、`confidence`。
- 不直接上报原始作文全文，文本类内容仅上传摘要、长度或受控引用 ID。

### 6.2 核心漏斗事件
| 事件名 | 触发时机 | 关键属性 |
|---|---|---|
| `signup_completed` | 完成注册 | `signup_method` |
| `goal_selected` | 设定考试目标 | `exam_type`, `target_score` |
| `plan_generated` | 学习计划生成完成 | `plan_version`, `daily_minutes` |
| `practice_started` | 开始做题 | `question_type`, `question_id` |
| `practice_submitted` | 提交题目答案 | `question_type`, `elapsed_seconds` |
| `explanation_requested` | 请求 AI 讲解 | `mode`, `attempt_id` |
| `explanation_received` | 收到 AI 讲解 | `latency_ms`, `confidence` |
| `writing_submitted` | 提交作文/翻译 | `submission_type`, `word_count` |
| `assessment_completed` | 评分完成 | `score_band`, `confidence`, `needs_review` |
| `weekly_summary_viewed` | 打开周报 | `completion_rate`, `weakness_count` |
| `ai_output_flagged` | 用户反馈 AI 有问题 | `target_type`, `feedback_type` |

### 6.3 留存与效果事件
| 事件名 | 触发时机 | 关键属性 |
|---|---|---|
| `study_task_completed` | 完成单个学习任务 | `task_type`, `duration_minutes` |
| `mistake_retry_started` | 启动错题重练 | `mistake_tag` |
| `mistake_retry_completed` | 完成错题重练 | `is_correct_after_retry` |
| `score_improved` | 同类型任务成绩提升 | `delta_score`, `question_type` |
| `subscription_started` | 开始试用或订阅 | `plan_type` |
| `subscription_converted` | 试用转正式付费 | `price_plan` |

### 6.4 监控事件
| 事件名 | 触发时机 | 关键属性 |
|---|---|---|
| `model_fallback_triggered` | 模型回退 | `from_route`, `to_route`, `reason` |
| `low_confidence_detected` | 低置信度输出 | `task_type`, `confidence` |
| `moderation_blocked` | 内容审核拦截 | `stage`, `policy_code` |
| `assessment_retry_triggered` | 二次评分触发 | `assessment_id`, `reason` |

## 7. 非功能实现建议
- 数据库建议优先使用关系型数据库存核心业务数据，JSON 字段仅承载 AI 输出结构。
- 向量检索库单独部署，索引版本与内容版本绑定。
- 审计日志建议写入追加型存储，避免被业务写覆盖。
- 评分任务建议支持异步队列，避免高峰时段同步超时。

## 8. MVP 边界建议
- 第一期只做学生端单租户运行模式，但所有表和 API 保留 `tenant_id`。
- 第一期只开放 1 个写作评分链路和 1 个问答讲解链路，减少模型组合爆炸。
- 第一期只打通最关键的漏斗与质量监控埋点，不做教师端统计看板。
