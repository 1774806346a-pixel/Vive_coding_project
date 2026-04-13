# A-share MVP Product Optimization Backlog

## Summary

当前代码与 PRD / spec / plan 主体是基本相符的，核心主链路已经具备：
- 搜索
- 详情页
- 多周期 K 线
- 指标
- AI 说明
- 追问
- 自选股
- 缓存
- prewarm
- 基础埋点

现在的重点已经不是“能不能跑”，而是进一步提升：
- 产品可信度
- 高频使用效率
- 盯盘/分析深度
- 文档与工程完整度

这个 backlog 记录的是基于当前代码状态整理出的优化项，偏重“产品深度用户视角”，并尽量拆成独立可落地的小任务。

---

## A. 高优先级：直接提升可用性

### Task A1：搜索结果加行情快照
**目标**
- 在搜索结果里直接显示：
  - 最新价
  - 涨跌幅
  - 自选状态

**为什么**
- 减少一次点击成本，适合重度用户快速筛股票。

**可能文件**
- `apps/web/components/search-box.tsx`
- `apps/web/lib/api.ts`

**优先级**
- P0

---

### Task A2：搜索结果支持键盘导航
**目标**
- 支持：
  - ↑ ↓ 选择
  - Enter 打开详情

**为什么**
- 重度用户搜索会高频使用键盘。

**可能文件**
- `apps/web/components/search-box.tsx`

**优先级**
- P1

---

### Task A3：详情页显示“数据时间”
**目标**
- 在 quote / candles / analysis 区块显示：
  - 数据时间
  - 说明生成时间
  - 是否延迟数据

**为什么**
- 可信度比“纯有数据”更重要。

**可能文件**
- `apps/web/components/stock-header.tsx`
- `apps/web/components/analysis-card.tsx`

**优先级**
- P0

---

### Task A4：修分钟线回退提示的生命周期
**目标**
- 让“分钟级 K 线暂时不可用”提示：
  - 回退后能正常消失/重置
  - 下次成功请求不会残留旧提示
  - 可选加“重试分钟线”按钮

**为什么**
- 现在已经有回退，但 UX 还可以更稳。

**可能文件**
- `apps/web/components/stock-detail-scene.tsx`

**优先级**
- P0

---

## B. 高优先级：提升盯盘/分析体验

### Task B1：K 线加成交量副图
**目标**
- 在主图下增加 volume 区

**为什么**
- A 股用户看 K 线不看量，价值会打折。

**可能文件**
- `apps/web/components/candles-chart.tsx`

**优先级**
- P0

---

### Task B2：MA 支持开关
**目标**
- 支持 MA5 / MA10 / MA20 显示开关

**为什么**
- 不同用户关注不同线，减少图面噪音。

**可能文件**
- `apps/web/components/candles-chart.tsx`
- `apps/web/components/indicator-panel.tsx`

**优先级**
- P1

---

### Task B3：把 MACD / RSI 从“文字”升级成“小图”
**目标**
- 指标区改成真正的图形区，而不是只显示一个数值

**为什么**
- 现在更像调试面板，不像分析产品。

**可能文件**
- `apps/web/components/indicator-panel.tsx`

**优先级**
- P1

---

### Task B4：AI 说明补“依据来源”
**目标**
- 在分析卡里明确标注依据，例如：
  - 最新价/涨跌
  - MA/MACD/RSI
  - 最近新闻标题

**为什么**
- 提升用户信任感，降低“像在胡说”的感觉。

**可能文件**
- `apps/web/components/analysis-card.tsx`
- `apps/api/app/services/analysis_service.py`

**优先级**
- P0

---

## C. 中优先级：提升追问体验

### Task C1：追问区域展示 Q/A 对
**目标**
- 把用户问题也显示出来，而不是只显示 AI 回答

**为什么**
- 现在像“回答列表”，不像对话。

**可能文件**
- `apps/web/components/follow-up-chat.tsx`

**优先级**
- P0

---

### Task C2：追问增加 loading / error / retry
**目标**
- 追问时有：
  - 发送中
  - 失败提示
  - 重试入口

