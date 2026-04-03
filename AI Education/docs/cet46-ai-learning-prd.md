# AI 英语四/六级学习产品 PRD

**文档版本**: v3.0  
**更新日期**: 2026-04-01  
**状态**: Draft for implementation rewrite  
**适用范围**: 学生端 MVP + 学校端能力预留  

> 本版 PRD 先解决“为什么值得做、为什么我们有机会赢、怎么做不会漂移”三个问题，再作为 implementation plan 的唯一上游约束。

<a id="toc"></a>
## 0. 阅读导航

### 0.1 文档阅读路径
1. 先看 [1. 业务背景以及目标](#sec-1) 和 [2. 竞品分析](#sec-2)，确认为什么值得做。
2. 再看 [3. 产品方案](#sec-3) 和 [4. 本期需求清单](#sec-4)，确认产品范围与主链路。
3. 接着看 [5. 详细设计](#sec-5)、[6. 非功能性需求](#sec-6)、[7. 评估系统](#sec-7)，确认工程与 AI 约束。
4. 最后看 [8. UI 原型与交互说明](#sec-8)、[9. 页面截图回写模板](#sec-9)、[10. 实施与上线门槛](#sec-10)，用于研发、设计、评审联动。

### 0.2 可点击目录（TOC）
- [1. 业务背景以及目标](#sec-1)
- [2. 竞品分析](#sec-2)
- [3. 产品方案](#sec-3)
- [4. 本期需求清单](#sec-4)
- [5. 详细设计](#sec-5)
- [6. 非功能性需求](#sec-6)
- [7. 评估系统](#sec-7)
- [8. UI 原型与交互说明](#sec-8)
- [9. 页面截图回写模板](#sec-9)
- [10. 实施与上线门槛](#sec-10)
- [11. 附录：最新外部参考](#sec-11)

### 0.3 快速跳转
- [MVP 主链路](#sec-3-5)
- [关键 API 契约](#sec-5-3-api)
- [评估系统](#sec-7)
- [UI 原型页面清单](#sec-8-3)
- [截图回写模板](#sec-9-2)

<a id="sec-1"></a>
## 1. 业务背景以及目标

### 1.1 行业背景以及当前痛点

#### 行业背景
1. 教育部于 `2025-01-19` 发布《教育强国建设规划纲要（2024—2035年）》，把教育数字化、科技支撑和高质量教育体系建设提升到国家战略层面。对 AI 教育产品来说，这不是短期热点，而是长期政策方向。
2. 教育部于 `2025-03-28` 召开“国家教育数字化战略行动 2025 年部署会”，会议主题直接指向“人工智能与教育变革”。这意味着 AI 在教育中的价值判断已经从“是否值得试”转向“如何规模化、规范化落地”。
3. 教育部于 `2025-05-16` 发布《中国智慧教育白皮书》，并启动国家教育数字化战略行动 2.0，说明 AI+教育已经进入平台化、体系化推进阶段。
4. 教育部于 `2026-03-31` 召开国家教育数字化战略行动 2026 年部署会，强调“全面深入推动人工智能+教育”。这是截至 `2026-04-01` 最近的政策信号，可作为“Why Now”的最新依据。
5. 中国教育考试网于 `2026-03-06` 发布 2026 年上半年 CET 报名通知，CET-4/6 笔试时间为 `2026-06-13`。CET 仍是高频、目标明确、时间窗口集中的标准化考试场景，非常适合做阶段性 AI 备考闭环。

#### 当前痛点

**学生侧**
1. 现有英语学习产品多偏词汇训练、题库练习或泛 AI 问答，缺少“目标 -> 计划 -> 练习 -> 反馈 -> 复练 -> 复盘”的完整提分闭环。
2. 写作与翻译是学生最需要高质量反馈的环节，但市场上多数产品停留在纠错、润色或一次性打分，难以把反馈转化为下一步可执行动作。
3. 备考高峰期时间稀缺，学生真正需要的是“现在先做什么最提分”，而不是无限聊天。

**学校侧**
1. 教师在作文批改、班级薄弱点分析和个性化反馈上成本高、标准不一致。
2. 学校在采购或试点 AI 教学工具时，更关注可审计、可灰度、可回退、可追责，而不仅是模型看起来聪明。

**供给侧**
1. 词汇类产品强在习惯养成，作文批改类产品强在单点效率，但很少有产品同时覆盖计划、练习、解释、评分和评估闭环。
2. 很多 AI 教育产品把“有 AI”当亮点，但没有把低置信度、badcase、成本、人工复核做成完整系统。

### 1.2 产品目标以及 KPI

#### 产品目标
1. 面向 CET-4/6 学生，交付一套以提分为导向的 AI 学习 MVP，核心闭环为：设目标 -> 生成学习计划 -> 做题 -> Practice 内联 AI 解释 -> 写作/翻译评分 -> 周报复盘。
2. 面向未来学校场景，在 V1 就完成租户隔离、审计、低置信度复核入口和班级聚合能力的底层预留。
3. 将 AI 能力定义为“受控、可评估、可回退”的学习基础设施，而不是纯聊天体验。

#### 核心 KPI

| 类别 | 指标 | 目标 |
|------|------|------|
| 留存 | D7 Retention | `>= 25%` |
| 留存 | W4 Retention | `>= 15%` |
| 学习行为 | 练习完成率 | `>= 55%` |
| 质量体验 | 评分满意度 | `>= 4.0 / 5` |
| AI 质量 | 写作/翻译评分与人工参考分 MAE | `<= 1.0 分档` |
| AI 质量 | 结构化输出字段完整率 | `>= 99%` |
| 性能 | 普通讲解 P75 | `< 3s` |
| 性能 | 写作评分同步完成 P75 | `< 5s`，超时自动异步 |
| 可用性 | 核心 API 可用率 | `>= 99.5%` |
| 风险控制 | 低置信度触发率 | `5% - 20%` |

---

<a id="sec-2"></a>
## 2. 竞品分析

### 2.1 竞品概览

| 竞品 | 官方公开能力 | 强项 | 局限 |
|------|--------------|------|------|
| 有道 AI / 有道智云教育能力 | 官方公开英文作文批改、题目识别切分、精品题库、AI 口语老师、私有化部署方案 | 能力广、平台型强、ToB/ToC 都可承接 | 能力面宽，但不天然聚焦 CET 提分闭环 |
| 批改网 | 官方公开“秒批作文”，给出分数、总评、按句点评、教师班级管理 | 写作批改单点强、教师工作流成熟 | 偏作文批改平台，不覆盖完整备考闭环 |
| 扇贝 | 官方强调深度融合 AI 的备考型智能学习平台，支持 AI 路径规划、任务精简、场景化训练，覆盖四六级等考试 | 备考节奏和学习规划强 | 核心偏词汇与训练节奏，不是评分与反馈系统 |
| 百词斩 | 官方首页仍聚焦背单词与英语学习大众产品 | 用户规模大，词汇学习心智强 | 更偏词汇工具，不是 CET 写作/翻译反馈平台 |

### 2.2 差异化定位

#### 我们不做什么
1. 不做泛英语 AI 助手。
2. 不做单点词汇产品。
3. 不做只给分不解释的作文批改器。

#### 我们要做什么
1. **做 CET 强场景化闭环提分系统**  
   围绕 CET-4/6 的考试节奏、题型、评分标准和高峰时间窗口设计产品，而不是做泛化英语工具。
2. **做可执行反馈，不只做内容生成**  
   每次讲解和评分都要回到“下一步怎么练”，让反馈驱动复练和进步感。
3. **做可评估 AI 系统，不只做 AI 功能展示**  
   所有关键 AI 输出都必须可评估、可降级、可申诉、可回放、可进入 badcase 闭环。
4. **做未来学校可接入的学习底座**  
   即便 V1 不交付学校后台，底层也要兼容租户隔离、审计、班级统计和教师复核。

#### 核心竞争力总结
我们的核心竞争力不是“某一个模型更强”，而是以下组合：
1. `CET 强场景化`
2. `目标驱动的学习闭环`
3. `写作/翻译评分 + 错题讲解的双高价值反馈`
4. `可观测、可评估、可复核的 AI 质量系统`

---

<a id="sec-3"></a>
## 3. 产品方案

### 3.1 产品定义

**一句话定义**：一个面向 CET-4/6 备考的 AI 学习系统，用结构化计划、题型练习、Practice 内联 AI 解释、写作/翻译评分和周报复盘帮助学生更高效提分。

**核心闭环**
1. 用户设定考试目标与时间。
2. 系统生成学习计划。
3. 用户完成题目练习和作文提交。
4. AI 输出讲解或评分。
5. 系统识别薄弱点并安排复练。
6. 周报和纠错反馈进入持续迭代。

### 3.2 系统架构

```mermaid
flowchart LR
    A[Student App / Web] --> B[API Gateway]
    B --> C[Auth & Profile]
    B --> D[Learning Service]
    B --> E[Practice Service]
    B --> F[Assessment Service]
    D --> G[AI Orchestrator]
    E --> G
    F --> G
    G --> H[Model Gateway]
    G --> I[Retrieval Service]
    G --> J[Safety Service]
    G --> K[Evaluation Service]
    C --> L[(PostgreSQL)]
    D --> L
    E --> L
    F --> L
    G --> L
    G --> M[(Redis / Queue)]
    G --> N[(Object Storage)]
    G --> O[(Metrics / Logs / Audit)]
```

#### 架构说明
1. 采用模块化单体 + 独立 AI 能力层，而不是一开始就拆微服务。
2. 计划、练习、评分、讲解统一经过 AI Orchestrator，避免 prompt、路由和评估规则分散在业务模块里。
3. 长耗时任务通过队列异步化，保证主链路可控。

### 3.3 功能地图

```mermaid
graph TD
    A[CET46 AI Learning MVP] --> B[学习目标]
    A --> C[练习系统]
    A --> D[AI反馈]
    A --> E[学习复盘]
    A --> F[质量闭环]

    B --> B1[考试目标设置]
    B --> B2[4周学习计划]

    C --> C1[题库查询]
    C --> C2[客观题作答]
    C --> C3[错题本]

    D --> D1[错题讲解]
    D --> D2[追问]
    D --> D3[写作评分]
    D --> D4[翻译评分]

    E --> E1[周报]
    E --> E2[薄弱点标签]
    E --> E3[复练建议]

    F --> F1[低置信度识别]
    F --> F2[用户纠错反馈]
    F --> F3[离线评测集]
    F --> F4[badcase回流]
```

### 3.4 信息架构与页面地图
<a id="sec-3-4"></a>

```mermaid
flowchart TD
    A[登录 / 注册] --> B[目标设置]
    B --> C[学习计划总览]
    C --> D[练习页]
    D --> E[Practice 内联 AI 解释为主（独立页调试/备用入口）]
    D --> F[写作提交页]
    F --> G[评分结果页]
    C --> H[周报页]
    G --> H
```

页面层级说明：
1. `登录 / 注册` 是唯一公开入口。
2. `目标设置` 是首次进入系统后的前置页面。
3. `学习计划总览` 是学生端核心中枢页，向练习、写作、周报分发。
4. `Practice` 内联 AI 解释承担高价值反馈，独立页降级为调试/备用入口；`评分结果页` 仍负责写作/翻译结构化反馈。

### 3.5 学生端 MVP 主流程
<a id="sec-3-5"></a>

```mermaid
sequenceDiagram
    participant U as 学生
    participant W as Web
    participant A as API
    participant AI as AI层

    U->>W: 登录
    W->>A: /auth/login
    U->>W: 设置目标
    W->>A: /profile/goal
    U->>W: 生成计划
    W->>A: /learning-plans/generate
    U->>W: 做题并提交
    W->>A: /questions + /question-attempts
    U->>W: 请求 Practice 内联 AI 解释（有问题时自动降级至独立页）
    W->>A: /ai/explanations
    A->>AI: 编排 Practice 解释流
    AI-->>A: 结构化解释（summary/steps/mistake_analysis/next_action）
    U->>W: 提交写作
    W->>A: /assessments/writing
    A->>AI: 评分/评估
AI-->>A: 评分结果
U->>W: 查看周报
W->>A: /dashboard/weekly-summary
```

Practice Inline 解释作为练习完成后的默认桥接，确保学生一边查看题目一边得到结构化反馈；遇到低置信度或需要人工调试时，才会引导到独立的 AI 解释辅助页作为调试/备用入口。

---

<a id="sec-4"></a>
## 4. 本期需求清单

### 4.1 需求类别（MoSCoW 优先级）

| 优先级 | 需求 | 说明 |
|--------|------|------|
| Must | 注册、登录、当前用户信息 | 个性化学习的前置能力 |
| Must | 考试目标设置 | 计划生成与学习节奏的前置条件 |
| Must | 学习计划生成与读取 | MVP 主入口之一 |
| Must | 题库查询、作答提交、错题本 | 练习主链路 |
| Must | AI 错题讲解与追问 | 差异化体验核心 |
| Must | 写作/翻译提交、异步评分、结果查询 | 高价值 AI 能力 |
| Must | 低置信度、回退、审计、纠错反馈 | 没有这些就不是可控 AI 产品 |
| Must | 周报基础统计 | 形成复盘闭环 |
| Should | AI 周报总结 | 增强体验，但失败时不能阻断基础周报 |
| Should | 模型路由灰度配置 | 上线和回滚需要 |
| Should | 评测样本池构建脚本 | 支撑迭代质量 |
| Should | 平台管理员质量看板 | 便于运营和排障 |
| Could | 教师复核入口 | 学校版 V1.5 可考虑 |
| Could | 班级维度薄弱点统计 | ToB 演进能力 |
| Won't | 学校正式后台 | 本期不交付 |
| Won't | 真人辅导/直播课 | 非 MVP 目标 |

### 4.2 需求项 -> 页面ID 映射矩阵
<a id="sec-4-2"></a>

| 页面ID | 页面名称 | 对应需求 | 对应 API |
|---|---|---|---|
| P01 | 登录 / 注册 | 注册、登录、当前用户信息 | `/auth/register` `/auth/login` `/auth/me` |
| P02 | 目标设置 | 考试目标设置 | `/profile/goal` |
| P03 | 学习计划总览 | 学习计划生成与读取 | `/learning-plans/generate` `/learning-plans/current` |
| P04 | 练习页 | 题库查询、作答提交 | `/questions` `/question-attempts` |
| P05 | Practice 内联 AI 解释（独立页调试/备用入口） | 错题讲解与追问 | `/ai/explanations` |
| P06 | 写作提交页 | 写作/翻译提交 | `/assessments/writing` |
| P07 | 评分结果页 | 结果查询、低置信度提示 | `/assessments/{assessment_id}` |
| P08 | 周报页 | 周报基础统计 | `/dashboard/weekly-summary` |
| P09 | 反馈纠错 | 用户纠错反馈 | `/feedback/ai-output` |

---

<a id="sec-5"></a>
## 5. 详细设计

### 5.1 agent 角色与工作

> 这里的 agent 不是前台产品人格，而是系统内部职责单元。可以是代码模块，也可以是模型任务角色。

| Agent 角色 | 责任 | 输入 | 输出 |
|------------|------|------|------|
| Planner Agent | 生成 4 周学习计划 | 目标分、考试日期、每日时长、薄弱点 | 结构化学习计划 |
| Explainer Agent | 生成错题讲解和追问回复 | 题目、标准解析、用户作答、追问 | `summary/steps/mistake_analysis/next_action` |
| Scorer Agent | 写作/翻译结构化评分 | 原文、题目、rubric、few-shot 样例 | 分档、维度分、扣分点、建议 |
| Evaluator Agent | 校验结构、低置信度、偏差 | AI 输出、规则、阈值 | `passed / review_required / failed` |
| Safety Agent | 内容安全和学术诚信 | 输入输出文本、上下文 | `allow / rewrite / block` |
| Review Assistant | 聚合用户申诉与 badcase | 用户反馈、评测结果、日志 | badcase 记录和修复建议 |

### 5.2 prompt 设计规范

#### Prompt 分层
1. **System Prompt**：固定任务边界、角色、禁止事项、输出格式。
2. **Task Prompt**：具体业务任务，如“CET6 写作评分”“客观题错因讲解”。
3. **Runtime Context**：用户目标、题目、检索结果、rubric、few-shot 样例。

#### Prompt 规范
1. 所有核心 Prompt 必须版本化，命名规则：`{task_type}_v{major}.{minor}`。
2. 核心评分任务必须要求 JSON 输出，字段与后端 Schema 一致。
3. Prompt 中必须显式声明：
   - 任务目标
   - 可用上下文
   - 不可越界行为
   - 低置信度时的输出策略
4. 禁止把用户原文、系统敏感字段、内部 trace 信息直接拼进可回显文本。
5. 对本地模型解释任务，必须显式要求：
   - 直接返回 JSON
   - 不使用 markdown code fence
   - 不额外包一层 `response`
   - 固定字段名不漂移

#### AI讲解能力规格
1. **触发条件**
   - 学生完成客观题作答后，点击 `Ask For Explanation`
   - 学生在讲解页输入追问问题
2. **输入字段**
   - `attempt_id`
   - `question_id`
   - `mode`
   - `follow_up_question`
   - 检索上下文：题目解析、考点说明、错因标签
3. **输出字段**
   - `explanation_id`
   - `confidence`
   - `summary`
   - `steps`
   - `mistake_analysis`
   - `next_action`
   - `degraded`
4. **质量要求**
   - 必须返回结构化结果，不能只返回自由文本
   - `steps` 至少包含 2 步以上解释
   - 解释必须与题目和错因相关，不能泛化成套话
5. **低置信度与降级策略**
   - 当检索结果缺失、结构校验失败或 `confidence < 0.70` 时，标记为低置信度
   - 低置信度时优先回退到标准解析模板，前端展示降级提示条
   - 不允许在低置信度状态下伪装成“高确定性解释”
6. **用户体验要求**
   - 讲解请求中展示 loading
   - 错误时允许 retry
   - 降级时保留 `Continue To Writing` 等后续路径，不阻塞主流程

#### Qwen 本地解释 Prompt 结构
之所以要专门优化本地 `Qwen` 的解释 prompt，是因为本地模型相比云端大模型更容易出现：
1. 输出字段漂移
2. 额外包一层 `response`
3. 返回自由文本而不是结构化 JSON

为降低这些问题，当前解释 prompt 采用如下结构：
1. **角色定义**
   - 你是 CET 阅读解释助手，不是代写助手
2. **任务说明**
   - 基于 `passage / stem / user_answer / reference_answer / key_points / retrieval_context` 解释为什么对或错
3. **强约束输出**
   - 只能输出 JSON
   - 不允许 markdown code fence
   - 不允许 `response` 包装层
   - 固定键：`summary / steps / mistake_analysis / next_action / confidence`
4. **问答题专项规则**
   - short answer 必须围绕 `key_points` 判断覆盖与遗漏
5. **示例 JSON**
   - 给模型一个最小正确样例，减少格式漂移

这样做的原因是：本地模型的推理能力已经够用，但如果 prompt 不够严格，它会经常“答得像人话却不符合程序接口”，导致主链路回退过多。Prompt 结构化的首要目标不是让它更华丽，而是让它更稳定。

#### 本地模型策略（Qwen 4B 路线）
1. 本地模型优先考虑 `Qwen 4B` 路线，用于：
   - 阅读理解问答题关键点判断
   - 错误答案分析
   - 结构化解释生成
   - 相似题解法建议
2. MVP 初期不做完整大训练，优先采用：
   - prompt engineering
   - few-shot
   - RAG
   - badcase 回流
3. 当积累足够样本后，再考虑小规模 LoRA / SFT，训练目标优先是：
   - 错因分类
   - 解释风格统一
   - 问答题关键点判定
   - 学习建议格式统一
4. 选择题判分优先规则引擎，本地模型负责解释；问答题和关键点覆盖由本地模型负责。

#### Prompt 示例模板

```yaml
task_type: writing_score
prompt_version: writing_score_v1.0
system_rules:
  - 你是CET写作评分助手，不是代写助手
  - 输出必须符合JSON Schema
  - 若证据不足，标记review_required而不是伪造确定结论
required_output:
  - score_band
  - dimensions
  - strengths
  - issues
  - revision_suggestions
  - confidence
```

### 5.3 数据模型与系统设计

#### 系统边界与技术选型

| 层 | 推荐方案 | 说明 |
|----|---------|------|
| Web API | Python 3.11 + FastAPI + Pydantic v2 | 接口契约清晰、开发效率高 |
| ORM / DB | SQLAlchemy 2.0 + PostgreSQL 16 | 适合审计、统计、状态流转 |
| Cache / Queue | Redis 7 | 缓存、限流、队列状态共用 |
| Async Job | Celery 或 RQ Worker | 处理评分、周报总结、评测构建 |
| Object Storage | S3/OSS 兼容对象存储 | 保存作文原文、导出文件 |
| Vector Store | `pgvector` on PostgreSQL | MVP 降低复杂度，先不拆独立向量库 |
| Observability | Prometheus + Grafana + structured logs | 看延迟、成功率、成本、低置信度 |

#### 题库来源与合法性策略
1. MVP 阶段不爬取商业题库网站，不直接搬运受版权保护的整卷题库。
2. 首批题库来源限定为：
   - 官方或公开可合法使用的 CET 样题
   - 自建训练题
   - 基于合法公开阅读材料二次加工生成的训练题
3. 题库扩充优先顺序：
   - 合法公开样题结构化整理
   - 自建 passage + 题目
   - 模型辅助生成干扰项、问答题和解析
4. 题库表必须记录：
   - `source_name`
   - `license_status`
   - `question_subtype`
   - `reference_answer`
   - `key_points_json`
5. 任何外部题源进入训练或生产前，必须先过版权与可用性检查。

#### Mermaid ER 图

```mermaid
erDiagram
    USERS ||--o{ USER_EXAM_PROFILES : has
    USERS ||--o{ QUESTION_ATTEMPTS : submits
    USERS ||--o{ WRITING_SUBMISSIONS : submits
    USERS ||--o{ LEARNING_PLANS : owns
    USERS ||--o{ AI_INTERACTIONS : triggers
    USERS ||--o{ FEEDBACK_ITEMS : creates
    QUESTIONS ||--o{ QUESTION_ATTEMPTS : answered_by
    QUESTION_ATTEMPTS ||--|| MISTAKE_BOOKS : creates
    WRITING_SUBMISSIONS ||--o{ ASSESSMENT_RESULTS : scored_as
    ASSESSMENT_RESULTS ||--o{ FEEDBACK_ITEMS : challenged_by
```

#### 核心实体

| 表 | 关键字段 | 说明 |
|----|---------|------|
| `users` | `id, tenant_id, email, password_hash, role, status` | 登录与身份边界 |
| `user_exam_profiles` | `user_id, exam_type, target_score, exam_date, daily_minutes` | 用户目标与学习节奏 |
| `questions` | `exam_type, question_type, stem, answer_key, difficulty` | 题库主数据 |
| `question_attempts` | `user_id, question_id, user_answer, is_correct, mistake_tag` | 客观题作答与错因 |
| `mistake_books` | `question_attempt_id, retry_status` | 错题沉淀 |
| `learning_plans` | `user_id, plan_version, status, plan_json` | 学习计划版本 |
| `writing_submissions` | `user_id, prompt_id, submission_text_ref, source` | 作文/翻译提交 |
| `assessment_results` | `submission_id, status, score_band, confidence, result_json, result_version` | 评分状态与结果 |
| `ai_interactions` | `task_type, prompt_version, model_route, confidence, latency_ms` | AI 审计与评测追踪 |
| `feedback_items` | `target_type, target_id, feedback_type, comment` | 用户纠错反馈 |
| `audit_logs` | `actor_id, action_type, target_type, metadata_json` | 运维与合规审计 |

#### 评分状态机

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running
    running --> completed
    running --> review_required
    running --> failed
    running --> expired
    review_required --> completed
    review_required --> failed
```

#### 关键设计要求
1. `learning_plans` 对 `status = active` 建部分唯一约束。
2. `assessment_results` 以 `submission_id + result_version` 防止旧任务覆盖新结果。
3. 写作原文优先存对象存储引用；数据库保留受控摘要或短文本版本。
4. `ai_interactions` 必须可追到 prompt 版本、模型路由、检索版本和低置信度原因。
5. 学生所有查询必须带 `user_id = current_user.id`；教师和管理员查询学校数据时必须带 `tenant_id` 过滤。

#### 关键 API 契约
<a id="sec-5-3-api"></a>

| API | 作用 | 请求关键字段 | 响应关键字段 |
|-----|------|-------------|-------------|
| `POST /api/v1/auth/register` | 注册 | `email,password` | `user_id,access_token` |
| `GET /api/v1/auth/me` | 获取当前用户 | 无 | `user_id,role,tenant_id,profile_completed` |
| `PUT /api/v1/profile/goal` | 保存目标 | `exam_type,target_score,exam_date,daily_minutes` | `profile_id,updated_at` |
| `POST /api/v1/learning-plans/generate` | 生成计划 | `exam_type,daily_minutes,weakness_tags` | `plan_id,status,weeks` |
| `GET /api/v1/questions` | 查题 | `exam_type,question_type,difficulty,page` | `items,total` |
| `POST /api/v1/question-attempts` | 提交客观题 | `question_id,user_answer,elapsed_seconds` | `attempt_id,is_correct,mistake_tag` |
| `POST /api/v1/ai/explanations` | 错题讲解 | `attempt_id,question_id,mode,follow_up_question` | `summary,steps,mistake_analysis,next_action,confidence` |
| `POST /api/v1/assessments/writing` | 提交评分 | `prompt_id,submission_text,idempotency_key` | `assessment_id,status` |
| `GET /api/v1/assessments/{id}` | 查询评分 | path id | `status,score_band,dimensions,needs_review` |
| `POST /api/v1/feedback/ai-output` | 反馈 badcase | `target_type,target_id,feedback_type,comment` | `feedback_id,status` |
| `GET /api/v1/dashboard/weekly-summary` | 周报 | 周范围 | `completion_rate,accuracy_trend,weakness_tags,ai_summary` |

---

<a id="sec-6"></a>
## 6. 非功能性需求

### 6.1 性能指标

| 场景 | 指标 | 目标 |
|------|------|------|
| 登录/基础接口 | P75 | `< 800ms` |
| 查题接口 | P75 | `< 1.2s` |
| Practice 内联 AI 解释 | P75 | `< 3s` |
| 同步评分 | P75 | `< 5s` |
| 异步评分完成 | P95 | `< 60s` |
| 周报基础统计 | P75 | `< 2s` |

### 6.2 安全与合规
1. 全站 HTTPS。
2. 密码使用 Argon2 或 bcrypt。
3. 所有关键写入接口具备限流与幂等设计。
4. 学生作文、翻译、反馈文本默认视为敏感教育数据。
5. 日志中不得输出原文作文、密码、Token、完整身份信息。
6. 为未来学校采购保留租户隔离和审计导出能力。
7. 学术诚信策略必须落在 Prompt、Safety 规则和前端提示三处，而不是只靠一处文案。

### 6.3 可观测性
1. 所有请求生成 `trace_id` 并写入响应头。
2. AI 调用记录 `task_type, model_route, prompt_version, latency_ms, confidence, cost_estimate`。
3. 告警至少覆盖：
   - 评分失败率飙升
   - 结构化输出失败率飙升
   - 单请求成本异常上升
   - 第三方模型不可用
   - Redis 队列积压
4. 必须保留 badcase 查询和回放能力。
5. 前端页面级监控至少覆盖：
   - 登录成功/失败
   - 目标设置保存成功/失败
   - 计划生成成功/失败
   - 作答提交成功/失败
   - Practice 内联 AI 解释成功/降级/失败
   - 写作评分提交成功/结果查询成功/复核提示
   - 反馈纠错提交成功/失败

### 6.4 题库来源与合法性策略
1. **合法公开样题**：优先使用教育部、国家英语考试委员会、各地高校公开发布的近年真题/样题，按源头编号、发布时间记录引用，确保可追溯合法性。
2. **自建题与教师审核**：由教材+教师团队根据官方评分标准拆解题型，自建题库并附带标准解析，避免直接复制其他机构的培训题，所有自建题都需经过命题/复审流程。
3. **模型生成补充**：在已有合法素材基础上使用 LLM 生成变体（通过 prompt 明确“基于已授权题型结构创作”，并保持比例<30%），生成内容在上线前需人审且不带商业题库版权特征。
4. **严格禁止爬取商业题库**：产品设计明确禁止自动爬取或在未授权协议下采集其他商业题库内容，所有接入的第三方内容都需签署数据使用授权或使用公开样题集。

### 6.5 本地模型策略
1. **Qwen 4B 路线适配**：Qwen 4B 的 4B 参数量在学生端/学校端的本地部署和私有化托管场景里提供了良好的语义理解与推理能力，同时延迟与成本可控，适合作为 Practice 内联解释、作文/翻译评分的基础模型。
2. **先用 few-shot + RAG + LoRA**：上线初期不做大规模 fine-tune，而是在 Qwen 4B 上结合 few-shot 示例模板、RAG 检索上下文（题目解析、rubric、做题历史）以及 LoRA 微调（针对于少量目标题型的扣分点调整），以最小投入快速迭代出高置信度结构化输出。
3. **模型训练与升级节奏**：任何训练/微调必须先在离线评测集做回归验证，再灰度，暂不计划自研大模型；后续若需要扩展，可考虑从 LoRA/QLoRA 扩展到混合专家或更大模型，但必须同步成本与审计链路。

---

<a id="sec-7"></a>
## 7. 评估系统

### 7.1 评估维度框架

```mermaid
flowchart TD
    A[AI能力评估] --> B[任务正确性]
    A --> C[结构完整性]
    A --> D[用户可用性]
    A --> E[系统稳定性]
    A --> F[成本与风险]

    B --> B1[评分偏差]
    B --> B2[讲解准确性]
    C --> C1[JSON Schema 合规]
    C --> C2[字段缺失率]
    D --> D1[建议可执行性]
    D --> D2[用户纠错率]
    E --> E1[成功率]
    E --> E2[低置信度率]
    F --> F1[单次成本]
    F --> F2[审核拦截率]
```

### 7.2 评估指标表

| 任务 | 指标 | 说明 | 上线门槛 |
|------|------|------|---------|
| 写作评分 | MAE | 与人工参考分偏差 | `<= 1.0` |
| 写作评分 | 维度完整率 | content/structure/grammar/vocab | `>= 99%` |
| 讲解 | 正确性 rubric | 专家或标注员评分 | `>= 4.2 / 5` |
| 讲解 | 结构完整率 | `summary/steps/mistake_analysis/next_action` | `>= 99%` |
| 系统 | 成功率 | 非 5xx / 非结构失败比例 | `>= 99%` |
| 系统 | 低置信度率 | 太低说明模型不稳，太高说明规则过松 | `5% - 20%` |
| 用户 | 纠错率 | 被用户标记有问题比例 | 持续下降 |
| 成本 | 单请求成本 | 按任务预算 | 不超预算 |

### 7.3 评估测试集
1. **讲解测试集**：覆盖常见题型、常见错误、追问场景。
2. **写作评分测试集**：高分、中分、低分、跑题、语法错误密集、模板化作文。
3. **翻译评分测试集**：忠实度、语法、词汇、结构多样性。
4. **用户纠错回放集**：来自真实用户但经脱敏处理的 badcase。
5. **对抗测试集**：越权提问、代写请求、空文本、超长文本、格式破坏输出。

### 7.4 badcase 分析与迭代闭环

```mermaid
flowchart LR
    A[线上异常 / 用户纠错] --> B[badcase收集]
    B --> C[分类归因]
    C --> D[规则问题]
    C --> E[Prompt问题]
    C --> F[检索问题]
    C --> G[模型问题]
    D --> H[修复与回归]
    E --> H
    F --> H
    G --> H
    H --> I[离线评测]
    I --> J[灰度发布]
    J --> K[线上观察]
    K --> A
```

#### 闭环要求
1. 每条用户纠错反馈必须可追溯到 `task_type + prompt_version + model_route + trace_id`。
2. badcase 至少分为：评分偏差、解释错误、结构失败、安全问题、成本异常。
3. 每次模型/Prompt 更新前，必须抽取上一轮高频 badcase 做回归。
4. 线上 badcase 观察周期默认 `3 - 7 天`，不允许“改了就全量”。

---

<a id="sec-8"></a>
## 8. UI 原型与交互说明

### 8.1 原型范围与版本
- 当前原型范围：学生端 MVP
- 原型来源：本地高保真 Web 原型 / 后续可同步进 Figma
- 当前版本：`ui-prototype-v0.1`
- 设计基线：以 [3.5 学生端 MVP 主流程](#sec-3-5) 和 [4.2 需求项 -> 页面ID 映射矩阵](#sec-4-2) 为准

### 8.2 全局交互约定
- 登录后进入目标设置或学习计划页
- 未登录访问受保护页面时跳转登录页
- 所有页面必须定义 `loading / error / degraded / empty` 四类状态
- 关键写入操作按钮在提交中禁用，避免重复点击
- AI 相关结果页必须显式展示置信度或降级提示

### 8.3 页面级交互说明
<a id="sec-8-3"></a>

| 页面ID | 页面名称 | 状态 | 截图 |
|---|---|---|---|
| P01 | 登录 / 注册 | 已补图 | `./assets/ui/P01-login.png` |
| P02 | 目标设置 | 已补图 | `./assets/ui/P02-goal-setup.png` |
| P03 | 学习计划总览 | 已补图 | `./assets/ui/P03-study-plan.png` |
| P04 | 练习页 | 已补图 | `./assets/ui/P04-practice-result.png` |
| P05 | Practice 内联 AI 解释（独立页调试/备用入口） | 已补图 | `./assets/ui/P05-explanations.png` |
| P06 | 写作提交页 | 已补图 | `./assets/ui/P06-writing-submit.png` |
| P07 | 评分结果页 | 已补图 | `./assets/ui/P07-assessment-result.png` |
| P08 | 周报页 | 已补图 | `./assets/ui/P08-weekly-dashboard.png` |
| P09 | 反馈纠错弹窗/表单 | 已补图 | `./assets/ui/P09-feedback.png` |

#### P01 登录 / 注册
- 页面目标：让学生进入系统并建立登录态。
- 入口与前置条件：公开入口，无需登录。
- 截图：

![P01 登录页](./assets/ui/P01-login.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Email` 输入框 | 输入账号邮箱 |
| `Password` 输入框 | 输入登录密码 |
| `Sign in` 按钮 | 调用 `/api/v1/auth/login`，成功后拉取 `/auth/me`，进入目标设置页 |
| `Authenticating` loading 卡片 | 登录提交中展示反馈 |
| 错误卡片 | 登录失败时展示错误信息 |

#### P02 目标设置
- 页面目标：采集考试类型、目标分、考试日期和日学习时长。
- 入口与前置条件：登录后首次进入，或从导航手动进入。
- 截图：

![P02 目标设置](./assets/ui/P02-goal-setup.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Exam Type` 下拉框 | 选择 CET-4 或 CET-6 |
| `Target Score` 输入框 | 设置目标分 |
| `Exam Date` 日期框 | 设置考试日期 |
| `Daily Minutes` 输入框 | 设置日学习时长 |
| `Save Goal` 按钮 | 调用 `/api/v1/profile/goal` 保存目标并跳转学习计划页 |
| 成功提示 `Saved at` | 展示最近保存时间 |

#### P03 学习计划总览
- 页面目标：展示当前 4 周学习计划，并引导进入练习页。
- 入口与前置条件：已设置目标。
- 截图：

![P03 学习计划](./assets/ui/P03-study-plan.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Regenerate Plan` 按钮 | 调用 `/learning-plans/generate` 重新生成计划 |
| `Go To Practice` 按钮 | 跳转练习页 |
| 周计划卡片 | 展示每周 focus 和任务拆解 |
| loading / error / empty 状态 | 处理计划未生成、加载失败等异常 |

#### P04 练习页
- 页面目标：完成客观题作答，并把结果导向 Practice 内联 AI 解释。
- 入口与前置条件：已有学习计划或从导航进入。
- 截图：

![P04 练习页](./assets/ui/P04-practice-result.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Refresh Questions` 按钮 | 调用 `/questions` 刷新题目 |
| 选项单选按钮 | 选择答案 |
| `Submit Answer` 按钮 | 调用 `/question-attempts` 提交作答 |
| `Attempt Result` 区块 | 展示正误、标准答案、错因标签、是否加入错题本 |
| `Ask For Explanation` 按钮 | 触发 Practice 内联 AI 解释（优先在当前页展示结构化解释，低置信度或调试时提示进入独立页）并携带 `attemptId/questionId` |

#### P05 Practice 内联 AI 解释（独立页调试/备用入口）
- 页面目标：在练习页内联展现结构化解释流，能在用户当下题目上下文立即看到 `summary/steps/mistake_analysis/next_action`，同时保留独立的辅助页用于手动定位 `attemptId`、`questionId` 或调试异常讲解。
- 入口与前置条件：来自练习页自动带入 `attemptId/questionId`，低置信度或开发/QA 需要时可直接跳转独立页展开。
- 截图：

![P05 AI讲解页](./assets/ui/P05-explanations.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Attempt ID` 输入框 | 调试场景下指定要解释的作答记录（inline 请求由练习页自动传入） |
| `Question ID` 输入框 | 手动指定题目 ID 或校验上下文 |
| `Follow-up Question` 文本框 | 填写追问（同 Practice 内联行为） |
| `Generate Explanation` 按钮 | 调用 `/ai/explanations` 获取结构化解释 |
| `Explanation Result` 区块 | 展示 `summary / steps / mistake_analysis / next_action`，内联与独立页共用相同结构 |
| 降级提示条 | 当 `degraded=true` 时展示 fallback 提示并建议返回 Practice 页面查看简化版本 |
| `Submit Feedback` 按钮 | 提交当前讲解问题进入 badcase 闭环 |
| `Continue To Writing` 按钮 | 跳转写作提交页 |

#### P06 写作提交页
- 页面目标：提交作文/翻译内容进入评分。
- 入口与前置条件：登录状态下可随时进入。
- 截图：

![P06 写作提交页](./assets/ui/P06-writing-submit.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Prompt ID` 输入框 | 指定题目 ID |
| `Submission Text` 文本域 | 输入作文/翻译内容 |
| `Submit for Scoring` 按钮 | 调用 `/assessments/writing` 提交评分任务 |
| 错误卡片 | 提交失败时展示错误 |

#### P07 评分结果页
- 页面目标：展示结构化评分结果，并引导去周报页。
- 入口与前置条件：写作提交成功后自动跳转。
- 截图：

![P07 评分结果页](./assets/ui/P07-assessment-result.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Refresh` 按钮 | 调用 `/assessments/{assessment_id}` 重新拉取结果 |
| `Status` 标签 | 显示当前评分状态 |
| `Review Required` 标签 | 低置信度或需人工复核时展示 |
| 维度分卡片 | 展示 `content / structure / grammar / vocab` |
| `Issues` 区块 | 展示主要问题 |
| `Revision Suggestions` 区块 | 展示改写建议 |
| `Submit Feedback` 按钮 | 提交评分纠错反馈 |
| `View Weekly Dashboard` 按钮 | 跳转周报页 |

#### P08 周报页
- 页面目标：展示一周学习复盘与 AI 总结。
- 入口与前置条件：登录后可查看。
- 截图：

![P08 周报页](./assets/ui/P08-weekly-dashboard.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `Refresh` 按钮 | 调用 `/dashboard/weekly-summary` 刷新周报 |
| 指标卡片 | 展示完成任务数、完成率、正确率趋势 |
| `Weakness Tags` 区块 | 展示薄弱点标签 |
| AI Summary 区块 | 展示 AI 周总结 |
| 降级提示条 | AI 总结失败但基础统计仍可用时提示 |

#### P09 反馈纠错弹窗 / 表单
- 页面目标：让学生对 Practice 内联 AI 解释（或调试页）和评分结果发起纠错反馈，进入 badcase 闭环。
- 入口与前置条件：从 Practice 解释区域、独立调试页或评分结果页点击 `反馈 / 有问题` 按钮进入。
- 截图：

![P09 反馈纠错](./assets/ui/P09-feedback.png)

| 按钮 / 区域 | 功能 |
|---|---|
| `反馈类型` 下拉框 | 选择 `incorrect_score / wrong_explanation / unsafe_output / other` |
| `Comment` 文本域 | 输入纠错原因和补充说明 |
| `Submit Feedback` 按钮 | 调用 `/feedback/ai-output` 提交 badcase |
| `Cancel` 按钮 | 关闭弹窗/返回上一页 |
| `Success` 提示 | 提交成功后告知已进入复核队列 |
| `Error` 提示 | 提交失败时允许重试 |

### 8.4 关键跨页状态流
- 写作评分：提交 -> 处理中/已提交 -> 完成 / 复核 / 失败
- 练习讲解：作答结果 -> 请求讲解 -> 讲解成功 / 降级讲解 / 错误重试
- 周报：基础统计必达 -> AI 总结可降级

### 8.5 P10 系统状态与异常态总览

| 状态ID | 状态名称 | 触发场景 | 用户看到什么 | 处理动作 |
|---|---|---|---|---|
| S01 | Loading | 登录、查题、讲解、评分、周报加载中 | loading 卡片 / 按钮禁用 | 防重复点击 |
| S02 | Empty | 无计划、无题目、无周报数据 | 空状态卡片 + 引导文案 | 提供返回入口 |
| S03 | Error | 网络失败、接口返回 4xx/5xx | 错误卡片 + retry | 可重试 |
| S04 | Degraded | AI 回退、AI 总结降级、讲解低置信度 | 降级提示条 | 保留主链路继续使用 |
| S05 | Unauthorized | Token 失效、未登录访问受保护页 | 跳转登录页 | 清理登录态 |

---

<a id="sec-9"></a>
## 9. 页面截图回写模板

### 9.1 使用规则
- 每张截图与一个页面ID绑定
- 截图文件名建议：`Pxx-page-name-v0.1.png`
- 每张图下必须附按钮/区域说明表

### 9.2 页面说明模板
<a id="sec-9-2"></a>

```markdown
#### [页面ID] 页面名称
- 页面目标：
- 入口与前置条件：
- 关键按钮：
- 按钮行为：
- 异常态：
- 截图：
- 对应需求/API：
- 待确认项：
```

### 9.3 回写进度看板

| 页面ID | 页面名称 | 负责人 | 状态 | 更新时间 |
|---|---|---|---|---|
| P01 | 登录 / 注册 | Codex | 已完成 | 2026-04-02 |
| P02 | 目标设置 | Codex | 已完成 | 2026-04-02 |
| P03 | 学习计划总览 | Codex | 已完成 | 2026-04-02 |
| P04 | 练习页 | Codex | 已完成 | 2026-04-02 |
| P05 | Practice 内联 AI 解释（独立页调试/备用入口） | Codex | 已完成 | 2026-04-02 |
| P06 | 写作提交页 | Codex | 已完成 | 2026-04-02 |
| P07 | 评分结果页 | Codex | 已完成 | 2026-04-02 |
| P08 | 周报页 | Codex | 已完成 | 2026-04-02 |
| P09 | 反馈纠错弹窗/表单 | Codex | 已完成 | 2026-04-02 |

### 9.4 本轮 PRD 补完记录（2026-04-02）
- 补了可点击目录和阅读导航
- 补了学生端 UI 原型章节
- 回写了 8 张真实页面截图
- 补了 `P09 反馈纠错` 页说明
- 补了 `P10 系统状态与异常态总览`
- 补了前端页面级可观测性要求

---

<a id="sec-10"></a>
## 10. 实施与上线门槛

### 10.1 版本门禁
1. 在 Web API、核心实体、评分状态机或其他关键契约未冻结前，不应进入开发冲刺，否则会引发不稳定的用户体验与退费风险。
2. 如果评测集和回归脚本无法运行，则无法对 AI 输出质量进行验证，也不应灰度发布能力点。
3. 当 `trace_id`/结构化日志/敏感字段脱敏机制未上线，用户出现问题时无法追溯，体验与合规风险被放大。
4. 成本预算与告警阈值未确认时继续开放付费流量会牺牲稳定性和成本可控性，必须在门禁解锁前先完成这些观测保障。

### 10.2 依赖与风险
1. 题库解析质量不足，会先伤害讲解效果，再伤害留存。
2. rubric 不稳定，会直接伤害评分可信度。
3. 第三方模型配额或限流问题，会在考前高峰放大。
4. 如果学校端隔离边界设计过晚，后续 ToB 会返工。

---

<a id="sec-11"></a>
## 11. 附录：最新外部参考

> 以下资料用于 1.1 与 2.1 的最新背景判断，时间基准为 `2026-04-01`。

1. 教育部：《教育强国建设规划纲要（2024—2035年）》，`2025-01-19`  
   https://www.moe.gov.cn/jyb_xxgk/moe_1777/moe_1778/202501/t20250119_1176193.html
2. 教育部：国家教育数字化战略行动 2025 年部署会，`2025-03-28`  
   https://www.moe.gov.cn/jyb_zzjg/huodong/202503/t20250328_1185222.html
3. 教育部：《中国智慧教育白皮书》和启动国家教育数字化战略行动 2.0，`2025-05-16`  
   https://www.moe.gov.cn/jyb_xwfb/xw_zt/moe_357/2025/2025_zt06/cgfb/202505/t20250507_1189603.html
4. 教育部：国家教育数字化战略行动 2026 年部署会，`2026-03-31`  
   https://www.moe.gov.cn/jyb_zzjg/huodong/202603/t20260331_1432621.html
5. 中国教育考试网：2026 年上半年全国大学英语四、六级考试报名工作启动，`2026-03-06`  
   https://cet.neea.edu.cn/html1/report/2603/2-1.htm
6. 有道智云 AI 开放平台英文作文批改能力文档  
   https://ai.youdao.com/DOCSIRMA/html/learn/api/yyzwpgwbsrgjb/index.html
7. 批改网官网  
   https://www.pigai.org/
8. 扇贝官方产品介绍  
   https://web.shanbay.com/company/jieshao
9. 百词斩官网  
   https://www.baicizhan.com/
