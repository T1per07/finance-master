# 财智通 API 文档

## 基础信息
- Base URL: http://localhost:8000
- 数据格式: JSON

---

## 公司信息 API

### 获取支持的市场
```
GET /api/companies/markets
```

响应:
```json
{
  "markets": [
    {"code": "A", "name": "A股", "description": "中国A股市场"},
    {"code": "US", "name": "美股", "description": "美国股票市场"},
    {"code": "HK", "name": "港股", "description": "香港股票市场"}
  ]
}
```

### 获取公司信息
```
GET /api/companies/{market}/{code}
```

参数:
- market: 市场代码 (A/US/HK)
- code: 股票代码

响应:
```json
{
  "code": "600519",
  "name": "贵州茅台",
  "market": "A",
  "industry": "白酒",
  "list_date": "2001-01-18"
}
```

### 获取实时行情
```
GET /api/companies/{market}/{code}/price
```

响应:
```json
{
  "code": "600519",
  "name": "贵州茅台",
  "price": 1800.00,
  "change": 2.5,
  "volume": 15000000
}
```

### 获取财务数据
```
GET /api/companies/{market}/{code}/financial
```

响应:
```json
{
  "code": "600519",
  "report_date": "2024-09-30",
  "revenue": 1000000,
  "net_income": 500000,
  "total_assets": 2000000,
  "total_liabilities": 800000,
  "eps": 30.0,
  "roe": 25.5,
  "gross_margin": 90.0,
  "debt_ratio": 40.0
}
```

### 获取历史行情
```
GET /api/companies/{market}/{code}/history?period=daily&days=365
```

参数:
- period: 周期 (daily/weekly/monthly)
- days: 天数（A股/港股），美股使用 period 参数

响应:
```json
{
  "code": "600519",
  "market": "A",
  "data": [
    {"date": "2024-01-02", "open": 1800, "high": 1820, "low": 1790, "close": 1810, "volume": 15000000}
  ]
}
```

### 获取股票列表
```
GET /api/companies/{market}/list?limit=50
```

响应:
```json
{
  "market": "A",
  "count": 50,
  "data": [
    {"code": "600519", "name": "贵州茅台", "price": 1800, "change": 2.5}
  ]
}
```

---

## 分析 API

### 估值分析
```
POST /api/analysis/valuation
```

请求体:
```json
{
  "price": 100,
  "eps": 5,
  "bvps": 20,
  "market_cap": 50000,
  "net_income": 1000,
  "avg_equity": 5000,
  "avg_total_assets": 20000,
  "revenue": 10000,
  "cost_of_goods": 6000,
  "total_liabilities": 12000,
  "total_assets": 20000,
  "current_assets": 8000,
  "current_liabilities": 5000
}
```

响应:
```json
{
  "pe": 20, "pb": 5, "ps": 5, "roe": 0.2, "roa": 0.05,
  "gross_margin": 0.4, "net_margin": 0.1,
  "debt_ratio": 0.6, "current_ratio": 1.6, "risk_score": 35
}
```

### 盈利能力分析
```
POST /api/analysis/profitability
```

响应:
```json
{
  "roe": 0.2, "roa": 0.05, "gross_margin": 0.4, "net_margin": 0.1,
  "dupont": {"roe": 0.2, "net_profit_margin": 0.1, "asset_turnover": 0.5, "equity_multiplier": 4},
  "profitability_level": "good"
}
```

### 偿债能力分析
```
POST /api/analysis/solvency
```

响应:
```json
{
  "debt_ratio": 0.6, "current_ratio": 1.6, "quick_ratio": 1.2, "interest_coverage": 5.0,
  "solvency_level": "good"
}
```

### 成长性分析
```
POST /api/analysis/growth
```

请求体:
```json
{
  "current_revenue": 12000, "previous_revenue": 10000,
  "current_net_income": 1200, "previous_net_income": 1000,
  "revenue_list": [8000, 9000, 10000, 12000],
  "net_income_list": [600, 800, 1000, 1200]
}
```

响应:
```json
{
  "revenue_growth": 0.2, "net_income_growth": 0.2,
  "revenue_cagr": 0.14, "net_income_cagr": 0.26,
  "growth_level": "moderate_growth"
}
```

### 技术分析
```
POST /api/analysis/technical
```

请求体:
```json
{
  "prices": [10, 11, 12, 13, 14, 15, 14, 13, 12, 11, 10, 11, 12, 13, 14],
  "highs": [11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11, 12, 13, 14, 15],
  "lows": [9, 10, 11, 12, 13, 14, 13, 12, 11, 10, 9, 10, 11, 12, 13]
}
```

响应:
```json
{
  "ma5": [12.6, 13.4, ...],
  "ma10": [...],
  "ma20": [...],
  "macd": {"macd": [...], "signal": [...], "histogram": [...]},
  "rsi": [45, 50, ...],
  "signal": {
    "overall": "bullish",
    "signals": [{"type": "ma_cross", "direction": "bullish", "desc": "5日均线上穿20日均线"}],
    "bullish_count": 2,
    "bearish_count": 1
  }
}
```

### 综合分析（推荐）
```
POST /api/analysis/comprehensive
```

一次返回所有分析结果，请求体包含所有财务数据和技术数据。

