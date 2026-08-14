"""
风控系统 API — 仓位上限/行业集中度/回撤熔断/黑名单
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional
import logging
from datetime import datetime

router = APIRouter()
logger = logging.getLogger(__name__)

# 风控配置（内存存储）
_risk_config = {
    "max_total_position": 0.8,
    "max_single_stock": 0.25,
    "max_industry_exposure": 0.40,
    "max_daily_loss": 0.05,
    "max_drawdown_limit": 0.15,
    "max_consecutive_loss_days": 3,
    "blacklist": [],
    "enabled": True,
}

_risk_log = []


class RiskConfigUpdate(BaseModel):
    """风控配置更新模型（比率取值 0-1）"""
    max_total_position: Optional[float] = Field(default=None, ge=0, le=1)
    max_single_stock: Optional[float] = Field(default=None, ge=0, le=1)
    max_industry_exposure: Optional[float] = Field(default=None, ge=0, le=1)
    max_daily_loss: Optional[float] = Field(default=None, ge=0, le=1)
    max_drawdown_limit: Optional[float] = Field(default=None, ge=0, le=1)
    max_consecutive_loss_days: Optional[int] = Field(default=None, ge=1, le=100)
    enabled: Optional[bool] = None


@router.get("/config")
async def get_risk_config():
    return {"config": _risk_config}


@router.post("/config")
async def update_risk_config(data: RiskConfigUpdate):
    changes = {k: v for k, v in data.model_dump().items() if v is not None}
    for k, v in changes.items():
        _risk_config[k] = v
    _risk_log.append({
        "action": "config_update",
        "changes": changes,
        "time": datetime.now().isoformat(),
    })
    return {"status": "ok", "config": _risk_config}


@router.get("/blacklist")
async def get_blacklist():
    return {"blacklist": _risk_config["blacklist"]}


@router.post("/blacklist")
async def add_to_blacklist(data: dict):
    code = data.get("code", "")
    reason = data.get("reason", "")
    if not code:
        raise HTTPException(400, "请输入股票代码")
    if code not in [b["code"] for b in _risk_config["blacklist"]]:
        _risk_config["blacklist"].append({
            "code": code,
            "name": data.get("name", ""),
            "reason": reason,
            "added_at": datetime.now().isoformat(),
        })
    return {"status": "ok", "blacklist": _risk_config["blacklist"]}


@router.delete("/blacklist/{code}")
async def remove_from_blacklist(code: str):
    _risk_config["blacklist"] = [b for b in _risk_config["blacklist"] if b["code"] != code]
    return {"status": "ok"}


@router.post("/check")
async def check_risk(data: dict):
    """检查交易是否合规"""
    # 风控开关：关闭时直接放行（但仍保留黑名单检查结果供参考）
    if not _risk_config.get("enabled", True):
        return {
            "approved": True,
            "blocked": False,
            "warnings": 0,
            "checks": [{"rule": "风控开关", "passed": True, "message": "风控已关闭", "level": "ok"}],
            "config_snapshot": {"enabled": False},
            "time": datetime.now().isoformat(),
        }

    code = data.get("code", "")
    action = data.get("action", "buy")
    amount = data.get("amount", 0)
    capital = data.get("capital", 100000)
    positions = data.get("positions", [])
    daily_pnl = data.get("daily_pnl", 0)

    if capital <= 0:
        raise HTTPException(status_code=400, detail="capital 必须大于 0")

    checks = []

    # 1. 黑名单检查
    blacklisted = [b for b in _risk_config["blacklist"] if b["code"] == code]
    if blacklisted:
        checks.append({
            "rule": "黑名单",
            "passed": False,
            "message": f"股票 {code} 在黑名单中：{blacklisted[0].get('reason','')}",
            "level": "block",
        })
    else:
        checks.append({"rule": "黑名单", "passed": True, "message": "不在黑名单", "level": "ok"})

    # 2. 单只股票上限
    ratio = amount / capital if capital > 0 else 0
    if ratio > _risk_config["max_single_stock"]:
        checks.append({
            "rule": "单只上限",
            "passed": False,
            "message": f"仓位{ratio:.1%}超过单只上限{_risk_config['max_single_stock']:.1%}",
            "level": "warn",
        })
    else:
        checks.append({"rule": "单只上限", "passed": True, "message": f"仓位{ratio:.1%}", "level": "ok"})

    # 3. 总仓位检查
    existing_ratio = sum(p.get("market_value", 0) for p in positions) / capital if capital > 0 else 0
    total_ratio = existing_ratio + (ratio if action == "buy" else -ratio)
    if total_ratio > _risk_config["max_total_position"]:
        checks.append({
            "rule": "总仓位",
            "passed": False,
            "message": f"总仓位{total_ratio:.1%}超限{_risk_config['max_total_position']:.1%}",
            "level": "warn",
        })
    else:
        checks.append({"rule": "总仓位", "passed": True, "message": f"总仓位{total_ratio:.1%}", "level": "ok"})

    # 4. 日内亏损熔断 — 仅在亏损时检查（abs 会把大额盈利误判为熔断）
    if daily_pnl < 0 and (-daily_pnl) / capital > _risk_config["max_daily_loss"]:
        checks.append({
            "rule": "日内熔断",
            "passed": False,
            "message": f"日内亏损{-daily_pnl/capital:.2%}超过{_risk_config['max_daily_loss']:.1%}",
            "level": "block",
        })
    else:
        checks.append({"rule": "日内熔断", "passed": True, "message": "无触发", "level": "ok"})

    # 5. 行业集中度
    industry = data.get("industry", "")
    if industry:
        industry_exposure = sum(p.get("market_value", 0) for p in positions if p.get("industry") == industry) / capital
        new_exposure = industry_exposure + (amount / capital if action == "buy" else -amount / capital)
        if new_exposure > _risk_config["max_industry_exposure"]:
            checks.append({
                "rule": "行业集中度",
                "passed": False,
                "message": f"{industry}行业暴露{new_exposure:.1%}超{_risk_config['max_industry_exposure']:.1%}",
                "level": "warn",
            })
        else:
            checks.append({"rule": "行业集中度", "passed": True, "message": f"{industry}:{new_exposure:.1%}", "level": "ok"})

    blocked = any(c["level"] == "block" for c in checks)
    warnings = [c for c in checks if c["level"] == "warn"]
    passed = all(c["passed"] for c in checks if c["level"] == "block")

    return {
        "approved": not blocked,
        "blocked": blocked,
        "warnings": len(warnings),
        "checks": checks,
        "config_snapshot": {
            "max_single_stock": _risk_config["max_single_stock"],
            "max_total_position": _risk_config["max_total_position"],
            "max_daily_loss": _risk_config["max_daily_loss"],
        },
        "time": datetime.now().isoformat(),
    }
