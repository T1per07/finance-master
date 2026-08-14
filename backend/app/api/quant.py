"""
量化交易 API — 策略回测 + 风控管理

安全承诺：
- 本模块仅提供回测和模拟，无任何真实交易通道
- 所有策略必须经过回测验证后才能进入模拟
"""
import asyncio
import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List

from app.services.scrapers.a_share import AShareScraper
from app.services.quant import STRATEGY_REGISTRY, QuantBacktestEngine, QuantConfig, RiskConfig

logger = logging.getLogger(__name__)
router = APIRouter()
a_scraper = AShareScraper()

# 模拟交易账户（内存存储，仅供演示）
_sim_accounts = {}
_account_seq = [0]


class BacktestRequest(BaseModel):
    code: str = "000001"
    strategy: str = "ma_cross"
    params: Dict = {}
    initial_capital: float = 100000
    days: int = 365
    commission_rate: float = 0.00025
    slippage: float = 0.001
    # 风控参数
    stop_loss_pct: Optional[float] = 0.08
    take_profit_pct: Optional[float] = 0.20
    trailing_stop_pct: Optional[float] = 0.10
    max_position_pct: Optional[float] = 0.95
    max_drawdown_pct: Optional[float] = 0.15


class SimAccountCreate(BaseModel):
    name: str = "默认账户"
    initial_capital: float = 1000000


@router.get("/strategies")
async def list_strategies():
    """获取全部量化策略"""
    return {
        "strategies": [
            {
                "id": k,
                "name": v["name"],
                "params": v["params"],
                "description": v["description"],
                "risk": v["risk"],
            }
            for k, v in STRATEGY_REGISTRY.items()
        ],
        "safety_note": "本模块仅提供回测与模拟交易，不连接任何真实券商。",
    }


@router.post("/backtest")
async def run_quant_backtest(req: BacktestRequest):
    """运行量化回测（含风控）"""
    # 参数校验
    if req.strategy not in STRATEGY_REGISTRY:
        raise HTTPException(status_code=400, detail=f"未知策略: {req.strategy}")
    if req.initial_capital <= 0:
        raise HTTPException(status_code=400, detail="初始资金必须大于0")
    if not (0 < req.stop_loss_pct < 1):
        raise HTTPException(status_code=400, detail="止损比例必须在 0-1 之间")
    if req.days < 60:
        raise HTTPException(status_code=400, detail="回测天数至少 60 天")

    # 获取历史K线
    hist = await a_scraper.get_historical_prices(req.code, "daily", min(req.days, 1000))
    if isinstance(hist, dict) and "error" in hist:
        raise HTTPException(status_code=404, detail=f"无法获取历史数据: {hist.get('error')}")
    if not hist or len(hist) < 30:
        raise HTTPException(status_code=404, detail="历史K线数据不足（至少30条）")

    strategy_info = STRATEGY_REGISTRY[req.strategy]
    merged_params = {**strategy_info["params"], **req.params}

    risk_cfg = RiskConfig(
        stop_loss_pct=req.stop_loss_pct,
        take_profit_pct=req.take_profit_pct,
        trailing_stop_pct=req.trailing_stop_pct,
        max_position_pct=req.max_position_pct,
        max_drawdown_pct=req.max_drawdown_pct,
    )
    config = QuantConfig(
        initial_capital=req.initial_capital,
        commission_rate=req.commission_rate,
        slippage=req.slippage,
        risk=risk_cfg,
    )

    engine = QuantBacktestEngine(config)
    # 同步计算放线程池
    result = await asyncio.to_thread(engine.run, hist, strategy_info["func"], merged_params)

    return {
        "code": req.code,
        "strategy": strategy_info["name"],
        "strategy_id": req.strategy,
        "params": merged_params,
        "risk_config": {
            "stop_loss_pct": risk_cfg.stop_loss_pct,
            "take_profit_pct": risk_cfg.take_profit_pct,
            "trailing_stop_pct": risk_cfg.trailing_stop_pct,
            "max_position_pct": risk_cfg.max_position_pct,
            "max_drawdown_pct": risk_cfg.max_drawdown_pct,
        },
        "metrics": {
            "total_return_pct": result.total_return,
            "cagr_pct": result.cagr,
            "annual_volatility_pct": result.annual_volatility,
            "sharpe_ratio": result.sharpe_ratio,
            "sortino_ratio": result.sortino_ratio,
            "max_drawdown_pct": result.max_drawdown,
            "max_drawdown_days": result.max_drawdown_days,
            "win_rate_pct": result.win_rate,
            "profit_loss_ratio": result.profit_loss_ratio,
            "total_trades": result.total_trades,
            "calmar_ratio": result.calmar_ratio,
            "var_95_pct": result.var_95,
            "max_consecutive_losses": result.max_consecutive_losses,
            "benchmark_return_pct": result.benchmark_return,
            "excess_return_pct": result.excess_return,
        },
        "equity_curve": [{"date": d["date"], "value": d["value"], "return": d["return"],
                          "benchmark_return": d["benchmark_return"]} for d in result.daily_values],
        "trades": [
            {"date": t.date, "action": t.action, "price": t.price, "shares": t.shares,
             "amount": t.amount, "pnl": round(t.pnl, 2), "reason": t.reason}
            for t in result.trades
        ],
        "monthly_returns": result.monthly_returns,
        "safety": "回测结果仅用于研究，不构成投资建议。",
    }