响应:
```json
{
  "valuation": { "pe": 20, "pb": 5, "risk_score": 35, ... },
  "profitability": { "roe": 0.2, "profitability_level": "good", ... },
  "solvency": { "debt_ratio": 0.6, "solvency_level": "good", ... },
  "growth": { "revenue_growth": 0.2, "growth_level": "moderate_growth", ... },
  "z_score": { "z_score": 3.5, "zone": "safe" },
  "technical": { "macd": {...}, "rsi": [...], "signal": {...} },
  "alerts": [{"type": "pe_too_high", "level": "warning", "message": "市盈率过高"}]
}
```

### Altman Z-Score
```
POST /api/analysis/zscore
```

响应:
```json
{"z_score": 3.5, "zone": "safe", "x1": 0.25, "x2": 0.15, "x3": 0.1, "x4": 4.0, "x5": 0.5}
```

### 杜邦分析
```
POST /api/analysis/dupont
```

响应:
```json
{"roe": 0.2, "net_profit_margin": 0.1, "asset_turnover": 0.5, "equity_multiplier": 4}
```

---

## 预警 API

### 获取预警规则
```
GET /api/alerts/rules
```

响应:
```json
{
  "rules": [
    {"name": "pe_too_high", "level": "warning", "message": "市盈率过高，存在估值泡沫风险", "threshold": 50},
    {"name": "pe_negative", "level": "danger", "message": "公司处于亏损状态", "threshold": 0},
    {"name": "high_debt_ratio", "level": "warning", "message": "资产负债率过高", "threshold": 0.7},
    {"name": "low_current_ratio", "level": "danger", "message": "流动比率不足", "threshold": 1},
    {"name": "rsi_overbought", "level": "warning", "message": "RSI超买", "threshold": 70},
    {"name": "rsi_oversold", "level": "info", "message": "RSI超卖", "threshold": 30}
  ]
}
```

### 检查预警
```
POST /api/alerts/check
```

请求体:
```json
{"pe": 60, "debt_ratio": 0.8, "current_ratio": 0.9}
```

响应:
```json
{
  "alerts": [
    {"type": "pe_too_high", "level": "warning", "message": "市盈率过高"},
    {"type": "high_debt_ratio", "level": "warning", "message": "负债率过高"}
  ],
  "count": 2
}
```

### 获取预警历史
```
GET /api/alerts/history?company_code=600519&limit=100
```

响应:
```json
{
  "history": [
    {"type": "pe_too_high", "level": "warning", "message": "市盈率过高", "company_code": "600519", "time": "2024-01-15T10:30:00"}
  ],
  "count": 1
}
```

### 获取预警统计
```
GET /api/alerts/stats
```

响应:
```json
{"total": 10, "by_level": {"warning": 7, "danger": 3}}
```

### 清空预警历史
```
DELETE /api/alerts/history
```

响应:
```json
{"message": "预警历史已清空"}
```

---

## AI 分析 API

### 获取AI服务状态
```
GET /api/ai/status
```

响应:
```json
{
  "available": false,
  "model": "deepseek-chat",
  "provider": "DeepSeek"
}
```

### 配置AI服务
```
POST /api/ai/config
```

请求体:
```json
{"api_key": "sk-xxxxxxxxxxxxxxxx"}
```

响应:
```json
{"status": "ok", "message": "AI服务配置成功"}
```

### AI对话
```
POST /api/ai/chat
```

请求体:
```json
{
  "message": "请分析一下当前A股市场的整体估值水平",
  "history": [
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！我是财智通AI助手，有什么可以帮助您的？"}
  ]
}
```

响应:
```json
{
  "response": "当前A股市场整体估值处于历史中位数水平...",
  "model": "deepseek-chat"
}
```

### AI流式对话
```
POST /api/ai/chat/stream
```

请求体同 `/api/ai/chat`，返回 SSE 流式响应。

### AI股票综合分析
```
POST /api/ai/analyze
```

请求体:
```json
{
  "stock_name": "贵州茅台",
  "stock_code": "600519",
  "market": "A",
  "financial_data": {
    "pe": 25.5,
    "roe": 0.30,
    "revenue": 150000000000,
    "net_income": 74000000000
  },
  "analysis_results": {
    "valuation": {"pe": 25.5, "risk_score": 30},
    "z_score": {"z_score": 4.2, "zone": "safe"}
  }
}
```

响应:
```json
{
  "stock_name": "贵州茅台",
  "stock_code": "600519",
  "market": "A",
  "summary": "贵州茅台基本面优秀，估值合理偏低...",
  "valuation_analysis": "当前PE 25.5倍处于历史中位...",
  "profitability_analysis": "ROE 30%表现优异...",
  "risk_analysis": "Z-Score 4.2处于安全区域...",
  "technical_analysis": "MACD出现金叉信号...",
  "strength_score": 8,
  "recommendations": ["中长期持有", "逢低加仓", "关注消费复苏"],
  "risk_warnings": ["政策调控风险", "消费增速放缓"]
}
```

### AI投资组合报告
```
POST /api/ai/report
```

请求体:
```json
{
  "portfolio": [
    {"code": "600519", "name": "贵州茅台", "weight": 0.3, "return": 0.15},
    {"code": "000858", "name": "五粮液", "weight": 0.2, "return": 0.10}
  ],
  "period": "weekly"
}
```

响应:
```json
{
  "title": "投资组合周度分析报告",
  "summary": "本周组合整体表现稳健...",
  "portfolio_analysis": [
    {"stock": "贵州茅台", "analysis": "估值合理，基本面稳定", "action": "持有"}
  ],
  "market_outlook": "短期市场波动加剧...",
  "suggestions": ["建议调整白酒板块权重至25%"],
  "risk_assessment": "整体风险评估中等"
}
```
