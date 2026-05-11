"""预警API路由 — 升级版"""
from fastapi import APIRouter, Query
from typing import List, Optional
from app.services.alerts.monitor import monitor
from app.services.alerts.rules import AlertRules, NotificationService

router = APIRouter()
rules_engine = AlertRules()
notifier = NotificationService()


@router.get("/rules")
async def get_alert_rules():
    """获取预警规则列表（全部20+条）"""
    return {"rules": rules_engine.get_rules(), "count": len(rules_engine.get_rules())}


@router.post("/check")
async def check_alerts(data: dict):
    """检查预警 — 根据财务+技术+行情数据触发预警"""
    company_code = data.get("code", "manual_check")
    alerts = monitor.check(company_code, data)
    return {"alerts": alerts, "count": len(alerts)}


@router.post("/check-composite")
async def check_composite_alerts(data: dict):
    """
    多条件组合预警
    示例: {"data": {"pe": 12, "roe": 18}, "conditions": [{"field":"pe","operator":"lt","value":15}, {"field":"roe","operator":"gt","value":15,"logic":"AND"}]}
    """
    conditions = data.get("conditions", [])
    stock_data = data.get("data", {})
    alerts = rules_engine.check_composite(stock_data, conditions)
    return {"alerts": alerts, "count": len(alerts)}


@router.post("/notify")
async def send_notification(data: dict):
    """推送预警通知（多渠道）"""
    alert = data.get("alert", {})
    channels = data.get("channels", ["browser"])
    results = await notifier.send_notification(alert, channels)
    return {"results": results}


@router.post("/notify/config")
async def configure_notification(data: dict):
    """配置通知渠道"""
    if "email" in data:
        email_cfg = data["email"]
        notifier.configure_email(
            email_cfg.get("host", ""),
            email_cfg.get("port", 465),
            email_cfg.get("user", ""),
            email_cfg.get("password", "")
        )
    if "wechat_webhook" in data:
        notifier.configure_wechat(data["wechat_webhook"])
    return {"message": "通知配置已更新"}


@router.get("/history")
async def get_alert_history(
    company_code: str = Query(default=None, description="公司代码筛选"),
    limit: int = Query(default=100, le=1000)
):
    """获取预警历史"""
    history = monitor.get_history(company_code, limit)
    return {"history": history, "count": len(history)}


@router.get("/stats")
async def get_alert_stats():
    """获取预警统计"""
    return monitor.get_stats()


@router.delete("/history")
async def clear_alert_history():
    """清空预警历史"""
    monitor.clear_history()
    return {"message": "预警历史已清空"}
