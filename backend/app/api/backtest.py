"""
策略回测 API
"""
import logging
import asyncio
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from app.services.scrapers.a_share import AShareScraper
from app.services.backtest.engine import (
    BacktestEngine, BacktestConfig, BUILTIN_STRATEGIES,
    signal_ma_cross, signal_macd_cross, signal_bollinger_breakout
)

logger = logging.getLogger(__name__)
router = APIRouter()
a_scraper = AShareScraper()


class BacktestRequest(BaseModel):
    code: str = "000001"
    strategy: str = "ma_cross"
    params: dict = {}
    initial_capital: float = 100000
    commission_rate: float = 0.00025
    slippage: float = 0.001
    days: int = 365
    position_size_pct: float = 1.0
    min_hold_days: int = 1


class OptimizeRequest(BaseModel):
    code: str = "000001"
    strategy: str = "ma_cross"
    param_grid: dict = {"fast": [3, 5, 10, 15], "slow": [10, 20, 30, 60]}
    metric: str = "sharpe_ratio"
    days: int = 365
    initial_capital: float = 100000


@router.get("/strategies")
async def get_strategies():
    """获取内置策略列表"""
    return {
        "strategies": [
            {"id": k, "name": v["name"], "params": v["params"]}
            for k, v in BUILTIN_STRATEGIES.items()
        ]
    }


@router.post("/run")
async def run_backtest(req: BacktestRequest):
    """运行单次回测"""
    # 获取历史K线数据
    hist = await a_scraper.get_historical_prices(req.code, "daily", req.days)
    if isinstance(hist, dict) and "error" in hist:
        raise HTTPException(status_code=404, detail=f"无法获取历史数据: {hist.get('error')}")
    if not hist:
        raise HTTPException(status_code=404, detail="无法获取历史K线数据")

    # 选择策略
    strategy_info = BUILTIN_STRATEGIES.get(req.strategy)
    if not strategy_info:
        raise HTTPException(status_code=400, detail=f"未知策略: {req.strategy}")

    signal_func = strategy_info["func"]
    merged_params = {**strategy_info["params"], **req.params}

    # 计算基准收益（买入持有该股收益序列，用于对比）
    benchmark_returns = []
    prev = hist[0]["close"]
    for bar in hist:
        benchmark_returns.append((bar["close"] - prev) / prev if prev else 0)
        prev = bar["close"]

    config = BacktestConfig(
        initial_capital=req.initial_capital,
        commission_rate=req.commission_rate,
        slippage=req.slippage,
        benchmark_returns=benchmark_returns,
        position_size_pct=req.position_size_pct,
        min_hold_days=req.min_hold_days,
    )

    engine = BacktestEngine(config)
    # 同步回测放到线程池，避免阻塞事件循环
    result = await asyncio.to_thread(engine.run, hist, signal_func, merged_params)

    return {
        "code": req.code,
        "strategy": strategy_info["name"],
        "params": merged_params,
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
            "winning_trades": result.winning_trades,
            "losing_trades": result.losing_trades,
            "calmar_ratio": result.calmar_ratio,
            "turnover": result.turnover,
            "avg_hold_days": result.avg_hold_days,
        },
        "equity_curve": [{"date": d["date"], "value": d["value"], "return": d["return"]} for d in result.daily_values],
        "trades": [{"date": t.date, "action": t.action, "price": t.price, "shares": t.shares, "amount": t.amount, "pnl": t.pnl} for t in result.trades],
        "monthly_returns": result.monthly_returns,
    }


@router.post("/optimize")
async def optimize_strategy(req: OptimizeRequest):
    """参数网格搜索优化"""
    hist = await a_scraper.get_historical_prices(req.code, "daily", req.days)
    if isinstance(hist, dict) and "error" in hist:
        raise HTTPException(status_code=404, detail=f"无法获取历史数据: {hist.get('error')}")
    if not hist:
        raise HTTPException(status_code=404, detail="无法获取历史K线数据")

    strategy_info = BUILTIN_STRATEGIES.get(req.strategy)
    if not strategy_info:
        raise HTTPException(status_code=400, detail=f"未知策略: {req.strategy}")

    signal_func = strategy_info["func"]
    default_params = strategy_info["params"]

    # 生成参数组合（简单网格）
    param_keys = list(req.param_grid.keys())
    param_values = list(req.param_grid.values())
    combinations = _cartesian_product(param_values)
    if not combinations:
        raise HTTPException(status_code=400, detail="参数网格为空，无法优化")

    # 指标越小越好的集合（最大化/最小化方向判断）
    minimize_metrics = {"max_drawdown", "annual_volatility", "turnover", "max_drawdown_days"}

    best_result = None
    best_params = None
    best_score = None
    all_results = []

    def _run_engine(combo):
        params = dict(zip(param_keys, combo))
        merged = {**default_params, **params}
        config = BacktestConfig(initial_capital=req.initial_capital, position_size_pct=1.0)
        engine = BacktestEngine(config)
        result = engine.run(hist, signal_func, merged)
        return merged, result

    # 网格搜索在 to_thread 中执行，避免阻塞事件循环
    results = await asyncio.gather(*[asyncio.to_thread(_run_engine, c) for c in combinations])

    for merged, result in results:
        score = getattr(result, req.metric, result.sharpe_ratio)
        all_results.append({
            "params": merged,
            "total_return": result.total_return,
            "sharpe": result.sharpe_ratio,
            "max_drawdown": result.max_drawdown,
            "trades": result.total_trades,
        })
        if best_score is None:
            best_score, best_result, best_params = score, result, merged
            continue
        if req.metric in minimize_metrics:
            better = score < best_score
        else:
            better = score > best_score
        if better:
            best_score = score
            best_result = result
            best_params = merged

    return {
        "code": req.code,
        "strategy": strategy_info["name"],
        "best_params": best_params,
        "best_score": round(best_score, 4),
        "optimization_metric": req.metric,
        "all_results": all_results,
        "total_combinations": len(combinations),
    }


def _cartesian_product(values: List[List]) -> List[List]:
    import itertools
    return list(itertools.product(*values))
