"""
财智通 - 智能金融数据分析软件
FastAPI 后端入口
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from app.database import init_db
from app.api import companies, analysis, alerts, scheduler, ai, market, holdings, fundflow, dragontiger, screener, backtest, papertrade, fundmanager, marketdata, riskcontrol, advanced, quant
from app.services.scheduler import scheduler as task_scheduler
import asyncio
import logging
import os
import sys
import traceback

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s"
)
logger = logging.getLogger(__name__)

# 全局异常捕获：确保未处理异常被记录而非静默崩溃
def _setup_exception_handler():
    """设置 asyncio 事件循环的全局异常处理器"""
    try:
        loop = asyncio.get_running_loop()
        def _handler(loop, context):
            exception = context.get('exception')
            msg = context.get('message', '')
            if exception:
                logger.critical(f"asyncio 未处理异常: {exception}")
                logger.critical(traceback.format_exc())
            else:
                logger.critical(f"asyncio 异常: {msg}")
        loop.set_exception_handler(_handler)
    except RuntimeError:
        pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    _setup_exception_handler()
    await init_db()
    task_scheduler.start()
    logger.info("财智通后端服务已启动")
    # 后台预加载股票缓存（不阻塞启动）
    asyncio.create_task(_preload_cache())
    yield
    task_scheduler.stop()
    logger.info("财智通后端服务已停止")


async def _preload_cache():
    """后台预加载股票列表缓存"""
    try:
        from app.api.market import _get_cached_stocks
        stocks = await _get_cached_stocks()
        if isinstance(stocks, list):
            logger.info(f"预加载股票列表缓存: {len(stocks)} 只")
    except Exception as e:
        logger.warning(f"预加载股票列表失败（不影响正常使用）: {e}")


app = FastAPI(
    title="财智通 API",
    description="智能金融数据分析软件后端接口",
    version="1.3.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(companies.router, prefix="/api/companies", tags=["公司信息"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["分析"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["预警"])
app.include_router(scheduler.router, prefix="/api/scheduler", tags=["定时任务"])
app.include_router(ai.router, prefix="/api/ai", tags=["AI分析"])
app.include_router(market.router, prefix="/api/market", tags=["行情市场"])
app.include_router(holdings.router, prefix="/api/holdings", tags=["持仓管理"])
app.include_router(fundflow.router, prefix="/api/fundflow", tags=["资金流向"])
app.include_router(dragontiger.router, prefix="/api/dragontiger", tags=["龙虎榜"])
app.include_router(screener.router, prefix="/api/screener", tags=["选股器"])
app.include_router(backtest.router, prefix="/api/backtest", tags=["策略回测"])
app.include_router(papertrade.router, prefix="/api/papertrade", tags=["模拟交易"])
app.include_router(fundmanager.router, prefix="/api/fundmanager", tags=["AI基金经理"])
app.include_router(marketdata.router, prefix="/api/marketdata", tags=["扩展数据"])
app.include_router(riskcontrol.router, prefix="/api/riskcontrol", tags=["风控系统"])
app.include_router(advanced.router, prefix="/api/advanced", tags=["高级分析"])
app.include_router(quant.router, prefix="/api/quant", tags=["量化交易"])

# 生产模式：挂载前端静态文件
# PyInstaller 下 frontend/dist 被 --add-data 放在 _MEIPASS/frontend/dist
if getattr(sys, 'frozen', False):
    STATIC_DIR = os.path.join(sys._MEIPASS, 'frontend', 'dist')
else:
    STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "frontend", "dist")
if os.path.isdir(STATIC_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")
    # favicon 和静态资源
    @app.get("/favicon.ico")
    async def favicon():
        from fastapi.responses import FileResponse
        favicon_path = os.path.join(STATIC_DIR, "favicon.ico")
        if os.path.isfile(favicon_path):
            return FileResponse(favicon_path)
        from fastapi.responses import Response
        return Response(status_code=204)

    # SPA fallback — 所有非API路由返回 index.html
    from fastapi.responses import FileResponse
    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        file_path = os.path.join(STATIC_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))

    logger.info(f"静态文件服务已启用: {STATIC_DIR}")


@app.get("/api")
async def root():
    return {"message": "财智通 API v1.3.0", "status": "running"}


@app.get("/health")
async def health_check():
    return {"status": "healthy", "scheduler": task_scheduler.get_status()}
