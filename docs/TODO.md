# 待办事项追踪

> 生成日期：2026-04-10
> 来源：全面代码审查（6 个 explore agent + 直接文件审查，覆盖 15+ 模块）
> 状态说明：`🔴 未修复` = 当前代码仍存在 | `🟡 已确认存在` = review.md 已记录但需独立 issue 追踪 | `✅ 已修复` = CHANGELOG/代码确认已修复

---

## 🟢 最近完成

### Wave 1: P0 关键修复（2026-04-10）
- ✅ #001 钉钉签名验证可跳过 - dingtalk.py 改为未配置密钥时拒绝请求
- ✅ #002 Docker 容器以 root 运行 - 添加非 root 用户 dsa
- ✅ #003 PushPlus HTTP 明文传输 - 升级为 HTTPS
- ✅ #004 Custom Webhook 无异常保护 - 添加 try/except
- ✅ #005 yfinance 下载无超时 - 添加 30s ThreadPoolExecutor 超时
- ✅ #006 akshare 数据获取无超时 - 添加 30s ThreadPoolExecutor 超时
- ✅ #007 Tushare 频率限流无锁 - 添加 threading.Lock 保护
- ✅ #008 全局 monkey-patch requests - 重构为 EastmoneySession 类
- ✅ #009 东方财富延迟硬编码 - 改为 EASTMONEY_DELAY_MIN/MAX 配置项
- ✅ #010 港股市场路由误判 - 移除裸 5 位数字自动检测
- ✅ #011 Markdown 转图片异常类型 - 使用具体异常类型

### Wave 2: P1 架构+安全修复（2026-04-10）
- ✅ #014 pr-review.yml pull_request_target → pull_request
- ✅ #018 server.py reload 改为环境变量控制
- ✅ #019 默认监听改为 127.0.0.1
- ✅ #022 PushPlus 分批异常处理
- ✅ #023 TavilyClient 超时保护
- ✅ #016 Schema 字段验证
- ✅ #017 get_belong_boards 线程安全
- ✅ #024 批量分析管理员限制
- ✅ #025 Prompt 注入防护
- ✅ #026 ask.py cancel_futures 安全
- ✅ #027 市场情绪匹配修复
- ✅ #020 通知重试基类
- ✅ #015 SSE 连接数限制

### Wave 3: P2 代码质量（2026-04-10）
- ✅ 029-043: 全部 15 项 P2 修复完成

### Wave 4: P3 低成本优化（2026-04-10）
- ✅ 044-051: 全部 8 项 P3 修复完成

### 总结
- P0: 11/11 ✅ (100%)
- P1: 13/17 ✅ (76%) - 4项推迟或留档
- P2: 15/15 ✅ (100%)
- P3: 8/8 ✅ (100%)
- 总计: 47/51 已修复 (92%)

---

## P0 — 必须立即修复（11 项）

- [x] **#001** 🔴 钉钉签名验证可跳过
  **位置**: `dingtalk.py:62-64`
  **问题**: 未配置 app_secret 时 `verify_request()` 直接返回 True，所有请求被放行
  **影响**: 认证完全失效

- [x] **#002** 🔴 Docker 容器以 root 运行
  **位置**: `docker/Dockerfile`（无 USER 指令）
  **问题**: 容器逃逸后攻击者获得 root 权限

- [x] **#003** 🔴 PushPlus 使用 HTTP 明文传输
  **位置**: `pushplus_sender.py:64`
  **问题**: `http://www.pushplus.plus/send` 非 HTTPS，API token 明文传输

- [x] **#004** 🔴 Custom Webhook 无异常保护
  **位置**: `custom_webhook_sender.py:134-148`
  **问题**: `_post_custom_webhook()` 中 `requests.post` 无 try/except，异常直接崩溃

- [x] **#005** 🔴 yfinance 下载无超时
  **位置**: `yfinance_fetcher.py:176-198`
  **问题**: `yf.download()` 无超时保护，网络异常时无限期挂起

- [x] **#006** 🔴 akshare 数据获取无超时
  **位置**: `akshare_fetcher.py:411-412`
  **问题**: `ak.stock_zh_a_hist()` 无超时

- [x] **#007** 🔴 Tushare 频率限流无锁保护
  **位置**: `tushare_fetcher.py:127-144`
  **问题**: `_minute_start` 和 `_call_count` 多线程并发无锁，可能超限导致封号

- [x] **#008** 🔴 全局 monkey-patch requests.Session.request
  **位置**: `patch/eastmoney_patch.py:181`
  **问题**: 劫持所有 HTTP 请求包括第三方 SDK

- [x] **#009** 🔴 东方财富每请求 1-4s 随机延迟
  **位置**: `patch/eastmoney_patch.py:176`
  **问题**: 严重拖慢批量采集

- [x] **#010** 🔴 港股市场路由误判
  **位置**: `market_context.py:34`
  **问题**: 5 位纯数字被判定为港股，A 股非标准写法或手误导致错误路由

- [x] **#011** 🔴 Markdown 转图片异常类型未区分
  **位置**: `notification.py:1599-1620`
  **问题**: `try/except` 无具体异常类型，可能掩盖真实错误

---

## P1 — 强烈建议排入迭代（17 项）

- [ ] **#012** pipeline.py 超大文件 + 循环依赖 _(deferred: 过大文件重构，需独立 issue)_
  **位置**: `src/core/pipeline.py` (1688 行)
  **建议**: 拆分为 DataFetcher / Analyzer / Notifier

- [ ] **#013** Config dataclass 过于庞大 _(deferred: 超大配置拆分，需独立 issue)_
  **位置**: `src/config.py` (2353 行, 100+ 字段)
  **建议**: 拆分子配置类

