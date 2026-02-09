Spec: X-Sentiment-Based Trading Bot (Alpha-X)

1. 项目概述本项目的目标是开发一个自动化辅助交易系统。该系统通过监听 X (原 Twitter) 上特定 KOL（大V）的推文，利用 Gemini 1.5/2.0 API 进行情感和逻辑分析，判断其对特定股票或加密货币的看涨/看跌（Bullish/Bearish）态度，并根据综合情绪指标执行交易决策。

2. 核心流程架构数据采集：
- 通过 X API 实时流或轮询监听指定 User ID 的推文。
- AI 解析：将推文原文发送给 Gemini，要求返回结构化 JSON（币种/股票代码、观点评分、置信度、理由）。
- 情绪聚合：维护一个内存中的“情绪池”，对不同影响力的 KOL 给予不同权重。
- 交易决策：当情绪指数突破阈值（例如：80% 专家看涨）时，触发下单。
- 执行与监控：通过交易所 API（如 Binance API 或 Alpaca API）下单，并记录日志。

3. 技术栈要求语言: 
- Python 3.11+
- 核心库:
- tweepy: 连接 X API
- google-generativeai: 调用 Gemini API
- pandas: 数据处理与聚合
- ccxt: 加密货币交易所对接 (或 alpaca-trade-api 用于美股)
- 数据库: SQLite (用于记录推文解析历史和交易日志)
- 配置管理: python-dotenv (管理 API Keys)

4. 详细模块规范
4.1 推文监听模块 (scanner.py)
支持从 config.yaml 加载目标 KOL 列表。
实时过滤包含特定关键词（如 $BTC, $TSLA, #ETH）或特定符号的推文。
具备断线重连机制和 Rate Limit（频率限制）避让策略。

4.2 Gemini 解析模块 (analyzer.py)
- Prompt 策略: 使用 System Instruction 确保返回 JSON 格式。
- 输出格式: 固定为 JSON 格式，包含 symbol（币种/股票代码）、sentiment（看涨/看跌）、score（0-1 之间的浮点数）、reasoning（分析理由）。
示例输出:
```json
{
  "symbol": "BTC",
  "sentiment": "bullish",
  "score": 0.85, 
  "reasoning": "Mentioned institutional adoption and technical breakout."
}
```
- 异常处理: 若推文无关或语意模糊，需返回 neutral。

4.3 交易策略模块 (strategy.py)
- 权重计算: $FinalScore = \sum (SentimentScore \times KOL\_Weight)$。
- 买入条件: $FinalScore > 0.7$ 且 1小时内至少有 3 位 KOL 发声。
- 止盈止损: 自动设置 5% 止损和 15% 止盈。

5. 风险控制与约束
- 资金安全: 初始单笔交易金额不得超过总仓位的 2%。
- 防抖机制: 同一币种在 30 分钟内不重复下单。
- API 安全: API Key 必须通过环境变量读取，严禁硬编码。
- 模拟测试: 系统需具备 PAPER_TRADING 模式，在真实下单前进行模拟。

6. 任务清单 (Todo List for AI)
- 初始化项目结构与环境配置。
- 实现 X API 认证与推文流获取。
- 编写 Gemini Prompt 并实现解析函数。
- 构建 SQLite 数据库用于持久化情绪数据。
- 实现简单的移动平均或情绪阈值交易逻辑。
- 集成 CCXT 交易所下单接口。
