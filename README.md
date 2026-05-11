# 财智通 / FinanceMaster

> **中文** | [English](#english)

专业的桌面级金融数据分析平台，自动采集上市公司财务数据，基于严格的金融学原理进行智能分析，内置 AI 基金经理自动驾驶模式。

---

## 功能特性

- **全市场行情** — A 股 5500+ 只、美股、港股三大市场实时行情
- **金融分析** — 50+ 指标（PE/PB/ROE/ROA/DCF/杜邦/Altman Z-Score）
- **技术分析** — MA/EMA/MACD/RSI/KDJ/BOLL/OBV/CCI/DMI/SAR 等 14 种指标
- **策略回测** — 双均线/MACD/布林带等内置策略，支持参数网格优化
- **条件预警** — 26 条规则引擎，覆盖估值/财务/技术/资金/背离
- **AI 基金经理** — 全自动投资决策，多维评分 + 仓位计算 + 止损止盈
- **模拟交易** — A 股/美股/港股三市场，虚拟账户 + 排行榜
- **数据可视化** — 专业 K 线图、技术指标图、资金流向图（ECharts）

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 后端 | Python 3.10+ / FastAPI / SQLAlchemy (异步) / APScheduler |
| 前端 | Vue 3 / TypeScript / Element Plus / ECharts |
| 桌面 | Electron |
| AI | DeepSeek (流式对话 + 结构化分析) |
| 数据源 | 新浪财经 (A 股/美股/港股) / akshare / yfinance |

---

## 快速开始

### 方式一：使用打包版本（推荐）

直接运行项目根目录下的可执行文件，无需安装任何依赖：

- `启动财智通.bat` — Windows 一键启动（同时启动前后端）
- `backend-dist/财智通后端.exe` — 后端独立可执行文件
- `dist-desktop/财智通.exe` — 桌面应用（Electron 打包）

> 打包版本已内置所有依赖，双击即可运行。后端启动后会自动打开浏览器访问前端页面。

### 方式二：源码运行

**后端：**

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

后端默认运行在 `http://localhost:8000`

**前端：**

```bash
cd frontend
npm install
npm run dev
```

前端默认运行在 `http://localhost:5173`

**桌面应用（可选）：**

```bash
cd electron
npm install
npm run dev
```

---

## 项目结构

```
finance-master/
├── backend/                    # Python 后端
│   ├── app/
│   │   ├── api/                # API 路由 (20+ 模块)
│   │   ├── models/             # SQLAlchemy 数据模型
│   │   ├── services/           # 业务逻辑
│   │   │   ├── analysis/       # 分析引擎 (估值/盈利/偿债/成长/技术)
│   │   │   ├── scrapers/       # 数据采集 (A 股/美股/港股)
│   │   │   ├── alerts/         # 预警引擎 (规则/监控)
│   │   │   ├── backtest/       # 回测引擎
│   │   │   ├── fund_manager/   # AI 基金经理 (情报/决策/工作流/绩效)
│   │   │   └── information/    # 信息采集 (新闻/搜索)
│   │   ├── config.py           # 配置
│   │   ├── database.py         # 数据库连接
│   │   └── utils/              # 工具 (金融数学/数据校验)
│   ├── tests/                  # 单元测试
│   └── requirements.txt
├── frontend/                   # Vue 3 前端
│   └── src/
│       ├── api/                # API 封装
│       ├── types/              # TypeScript 类型定义
│       ├── composables/        # 组合式函数 (ECharts)
│       └── views/              # 页面组件 (14 个)
├── electron/                   # Electron 桌面壳
│   ├── dist/                   # 打包产物
│   └── main.js                 # Electron 入口
├── backend-dist/               # 后端打包产物 (.exe)
├── dist-desktop/               # 桌面应用打包产物 (.exe)
├── scripts/                    # 工具脚本 (报告生成/文档)
├── docs/                       # 文档
├── data/                       # 数据存储
├── build-backend.py            # 后端打包脚本 (PyInstaller)
├── build-desktop.py            # 桌面应用打包脚本
└── 启动财智通.bat              # Windows 一键启动
```

---

## 功能模块详解

### 1. 行情系统

| 功能 | 说明 |
|------|------|
| A 股行情 | 5512 只股票，6 大板块（沪深主板/创业板/科创板/北交所），8 大指数 |
| 美股行情 | 道指/纳指/标普 500 + 个股，新浪财经数据源 |
| 港股行情 | 恒生/国企/恒生科技 + 个股，新浪财经数据源 |
| K 线图 | 日 K/周 K，叠加 MA5/MA10/MA20 均线 + 成交量柱状图 |
| 实时行情 | 新浪 API，延迟 < 1 秒 |

### 2. 金融分析引擎

**估值分析：** PE (TTM) / PB / PS / DCF 两阶段现金流折现 / DDM 多阶段股利贴现

**盈利能力：** ROE (杜邦三因素分解) / ROA / 毛利率 / 净利率

**偿债能力：** Altman Z-Score (破产预测) / 资产负债率 / 流动比率 / 速动比率 / 利息覆盖倍数

**成长性：** 营收增长率 / 净利润增长率 / 自由现金流增长率

### 3. 技术分析 (14 种指标)

| 指标 | 说明 |
|------|------|
| MA / EMA | 移动平均线 / 指数移动平均 |
| MACD | 趋势跟踪，金叉/死叉信号 |
| RSI | 相对强弱，超买/超卖判断 |
| KDJ | 随机指标，短线买卖信号 |
| BOLL | 布林带，波动率 + 突破信号 |
| OBV | 能量潮，量价配合分析 |
| BIAS | 乖离率，价格偏离均线程度 |
| WR | 威廉指标，超买超卖 |
| CCI | 商品通道指数，趋势强度 |
| DMI | 趋向指标 (+DI/-DI/ADX) |
| SAR | 抛物线止损转向 |

### 4. 高级分析工具

- **DCF 两阶段估值** — 自由现金流预测 + 终值计算 + 敏感性矩阵 (WACC vs 永续增长率)
- **DDM 多阶段股利贴现** — 适合稳定分红的蓝筹股
- **筹码分布分析** — 获利盘比例 + 压力位 + 支撑位 + 成本集中度
- **可转债分析** — 转股溢价率 / 到期收益率 / 转股价值 / 信用评级
- **ETF 基金筛选** — 指数/行业/债券/商品/海外五大类

### 5. 多因子选股器

7 个预设策略模板：

| 策略 | 条件 |
|------|------|
| 格雷厄姆 | PE < 15, PB < 1.5, 资产负债率 < 50% |
| 巴菲特 | ROE > 15%, 毛利率 > 40%, 净利率 > 10% |
| 成长股 | 营收增长 > 20%, 净利增长 > 25%, ROE > 12% |
| 烟蒂股 | PB < 1, PE < 10 |
| 高质量 | ROE > 20%, 毛利率 > 50%, 低负债 |
| 动量 | 近 20 日涨幅 > 10%, 换手率活跃 |
| 小盘价值 | 市值 < 50 亿, PE < 20, PB < 2 |

支持自定义因子组合（AND 逻辑），结果可 CSV 导出。

### 6. 策略回测引擎

- **内置策略** — 双均线交叉 / MACD 金叉死叉 / 布林带突破
- **交易成本** — 佣金 0.025% + 滑点 0.1%
- **绩效指标** — 年化收益 / 夏普 / Sortino / 最大回撤 / 胜率 / 盈亏比 / Calmar
- **参数优化** — 网格搜索，自动化参数组合测试
- **可视化** — 权益曲线 / 月度收益热力图 / 交易记录

### 7. 条件预警系统 (26 条规则)

| 类别 | 规则 |
|------|------|
| 估值预警 | PE 过高/过低、PB 破净、ROE 异常 |
| 价格预警 | MA 突破、52 周新高/新低、涨跌停、跳空 |
| 成交量预警 | 放量 (>2 倍)、缩量 (<0.3 倍) |
| 技术预警 | MACD 金叉/死叉、RSI 超买/超卖、KDJ 信号 |
| 资金预警 | 主力净流入/流出 > 1 亿 |
| 背离预警 | MACD 顶背离/底背离 |
| 组合预警 | 多条件 AND/OR 逻辑 |

通知方式：浏览器通知 / 邮件 / 微信 Webhook（可扩展）

### 8. AI 基金经理自动驾驶

**市场情报系统：** 全市场异动扫描 / 行业轮动监测 / 新闻情感分析 / 宏观经济追踪 (CPI/PMI/GDP) / 国际市场联动

**投资决策引擎：** 多维评分（基本面 40% + 技术面 30% + 消息面 20% + 宏观面 10%）/ 股票池管理 / 仓位计算（凯利公式/风险平价）/ 止损止盈策略

**每日自动工作流 (9 个定时任务)：**

| 时间 | 任务 |
|------|------|
| 08:00 | 盘前简报：隔夜美股/期货/汇率/重大新闻 |
| 09:15 | 集合竞价分析：异动股票/开盘预判 |
| 09:30 | 开盘监控：涨跌停/大幅高开低开 |
| 10:00 | 早盘小结：资金流向/板块轮动 |
| 11:30 | 午盘分析：上午总结 + 下午预判 |
| 15:00 | 收盘分析：日度表现/持仓盈亏 |
| 16:00 | 龙虎榜 + 资金流向分析 |
| 18:00 | 公告解读：持仓股公告 |
| 20:00 | 晚间报告：交易日记 + 明日策略 |

**执行模式：**
- **仅建议** — AI 只出报告和建议，所有操作需人工确认
- **半自动** — AI 在预设风控范围内自动调仓，超过阈值需确认
- **全自动** — AI 完全自主决策（需设定最大回撤和仓位上限）

### 9. 风控系统

- 仓位上限 / 单只上限 / 行业集中度限制
- 日内熔断 / 回撤限制
- 黑名单管理
- 交易合规检查（5 条规则逐项检查）

### 10. 数据中心

| 数据 | 来源 | 说明 |
|------|------|------|
| 融资融券 | akshare | 两市余额/个股明细 |
| 股东户数 | akshare | 筹码集中度趋势 |
| 限售解禁 | akshare | 按市值排序的解禁日历 |
| 大宗交易 | akshare | 溢价率/买卖营业部 |
| 分红送转 | akshare | 股息率/送转比例 |
| 概念板块 | akshare | 板块排行 + 成分股 |

### 11. 资金流向

- 北向资金（沪股通/深股通每日净流入）
- 板块资金流向排行
- 个股资金流向（主力/超大单/大单/中单/小单）
- 可视化：北向柱状图 + 板块饼图

### 12. 龙虎榜

- 每日龙虎榜数据
- 机构/游资/营业部买卖统计
- 上榜原因 + 净买入排行 TOP 10
- 个股营业部明细查询

### 13. 模拟交易

- 虚拟账户：创建/删除/多账户管理
- 市价买入/卖出 + 佣金 + 滑点
- 持仓管理：实时价格 + 浮动盈亏 + 成本均价
- 绩效统计：总盈亏/收益率/胜率
- 排行榜：总收益率/胜率/交易笔数排名

### 14. 绩效评估系统

- **Brinson 归因分析** — 配置效应 + 选择效应 + 交互效应
- **基准对比** — 沪深 300 / 中证 500 / 创业板指
- **风险指标** — 夏普 / Sortino / Calmar / 最大回撤 / VaR / CVaR
- **收益指标** — 胜率 / 盈亏比 / 信息比率 / 特雷诺比率
- **报告周期** — 日/周/月/季/年

---

## API 端点总览

| 模块 | 路径前缀 | 端点数 | 说明 |
|------|----------|--------|------|
| 公司与行情 | `/api/companies` | 6 | 公司信息/实时行情/财务/历史 K 线 |
| 金融分析 | `/api/analysis` | 8 | 估值/盈利/偿债/成长/技术/综合/Z-Score/杜邦 |
| 高级分析 | `/api/advanced` | 6 | DCF/DDM/筹码/可转债/ETF/综合报告 |
| 条件预警 | `/api/alerts` | 5 | 规则/检查/历史/统计/清空 |
| 策略回测 | `/api/backtest` | 4 | 策略列表/执行/优化/历史 |
| 模拟交易 | `/api/papertrade` | 8 | 账户/买入/卖出/持仓/记录/排行榜 |
| 多因子选股 | `/api/screener` | 3 | 因子/策略/执行 |
| 资金流向 | `/api/fundflow` | 3 | 北向/板块/个股 |
| 龙虎榜 | `/api/dragontiger` | 3 | 每日/个股/营业部 |
| AI 基金经理 | `/api/fundmanager` | 30 | 情报/决策/工作流/执行/绩效 |
| 数据中心 | `/api/marketdata` | 6 | 融资融券/股东/解禁/大宗/分红/概念 |
| 风控系统 | `/api/riskcontrol` | 4 | 参数/黑名单/合规 |
| 大盘指数 | `/api/market` | 1 | 主要指数 |
| 持仓管理 | `/api/holdings` | 5 | CRUD + 汇总 |
| AI 对话 | `/api/ai` | 2 | 流式对话/股票分析 |
| 定时任务 | `/api/scheduler` | 4 | 任务管理 |

---

## 前端页面 (14 页)

| 路径 | 页面 | 说明 |
|------|------|------|
| `/` | 仪表盘 | 大盘指数 + 持仓概览 + 快捷入口 |
| `/market` | 行情中心 | A 股/美股/港股行情 + K 线图 |
| `/portfolio` | 持仓管理 | 持仓列表 + 实时盈亏 |
| `/analysis` | 金融分析 | 估值/盈利/偿债/成长/技术分析 |
| `/advanced` | 高级分析 | DCF/DDM/筹码/可转债/ETF |
| `/screener` | 条件选股 | 多因子筛选 + 预设策略 |
| `/backtest` | 策略回测 | 回测执行 + 权益曲线 + 参数优化 |
| `/papertrade` | 模拟交易 | 虚拟交易 + 排行榜 |
| `/alerts` | 条件预警 | 规则管理 + 预警历史 |
| `/fundflow` | 资金流向 | 北向资金 + 板块流向 |
| `/dragontiger` | 龙虎榜 | 每日榜单 + 营业部明细 |
| `/fundmanager` | AI 基金经理 | 情报/决策/工作流/执行/绩效 |
| `/marketdata` | 数据中心 | 融资融券/股东/解禁/大宗/分红/概念 |
| `/riskcontrol` | 风控系统 | 风控参数 + 黑名单 + 合规检查 |

---

## 打包与部署

项目提供两种打包方式：

**后端打包 (PyInstaller)：**

```bash
python build-backend.py
```

生成 `backend-dist/财智通后端.exe`，单文件可执行，内置 FastAPI 服务 + 前端静态文件。

**桌面应用打包 (Electron)：**

```bash
python build-desktop.py
```

生成 `dist-desktop/财智通.exe`，Electron 桌面应用，内嵌后端服务。

---

## 免责声明

本软件仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。

---

## License

MIT

---

<a id="english"></a>

# FinanceMaster - Intelligent Financial Analysis Platform

> [中文](#财智通--financemaster) | **English**

A professional desktop-grade financial data analysis platform that automatically collects listed company financial data, performs intelligent analysis based on rigorous financial principles, and features a built-in AI Fund Manager autopilot mode.

---

## Features

- **Full Market Coverage** — Real-time quotes for 5500+ A-shares, US stocks, and HK stocks
- **Financial Analysis** — 50+ indicators (PE/PB/ROE/ROA/DCF/DuPont/Altman Z-Score)
- **Technical Analysis** — 14 indicators: MA/EMA/MACD/RSI/KDJ/BOLL/OBV/CCI/DMI/SAR and more
- **Strategy Backtesting** — Built-in strategies (dual MA crossover, MACD, Bollinger Bands) with grid parameter optimization
- **Conditional Alerts** — 26 rule engine covering valuation, financials, technicals, capital flow, and divergence
- **AI Fund Manager** — Fully automated investment decisions with multi-dimensional scoring, position sizing, and stop-loss/take-profit
- **Paper Trading** — Virtual accounts across A-share, US, and HK markets with leaderboard
- **Data Visualization** — Professional candlestick charts, technical indicators, and capital flow charts (ECharts)

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.10+ / FastAPI / SQLAlchemy (async) / APScheduler |
| Frontend | Vue 3 / TypeScript / Element Plus / ECharts |
| Desktop | Electron |
| AI | DeepSeek (streaming chat + structured analysis) |
| Data Sources | Sina Finance (A-share/US/HK) / akshare / yfinance |

---

## Quick Start

### Option 1: Pre-built Executables (Recommended)

Run the packaged executables directly — no dependencies required:

- `启动财智通.bat` — One-click Windows launcher (starts both frontend and backend)
- `backend-dist/财智通后端.exe` — Standalone backend executable
- `dist-desktop/财智通.exe` — Desktop application (Electron packaged)

> Pre-built versions include all dependencies. Double-click to run. The backend will automatically open a browser to the frontend.

### Option 2: Run from Source

**Backend:**

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Backend runs at `http://localhost:8000`

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

Frontend runs at `http://localhost:5173`

**Desktop App (Optional):**

```bash
cd electron
npm install
npm run dev
```

---

## Project Structure

```
finance-master/
├── backend/                    # Python backend
│   ├── app/
│   │   ├── api/                # API routes (20+ modules)
│   │   ├── models/             # SQLAlchemy data models
│   │   ├── services/           # Business logic
│   │   │   ├── analysis/       # Analysis engine (valuation/profitability/solvency/growth/technical)
│   │   │   ├── scrapers/       # Data collectors (A-share/US/HK)
│   │   │   ├── alerts/         # Alert engine (rules/monitoring)
│   │   │   ├── backtest/       # Backtesting engine
│   │   │   ├── fund_manager/   # AI Fund Manager (intelligence/decisions/workflow/performance)
│   │   │   └── information/    # Information gathering (news/search)
│   │   ├── config.py           # Configuration
│   │   ├── database.py         # Database connection
│   │   └── utils/              # Utilities (financial math/data validation)
│   ├── tests/                  # Unit tests
│   └── requirements.txt
├── frontend/                   # Vue 3 frontend
│   └── src/
│       ├── api/                # API wrapper
│       ├── types/              # TypeScript type definitions
│       ├── composables/        # Composable functions (ECharts)
│       └── views/              # Page components (14 pages)
├── electron/                   # Electron desktop shell
│   ├── dist/                   # Build artifacts
│   └── main.js                 # Electron entry
├── backend-dist/               # Backend build artifacts (.exe)
├── dist-desktop/               # Desktop app build artifacts (.exe)
├── scripts/                    # Utility scripts (report generation/docs)
├── docs/                       # Documentation
├── data/                       # Data storage
├── build-backend.py            # Backend packaging script (PyInstaller)
├── build-desktop.py            # Desktop app packaging script
└── 启动财智通.bat              # Windows one-click launcher
```

---

## Feature Details

### 1. Market Quotes

| Feature | Description |
|---------|-------------|
| A-Share Quotes | 5512 stocks, 6 boards (SH/SZ main, ChiNext, STAR, BSE), 8 major indices |
| US Stock Quotes | Dow/Nasdaq/S&P 500 + individual stocks, Sina Finance data source |
| HK Stock Quotes | Hang Seng/HSCEI/HSTECH + individual stocks, Sina Finance data source |
| Candlestick Charts | Daily/Weekly K-lines with MA5/MA10/MA20 overlays + volume bars |
| Real-time Quotes | Sina API, latency < 1 second |

### 2. Financial Analysis Engine

**Valuation:** PE (TTM) / PB / PS / DCF two-stage discounted cash flow / DDM multi-stage dividend discount

**Profitability:** ROE (DuPont three-factor decomposition) / ROA / Gross margin / Net margin

**Solvency:** Altman Z-Score (bankruptcy prediction) / Debt-to-asset ratio / Current ratio / Quick ratio / Interest coverage

**Growth:** Revenue growth rate / Net profit growth rate / Free cash flow growth rate

### 3. Technical Analysis (14 Indicators)

| Indicator | Description |
|-----------|-------------|
| MA / EMA | Moving Average / Exponential Moving Average |
| MACD | Trend following, golden cross / death cross signals |
| RSI | Relative Strength Index, overbought / oversold |
| KDJ | Stochastic oscillator, short-term buy/sell signals |
| BOLL | Bollinger Bands, volatility + breakout signals |
| OBV | On-Balance Volume, price-volume analysis |
| BIAS | Deviation rate, price divergence from moving average |
| WR | Williams %R, overbought/oversold |
| CCI | Commodity Channel Index, trend strength |
| DMI | Directional Movement Index (+DI/-DI/ADX) |
| SAR | Parabolic Stop and Reverse |

### 4. Advanced Analysis Tools

- **DCF Two-Stage Valuation** — Free cash flow projection + terminal value + sensitivity matrix (WACC vs perpetual growth rate)
- **DDM Multi-Stage Dividend Discount** — Suitable for stable dividend-paying blue chips
- **Chip Distribution Analysis** — Profit ratio + resistance/support levels + cost concentration
- **Convertible Bond Analysis** — Conversion premium / YTM / conversion value / credit rating
- **ETF Fund Screening** — Index/Industry/Bond/Commodity/Overseas categories

### 5. Multi-Factor Stock Screener

7 preset strategy templates:

| Strategy | Criteria |
|----------|----------|
| Graham | PE < 15, PB < 1.5, Debt ratio < 50% |
| Buffett | ROE > 15%, Gross margin > 40%, Net margin > 10% |
| Growth | Revenue growth > 20%, Net profit growth > 25%, ROE > 12% |
| Cigar Butt | PB < 1, PE < 10 |
| High Quality | ROE > 20%, Gross margin > 50%, low debt |
| Momentum | 20-day gain > 10%, active turnover |
| Small Cap Value | Market cap < 5B, PE < 20, PB < 2 |

Supports custom factor combinations (AND logic), results exportable to CSV.

### 6. Strategy Backtesting Engine

- **Built-in Strategies** — Dual MA crossover / MACD golden cross / Bollinger breakout
- **Transaction Costs** — Commission 0.025% + slippage 0.1%
- **Performance Metrics** — Annualized return / Sharpe / Sortino / Max drawdown / Win rate / Profit factor / Calmar
- **Parameter Optimization** — Grid search, automated parameter combination testing
- **Visualization** — Equity curve / Monthly return heatmap / Trade log

### 7. Conditional Alert System (26 Rules)

| Category | Rules |
|----------|-------|
| Valuation Alerts | PE too high/low, PB below book value, ROE anomaly |
| Price Alerts | MA breakout, 52-week high/low, limit up/down, gap |
| Volume Alerts | Volume surge (>2x), volume shrink (<0.3x) |
| Technical Alerts | MACD golden/death cross, RSI overbought/oversold, KDJ signals |
| Capital Flow Alerts | Main capital net inflow/outflow > 100M |
| Divergence Alerts | MACD top/bottom divergence |
| Combined Alerts | Multi-condition AND/OR logic |

Notification methods: Browser notifications / Email / WeChat Webhook (extensible)

### 8. AI Fund Manager Autopilot

**Market Intelligence System:** Full market anomaly scanning / Sector rotation monitoring / News sentiment analysis / Macro economic tracking (CPI/PMI/GDP) / International market correlation

**Investment Decision Engine:** Multi-dimensional scoring (Fundamentals 40% + Technicals 30% + News 20% + Macro 10%) / Stock pool management / Position sizing (Kelly criterion / Risk parity) / Stop-loss & take-profit strategies

**Daily Automated Workflow (9 scheduled tasks):**

| Time | Task |
|------|------|
| 08:00 | Pre-market briefing: overnight US stocks, futures, FX, major news |
| 09:15 | Call auction analysis: anomalies, opening forecast |
| 09:30 | Opening monitor: limit up/down, large gaps |
| 10:00 | Morning summary: capital flow, sector rotation |
| 11:30 | Midday analysis: morning recap + afternoon outlook |
| 15:00 | Closing analysis: daily performance, P&L |
| 16:00 | Dragon Tiger list + capital flow analysis |
| 18:00 | Announcement digest: portfolio company announcements |
| 20:00 | Evening report: trading journal + next-day strategy |

**Execution Modes:**
- **Advisory Only** — AI generates reports and suggestions, all actions require human confirmation
- **Semi-Automatic** — AI adjusts positions within preset risk parameters, exceeds threshold requires confirmation
- **Fully Automatic** — AI makes all decisions independently (requires max drawdown and position limits)

### 9. Risk Control System

- Position limits / Single stock limits / Sector concentration limits
- Intraday circuit breaker / Drawdown limits
- Blacklist management
- Trade compliance checks (5 rule verification)

### 10. Data Center

| Data | Source | Description |
|------|--------|-------------|
| Margin Trading | akshare | Market-wide balances / individual stock details |
| Shareholder Count | akshare | Chip concentration trends |
| Lock-up Expiry | akshare | Market cap sorted expiry calendar |
| Block Trades | akshare | Premium/discount rate / broker details |
| Dividends | akshare | Dividend yield / bonus share ratio |
| Concept Boards | akshare | Board rankings + constituent stocks |

### 11. Capital Flow

- Northbound capital (Shanghai/Shenzhen Connect daily net inflow)
- Sector capital flow ranking
- Individual stock capital flow (main force / super large / large / medium / small orders)
- Visualization: Northbound bar chart + Sector pie chart

### 12. Dragon Tiger List

- Daily Dragon Tiger list data
- Institutional / hot money / broker buy/sell statistics
- Listing reasons + Net buy TOP 10
- Individual stock broker detail query

### 13. Paper Trading

- Virtual accounts: create / delete / multi-account management
- Market buy/sell + commission + slippage
- Position management: real-time prices + floating P&L + average cost
- Performance stats: total P&L / return rate / win rate
- Leaderboard: total return / win rate / trade count ranking

### 14. Performance Evaluation System

- **Brinson Attribution Analysis** — Allocation effect + Selection effect + Interaction effect
- **Benchmark Comparison** — CSI 300 / CSI 500 / ChiNext Index
- **Risk Metrics** — Sharpe / Sortino / Calmar / Max Drawdown / VaR / CVaR
- **Return Metrics** — Win rate / Profit factor / Information ratio / Treynor ratio
- **Report Periods** — Daily / Weekly / Monthly / Quarterly / Yearly

---

## API Endpoints Overview

| Module | Path Prefix | Endpoints | Description |
|--------|-------------|-----------|-------------|
| Companies | `/api/companies` | 6 | Company info / real-time quotes / financials / K-line history |
| Analysis | `/api/analysis` | 8 | Valuation / profitability / solvency / growth / technical / comprehensive / Z-Score / DuPont |
| Advanced | `/api/advanced` | 6 | DCF / DDM / Chips / Convertible bonds / ETF / Report |
| Alerts | `/api/alerts` | 5 | Rules / check / history / stats / clear |
| Backtest | `/api/backtest` | 4 | Strategy list / execute / optimize / history |
| Paper Trade | `/api/papertrade` | 8 | Account / buy / sell / positions / records / leaderboard |
| Screener | `/api/screener` | 3 | Factors / strategies / execute |
| Fund Flow | `/api/fundflow` | 3 | Northbound / sector / individual |
| Dragon Tiger | `/api/dragontiger` | 3 | Daily / individual / broker |
| AI Fund Mgr | `/api/fundmanager` | 30 | Intelligence / decisions / workflow / execution / performance |
| Data Center | `/api/marketdata` | 6 | Margin / shareholders / lockup / block / dividends / concepts |
| Risk Control | `/api/riskcontrol` | 4 | Parameters / blacklist / compliance |
| Market Index | `/api/market` | 1 | Major indices |
| Holdings | `/api/holdings` | 5 | CRUD + summary |
| AI Chat | `/api/ai` | 2 | Streaming chat / stock analysis |
| Scheduler | `/api/scheduler` | 4 | Task management |

---

## Frontend Pages (14 Pages)

| Route | Page | Description |
|-------|------|-------------|
| `/` | Dashboard | Market indices + portfolio overview + quick actions |
| `/market` | Market Center | A-share / US / HK quotes + candlestick charts |
| `/portfolio` | Holdings | Position list + real-time P&L |
| `/analysis` | Financial Analysis | Valuation / profitability / solvency / growth / technical |
| `/advanced` | Advanced Analysis | DCF / DDM / Chips / Convertible bonds / ETF |
| `/screener` | Stock Screener | Multi-factor screening + preset strategies |
| `/backtest` | Backtesting | Backtest execution + equity curve + parameter optimization |
| `/papertrade` | Paper Trading | Virtual trading + leaderboard |
| `/alerts` | Alerts | Rule management + alert history |
| `/fundflow` | Capital Flow | Northbound capital + sector flow |
| `/dragontiger` | Dragon Tiger | Daily list + broker details |
| `/fundmanager` | AI Fund Manager | Intelligence / decisions / workflow / execution / performance |
| `/marketdata` | Data Center | Margin / shareholders / lockup / block trades / dividends / concepts |
| `/riskcontrol` | Risk Control | Risk parameters + blacklist + compliance |

---

## Packaging & Deployment

The project provides two packaging methods:

**Backend Packaging (PyInstaller):**

```bash
python build-backend.py
```

Generates `backend-dist/财智通后端.exe` — single-file executable with embedded FastAPI server + frontend static files.

**Desktop App Packaging (Electron):**

```bash
python build-desktop.py
```

Generates `dist-desktop/财智通.exe` — Electron desktop application with embedded backend.

---

## Disclaimer

This software is for educational and research purposes only and does not constitute investment advice. Investing involves risk. Please invest cautiously.

---

## License

MIT
