# CLAUDE.md - 财智通 CaiZhiTong 智能金融分析平台

## 项目概览
财智通是企业级A股智能金融分析SaaS平台，集成DeepSeek AI大模型。

## 技术栈
- **后端**: Python/FastAPI (port 8000), SQLAlchemy+SQLite, akshare数据, DeepSeek API
- **前端**: Vue3+TypeScript+Element Plus+ECharts, Vite dev server (port 5178)
- **数据**: akshare (腾讯数据源 stock_zh_a_spot), 新浪财经API (指数行情)

## 启动/停止命令
```bash
# 后端
cd E:/finance-master/backend && python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
# 前端
cd E:/finance-master/frontend && npx vite --host 0.0.0.0 --port 5178 &
# 停止
taskkill /F /IM python.exe  # 后端
taskkill /F /IM node.exe     # 前端
```

## 关键路径
- 后端入口: `E:/finance-master/backend/app/main.py`
- API路由: `E:/finance-master/backend/app/api/` (market.py, holdings.py, ai.py, companies.py, analysis.py, alerts.py, scheduler.py)
- 数据采集: `E:/finance-master/backend/app/services/scrapers/` (a_share.py, us_stock.py, hk_stock.py)
- AI服务: `E:/finance-master/backend/app/services/ai/__init__.py`
- 前端页面: `E:/finance-master/frontend/src/views/`
- 前端API: `E:/finance-master/frontend/src/api/index.ts`
- 全局样式: `E:/finance-master/frontend/src/App.vue` (CSS变量 + Element Plus覆盖)

## 数据库
- SQLite: `E:/finance-master/backend/data/finance.db`
- 模型: `E:/finance-master/backend/app/models/` (Holding, Company, FinancialStatement, Alert)

## 关键约束
- **不要用 stock_zh_a_spot_em()** (东方财富API不可用)，用 stock_zh_a_spot() 或新浪API
- 股票列表有5分钟缓存 (_get_cached_stocks)，启动时预加载
- AI需要DeepSeek API Key，运行时内存存储，重启后需重新配置
- 爬虫内部 _fetch() 必须是同步函数(非async)，因为通过 asyncio.to_thread 调用
- 红涨(#ef4444)绿跌(#22c55e)，A股习惯
- 主色调深蓝#1e3a5f，毛玻璃效果 backdrop-filter: blur()

## 自动运行模式
本会话配置为全自动模式，无需人工批准。遇到异常自动处理，保持流程不断。