# ─── 模拟交易（虚拟账户，仅内存） ───

class SimOrder(BaseModel):
    code: str
    strategy: str = "ma_cross"
    params: Dict = {}
    days: int = 365
    initial_capital: Optional[float] = None


@router.post("/simulate")
async def run_simulation(req: SimOrder):
    """运行一次完整的量化模拟（虚拟账户）"""
    if req.strategy not in STRATEGY_REGISTRY:
        raise HTTPException(status_code=400, detail=f"未知策略: {req.strategy}")

    hist = await a_scraper.get_historical_prices(req.code, "daily", min(req.days, 1000))
    if isinstance(hist, dict) and "error" in hist:
        raise HTTPException(status_code=404, detail=f"无法获取历史数据: {hist.get('error')}")
    if not hist or len(hist) < 30:
        raise HTTPException(status_code=404, detail="历史K线数据不足")

    capital = req.initial_capital or 100000
    strategy_info = STRATEGY_REGISTRY[req.strategy]
    merged_params = {**strategy_info["params"], **req.params}

    engine = QuantBacktestEngine(QuantConfig(initial_capital=capital))
    result = await asyncio.to_thread(engine.run, hist, strategy_info["func"], merged_params)

    # 记录模拟账户
    _account_seq[0] += 1
    account_id = _account_seq[0]
    _sim_accounts[account_id] = {
        "id": account_id,
        "name": f"模拟-{strategy_info['name']}",
        "code": req.code,
        "strategy": req.strategy,
        "initial_capital": capital,
        "final_value": result.daily_values[-1]["value"],
        "total_return": result.total_return,
        "trades": len(result.trades),
        "time": __import__("datetime").datetime.now().isoformat(),
    }

    return {
        "account_id": account_id,
        "strategy": strategy_info["name"],
        "metrics": {
            "total_return_pct": result.total_return,
            "cagr_pct": result.cagr,
            "max_drawdown_pct": result.max_drawdown,
            "sharpe_ratio": result.sharpe_ratio,
            "win_rate_pct": result.win_rate,
        },
        "equity_curve": [{"date": d["date"], "value": d["value"]} for d in result.daily_values],
        "safety": "虚拟模拟账户，非真实资金。",
    }


@router.get("/simulate/accounts")
async def list_sim_accounts():
    """查看模拟账户列表"""
    return {"accounts": list(_sim_accounts.values())}
