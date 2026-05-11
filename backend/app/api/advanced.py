"""
高级分析工具 API — DCF/DDM估值 + 筹码分布 + 可转债 + ETF
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
import logging
from datetime import datetime
from app.services.advanced_analyzer import analyzer

router = APIRouter()
logger = logging.getLogger(__name__)


# ─── DCF估值 ───

@router.post("/dcf")
async def dcf_valuation(data: dict):
    """两阶段DCF估值模型 + 敏感性分析"""
    required = ["free_cash_flow"]
    for k in required:
        if k not in data or data[k] <= 0:
            raise HTTPException(400, f"请提供有效的 {k}")

    result = analyzer.dcf_valuation(
        free_cash_flow=data["free_cash_flow"],
        growth_rate=data.get("growth_rate", 0.10),
        terminal_growth=data.get("terminal_growth", 0.03),
        wacc=data.get("wacc", 0.09),
        high_growth_years=data.get("high_growth_years", 5),
        shares_outstanding=data.get("shares_outstanding", 1.0),
        net_debt=data.get("net_debt", 0),
    )
    return result


# ─── DDM估值 ───

@router.post("/ddm")
async def ddm_valuation(data: dict):
    """多阶段股利贴现模型"""
    required = ["dividend_per_share"]
    for k in required:
        if k not in data or data[k] <= 0:
            raise HTTPException(400, f"请提供有效的 {k}")

    result = analyzer.ddm_valuation(
        dividend_per_share=data["dividend_per_share"],
        growth_rate=data.get("growth_rate", 0.08),
        terminal_growth=data.get("terminal_growth", 0.03),
        required_return=data.get("required_return", 0.10),
        high_growth_years=data.get("high_growth_years", 5),
        payout_ratio=data.get("payout_ratio", 0.40),
        eps=data.get("eps", 0),
    )
    return result


# ─── 筹码分布 ───

@router.get("/chip-distribution")
async def chip_distribution(
    code: str = Query(..., description="股票代码"),
    market: str = Query("A", description="市场"),
):
    """筹码分布与成本集中度分析"""
    result = await analyzer.chip_distribution(code, market)
    if "error" in result and "code" not in result:
        raise HTTPException(500, result["error"])
    return result


# ─── 可转债 ───

@router.get("/convertible-bonds")
async def convertible_bonds(
    keyword: str = Query("", description="搜索关键词"),
    sort_by: str = Query("溢价率", description="排序字段: 溢价率/价格/成交量"),
    limit: int = Query(50, ge=1, le=200),
):
    """可转债行情数据"""
    result = await analyzer.convertible_bonds(keyword=keyword, sort_by=sort_by, limit=limit)
    return result


# ─── ETF ───

@router.get("/etf")
async def etf_data(
    keyword: str = Query("", description="搜索关键词"),
    etf_type: str = Query("all", description="类型: all/index/sector/bond/commodity/overseas"),
    sort_by: str = Query("成交额", description="排序: 成交额/涨跌幅/成交量"),
    limit: int = Query(50, ge=1, le=200),
):
    """ETF行情数据"""
    result = await analyzer.etf_data(keyword=keyword, etf_type=etf_type, sort_by=sort_by, limit=limit)
    return result


# ─── 综合估值报告 ───

@router.post("/comprehensive-valuation")
async def comprehensive_valuation(data: dict):
    """一键综合估值：DCF + DDM + 筹码分析"""
    code = data.get("code", "")
    market = data.get("market", "A")
    fcf = data.get("free_cash_flow", 0)
    dps = data.get("dividend_per_share", 0)
    eps = data.get("eps", 0)
    shares = data.get("shares_outstanding", 1.0)
    net_debt = data.get("net_debt", 0)

    results = {"code": code, "market": market, "time": datetime.now().isoformat()}

    # DCF
    if fcf > 0:
        results["dcf"] = analyzer.dcf_valuation(
            free_cash_flow=fcf,
            growth_rate=data.get("growth_rate", 0.10),
            terminal_growth=data.get("terminal_growth", 0.03),
            wacc=data.get("wacc", 0.09),
            high_growth_years=data.get("high_growth_years", 5),
            shares_outstanding=shares,
            net_debt=net_debt,
        )
    else:
        results["dcf"] = {"error": "自由现金流不足，跳过DCF"}

    # DDM
    if dps > 0:
        results["ddm"] = analyzer.ddm_valuation(
            dividend_per_share=dps,
            growth_rate=data.get("growth_rate", 0.08),
            terminal_growth=data.get("terminal_growth", 0.03),
            required_return=data.get("required_return", 0.10),
            high_growth_years=data.get("high_growth_years", 5),
            eps=eps,
        )
    else:
        results["ddm"] = {"error": "无分红数据，跳过DDM"}

    # 筹码分布
    if code:
        chip_result = await analyzer.chip_distribution(code, market)
        results["chip_distribution"] = chip_result

    # 估值区间
    dcf_fv = results.get("dcf", {}).get("fair_value_per_share", 0)
    ddm_fv = results.get("ddm", {}).get("fair_value", 0)
    fvs = [v for v in [dcf_fv, ddm_fv] if v > 0]
    if fvs:
        results["valuation_summary"] = {
            "fair_value_low": round(min(fvs), 2),
            "fair_value_high": round(max(fvs), 2),
            "fair_value_avg": round(sum(fvs) / len(fvs), 2),
        }

    return results
