"""定时任务API路由"""
from fastapi import APIRouter, Query
from app.services.scheduler import scheduler

router = APIRouter()


@router.get("/status")
async def get_scheduler_status():
    """获取调度器状态"""
    return scheduler.get_status()


@router.post("/start")
async def start_scheduler():
    """启动调度器"""
    scheduler.start()
    return {"message": "调度器已启动", "status": scheduler.get_status()}


@router.post("/stop")
async def stop_scheduler():
    """停止调度器"""
    scheduler.stop()
    return {"message": "调度器已停止"}


@router.get("/watched")
async def get_watched_stocks():
    """获取监控股票列表"""
    return {"stocks": scheduler.get_watched_stocks()}


@router.post("/watch")
async def add_watched_stock(data: dict):
    """添加监控股票"""
    code = data.get("code")
    market = data.get("market", "A")
    name = data.get("name", "")
    if not code:
        return {"error": "股票代码不能为空"}
    scheduler.add_watched_stock(code, market, name)
    return {"message": f"已添加监控: {code}", "stocks": scheduler.get_watched_stocks()}


@router.delete("/watch/{code}")
async def remove_watched_stock(code: str):
    """移除监控股票"""
    scheduler.remove_watched_stock(code)
    return {"message": f"已移除监控: {code}", "stocks": scheduler.get_watched_stocks()}


@router.get("/log")
async def get_task_log(limit: int = Query(default=50, le=200)):
    """获取任务执行日志"""
    return {"log": scheduler.get_task_log(limit)}