**为什么**
- 重度用户不会容忍“按了没反应”。

**可能文件**
- `apps/web/components/follow-up-chat.tsx`

**优先级**
- P1

---

### Task C3：按 symbol + interval 保留本地追问上下文
**目标**
- 同一只股票、同一周期下，页面切换回来还能看到最近追问历史

**为什么**
- 更像连续分析，而不是一次性问答。

**可能文件**
- `apps/web/components/follow-up-chat.tsx`
- `apps/web/lib/storage.ts`

**优先级**
- P1

---

## D. 中优先级：提升 watchlist 监控能力

### Task D1：自选股支持排序
**目标**
- 支持按：
  - 涨跌幅
  - 最新价
  - 名称
  排序

**为什么**
- 监控页面最基本的能力。

**可能文件**
- `apps/web/components/watchlist-table.tsx`

**优先级**
- P0

---

### Task D2：最近刷新时间使用真实行情时间
**目标**
- 不要只显示本地刷新的时间，优先显示行情 `timestamp`

**为什么**
- “页面刷新了”不等于“行情是新的”。

**可能文件**
- `apps/web/components/watchlist-table.tsx`

**优先级**
- P1

---

### Task D3：后端增加批量 quotes 接口
**目标**
- 增加一个 batch quotes endpoint，减少 watchlist 多次请求

**为什么**
- 自选股多了以后，前端逐个请求会越来越重。

**可能文件**
- `apps/api/app/api/routes/stocks.py`
- `apps/web/lib/api.ts`
- `apps/web/components/watchlist-table.tsx`

**优先级**
- P0

---

## E. 中优先级：提升系统可信度和稳定性

### Task E1：页面显示当前数据源模式
**目标**
- 明确提示当前是：
  - real provider
  - demo provider

**为什么**
- 这个非常重要，不然用户可能把 demo 数据当真。

**可能文件**
- `apps/api/app/api/deps.py`
- `apps/web/components/stock-header.tsx`

**优先级**
- P0

---

### Task E2：统一 API 上游错误映射
**目标**
- 把 quote/candles/news 也像 search 一样，统一转成可控错误

**为什么**
- 现在错误表现不够一致。

**可能文件**
- `apps/api/app/api/routes/stocks.py`

**优先级**
- P0

---

### Task E3：增加 API 耗时日志/中间件
**目标**
- 记录：
  - path
  - status
  - latency
  - cache hit/miss（后续可加）

**为什么**
- 后面排查 provider 慢、缓存收益、prewarm 效果都需要。

**可能文件**
- `apps/api/app/main.py`

**优先级**
- P1

---

## F. 低到中优先级：文档和工程收尾

### Task F1：同步 plan 文档状态
**目标**
- 把已经完成的项从 remaining 里拿掉，避免文档误导

**为什么**
- 现在代码已经领先文档了。

**可能文件**
- `docs/superpowers/plans/2026-04-06-a-share-stock-query-mvp.md`

**优先级**
- P1

---

### Task F2：补真实 README / 启动说明
**目标**
- 替换默认模板内容，写清：
  - 怎么启动前后端
  - 环境变量
  - 测试命令
  - prewarm 配置

**为什么**
- 现在更像内部状态，不像可交接项目。

**可能文件**
- `apps/web/README.md`

**优先级**
- P1

---

## Recommended first batch

如果只做“最值得的一批”，建议先做这 8 个：

1. Task A1 搜索结果加行情快照
2. Task A3 详情页显示数据时间
3. Task B1 K 线加成交量副图
4. Task B4 AI 说明补依据来源
5. Task C1 追问显示 Q/A 对
6. Task D1 自选股支持排序
7. Task D3 批量 quotes 接口
8. Task E1 显示当前数据源模式

---

## Notes

- 当前 backlog 偏“产品与体验优化”，不包含更深的 provider 源头抓取优化。
- 如果后续要进一步收敛，可以再拆成：
  - 本周可做
  - 下周可做
  - 需要后端配合
  - 需要产品确认