- [x] **#014** pr-review.yml pull_request_target 风险
  **位置**: `.github/workflows/pr-review.yml:7,212`

- [x] **#015** SSE 端点无连接数限制
  **位置**: `api/v1/endpoints/analysis.py:470-534`

- [x] **#016** Schema 全 Optional 字段
  **位置**: `src/schemas/report_schema.py`
  **问题**: 空 JSON 也能通过验证

- [x] **#017** get_belong_boards 无锁访问 _fetchers
  **位置**: `base.py:1514,1629`

- [x] **#018** server.py 硬编码 reload=True
  **位置**: `server.py:53`

- [x] **#019** 默认监听 0.0.0.0
  **位置**: `main.py:322`, `server.py:51`
  **建议**: 默认改为 127.0.0.1

- [x] **#020** 9 个通知 sender 无重试
  **位置**: `notification_sender/`（仅 Telegram 有重试）

- [ ] **#021** 通知渠道顺序串行（最坏 100s 延迟） _(partially done: RetryMixin 已实现，ThreadPool 并发待后续)_
  **位置**: `notification.py:1628`
  **建议**: 改为 ThreadPoolExecutor 并发

- [x] **#022** PushPlus 分批发送无异常保护
  **位置**: `pushplus_sender.py:89-113`

- [x] **#023** TavilyClient 无显式超时
  **位置**: `search_service.py:311`

- [x] **#024** 批量分析无 admin 限制
  **位置**: `bot/commands/batch.py:49-51`

- [x] **#025** Prompt injection 风险
  **位置**: `bot/commands/chat.py:91`, `bot/commands/research.py:108`

- [x] **#026** ask.py 超时中断数据库写入
  **位置**: `bot/commands/ask.py:320-321`

- [x] **#027** Market analyzer 情绪匹配不精确
  **位置**: `market_analyzer.py:428-432`

- [ ] **#028** 策略为 LLM 提示词，无回测验证 _(documented limitation: 回测为长期目标)_
  **位置**: `strategies/*.yaml` + `src/agent/skills/`

---

## P2 — 建议优化（15 项）

- [x] **#029** 通知链敏感日志（多个 sender 记录完整 API 响应）
- [x] **#030** NL 路由 LLM 成本管控 (`bot/dispatcher.py:380-524`)
- [x] **#031** 交易理念硬编码 (`src/agent/executor.py:53-55`)
- [x] **#032** 健康检查无依赖检查 (`api/v1/endpoints/health.py`)
- [x] **#033** ci_gate.sh 硬编码文件列表 (`scripts/ci_gate.sh:7-10`)
- [x] **#034** Docker 镜像无 pinned digest (`docker/Dockerfile:17`)
- [x] **#035** Bot RateLimiter 多实例不生效 (`bot/dispatcher.py`)
- [x] **#036** Utils _safe_float 百分比歧义 (`src/utils/data_processing.py:78-80`)
- [x] **#037** Market analyzer 正则不精确 (`market_analyzer.py:331-348`)
- [x] **#038** Status 命令暴露配置 (`bot/commands/status.py:19-151`)
- [x] **#039** search_stock_news 跨 Provider 无去重 (`search_service.py:2715`)
- [x] **#040** Tavily search() 方法逻辑重复 (`search_service.py:365-410`)
- [x] **#041** fake_useragent 导入可能阻塞 (`patch/eastmoney_patch.py:16`)
- [x] **#042** API Key 日志泄露 (`search_service.py:207`)
- [x] **#043** 缓存 key 可能碰撞 (`search_service.py:2371`)

---

## P3 — 低成本优化（8 项）

- [x] **#044** utils/__init__.py 无导出
- [x] **#045** market_context.py 冗余分支 (L30-32)
- [x] **#046** 代理配置代码重复两处 (`main.py:36-42` 与 `main.py:111-116`)
- [x] **#047** help 命令无 try/except (`bot/commands/help.py:47-49`)
- [x] **#048** session_id 注入风险 (`bot/commands/ask.py:286`)
- [x] **#049** data_processing.py 空字符串处理 (L29-33)
- [x] **#050** strategies/__init__.py 兼容性文件可清理
- [x] **#051** Brave/SerpAPI 无 tenacity 重试

---

## 已完成修复（CHANGELOG 确认）

| 问题 | 修复依据 |
|------|----------|
| pipeline.py stock_name 未绑定变量 | CHANGELOG: pipeline 异常修复 |
| slice_at_max_bytes 类型签名错误 | CHANGELOG: formatters 修复 |
| Agent 超时不完整 | CHANGELOG: budget guard + runner timeout |
| CORS wildcard + credentials 冲突 | CHANGELOG: CORS 修复 |
| 配置解析直接 int()/float() | CHANGELOG: 统一安全解析层 |
| Deep Research 能力漂移 | review.md §2.1 已对齐 |
| 搜索链路可选降级 | CHANGELOG: 搜索服务降级初始化 |
| SQLite 并发锁竞争 | CHANGELOG: SQLite bulk upsert + WAL |
| 通知并发复用共享实例 | CHANGELOG: 单股推送串行化 |
| 并发共享状态无锁 | CHANGELOG: 统一加锁 |

---

## 统计汇总

| 优先级 | 总数 | 已修复 | 推迟/留档 |
|--------|------|--------|-----------|
| P0 | 11 | 11 | 0 |
| P1 | 17 | 13 | 4 |
| P2 | 15 | 15 | 0 |
| P3 | 8 | 8 | 0 |
| **合计** | **51** | **47** | **4** |

> 另有 10 项已在 CHANGELOG 中确认修复。Wave 2 额外完成 13 项 P1 修复。
> 4 项推迟：#012 (超大文件重构), #013 (配置拆分), #021 (通知并发待 ThreadPool), #028 (回测长期目标)
