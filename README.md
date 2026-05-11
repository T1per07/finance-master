# 财智通 - 智能金融数据分析软件

## 项目简介
财智通是一款专业的桌面级金融数据分析软件，通过连接各大金融数据平台，自动采集上市公司财务数据，基于严格的金融学原理进行智能分析。

## 功能特性
- **数据采集**: 支持A股、美股、港股三大市场（akshare / yfinance）
- **金融分析**: PE/PB/ROE/ROA等50+指标，杜邦分析、Altman Z-Score破产预测
- **技术分析**: MA/EMA/MACD/RSI/KDJ，自动生成交易信号
- **风险预警**: 8条内置规则，估值/财务/技术面全覆盖
- **可视化**: 专业K线图、成交量图、MACD/RSI技术指标图（ECharts）

## 技术栈
- **后端**: Python + FastAPI + SQLAlchemy（异步）
- **前端**: Vue 3 + TypeScript + Element Plus + ECharts
- **桌面**: Electron
- **数据源**: akshare（A股/港股）、yfinance（美股）

## 快速开始

### 后端
```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 前端
```bash
cd frontend
npm install
npm run dev
```

### 桌面应用（可选）
```bash
cd electron
npm install
npm run dev
```

访问 http://localhost:5173

## 项目结构
```
finance-master/
├── backend/                # Python后端
│   ├── app/
│   │   ├── api/            # API路由（companies/analysis/alerts）
│   │   ├── models/         # 数据模型（Company/FinancialStatement/Alert）
│   │   ├── services/       # 业务服务
│   │   │   ├── analysis/   # 分析服务（估值/盈利/偿债/成长/技术）
│   │   │   ├── alerts/     # 预警服务（规则引擎/监控）
│   │   │   └── scrapers/   # 数据采集（A股/美股/港股）
│   │   └── utils/          # 工具（金融计算/数据校验）
│   └── tests/              # 单元测试
├── frontend/               # Vue前端
│   └── src/
│       ├── api/            # API封装
│       ├── types/          # TypeScript类型
│       └── views/          # 页面（Dashboard/Analysis/Alerts）
├── electron/               # Electron桌面壳
├── data/                   # 数据存储
└── docs/                   # 文档
```

## API端点

### 公司信息
- `GET /api/companies/markets` - 支持的市场
- `GET /api/companies/{market}/{code}` - 公司信息
- `GET /api/companies/{market}/{code}/price` - 实时行情
- `GET /api/companies/{market}/{code}/financial` - 财务数据
- `GET /api/companies/{market}/{code}/history` - 历史行情
- `GET /api/companies/{market}/list` - 股票列表

### 分析
- `POST /api/analysis/valuation` - 估值分析
- `POST /api/analysis/profitability` - 盈利能力分析
- `POST /api/analysis/solvency` - 偿债能力分析
- `POST /api/analysis/growth` - 成长性分析
- `POST /api/analysis/technical` - 技术分析
- `POST /api/analysis/comprehensive` - 综合分析（一次返回全部）
- `POST /api/analysis/zscore` - Altman Z-Score
- `POST /api/analysis/dupont` - 杜邦分析

### 预警
- `GET /api/alerts/rules` - 预警规则列表
- `POST /api/alerts/check` - 检查预警
- `GET /api/alerts/history` - 预警历史
- `GET /api/alerts/stats` - 预警统计
- `DELETE /api/alerts/history` - 清空历史

## 免责声明
本软件仅供学习和研究使用，不构成任何投资建议。投资有风险，入市需谨慎。
