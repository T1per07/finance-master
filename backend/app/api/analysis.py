"""分析API路由"""
from fastapi import APIRouter
from app.utils.financial_math import (
    calculate_pe, calculate_pb, calculate_roe, calculate_roa,
    calculate_gross_margin, calculate_net_margin, calculate_debt_ratio,
    calculate_current_ratio, calculate_risk_score, calculate_ps,
    calculate_ev_ebitda, calculate_dcf, calculate_quick_ratio,
    calculate_interest_coverage, calculate_revenue_growth,
    calculate_net_income_growth, calculate_cagr, calculate_altman_z_score,
    dupont_analysis, calculate_ma, calculate_ema, calculate_macd,
    calculate_rsi, calculate_kdj
)
from app.services.analysis.valuation import ValuationService
from app.services.analysis.profitability import ProfitabilityService
from app.services.analysis.solvency import SolvencyService
from app.services.analysis.growth import GrowthService
from app.services.analysis.technical import TechnicalService
from app.services.alerts.monitor import monitor

router = APIRouter()

valuation_service = ValuationService()
profitability_service = ProfitabilityService()
solvency_service = SolvencyService()
growth_service = GrowthService()
technical_service = TechnicalService()


@router.post("/valuation")
async def analyze_valuation(data: dict):
    """估值分析"""
    # PE 优先级：腾讯实时 PE-TTM > TTM EPS 计算 > 最新期 EPS
    pe = data.get("pe_ttm")
    eps_used = None
    if pe:
        eps_used = data.get("pe_ttm")
    else:
        eps = data.get("eps_ttm", 0) or data.get("eps", 0)
        pe = calculate_pe(data.get("price", 0), eps)
        eps_used = eps
    pb = data.get("pb") or calculate_pb(data.get("price", 0), data.get("bvps", 0))
    result = {
        "pe": pe,
        "pb": pb,
        "ps": calculate_ps(data.get("market_cap", 0), data.get("revenue", 0)),
        "roe": calculate_roe(data.get("net_income", 0), data.get("avg_equity", 0)),
        "roa": calculate_roa(data.get("net_income", 0), data.get("avg_total_assets", 0)),
        "gross_margin": calculate_gross_margin(data.get("revenue", 0), data.get("cost_of_goods", 0)),
        "net_margin": calculate_net_margin(data.get("net_income", 0), data.get("revenue", 0)),
        "debt_ratio": calculate_debt_ratio(data.get("total_liabilities", 0), data.get("total_assets", 0)),
        "current_ratio": calculate_current_ratio(data.get("current_assets", 0), data.get("current_liabilities", 0))
    }
    result["risk_score"] = calculate_risk_score(result)
    result["pe_source"] = "tencent" if data.get("pe_ttm") else "computed"
    result["pe_eps_used"] = eps_used if not data.get("pe_ttm") else None
    return result


@router.post("/profitability")
async def analyze_profitability(data: dict):
    """盈利能力分析"""
    return profitability_service.analyze(data)


@router.post("/solvency")
async def analyze_solvency(data: dict):
    """偿债能力分析"""
    return solvency_service.analyze(data)


@router.post("/growth")
async def analyze_growth(data: dict):
    """成长性分析"""
    return growth_service.analyze(data)


@router.post("/technical")
async def analyze_technical(data: dict):
    """技术分析"""
    prices = data.get("prices", [])
    highs = data.get("highs", [])
    lows = data.get("lows", [])
    return technical_service.analyze(prices, highs, lows)


@router.post("/comprehensive")
async def analyze_comprehensive(data: dict):
    """综合分析 - 一次性返回所有分析结果"""
    # PE 优先级：腾讯实时 PE-TTM > TTM EPS 计算 > 最新期 EPS
    pe = data.get("pe_ttm")
    if pe:
        eps_used = pe
    else:
        eps = data.get("eps_ttm", 0) or data.get("eps", 0)
        pe = calculate_pe(data.get("price", 0), eps)
        eps_used = eps
    pb = data.get("pb") or calculate_pb(data.get("price", 0), data.get("bvps", 0))
    valuation = {
        "pe": pe,
        "pb": pb,
        "ps": calculate_ps(data.get("market_cap", 0), data.get("revenue", 0)),
        "roe": calculate_roe(data.get("net_income", 0), data.get("avg_equity", 0)),
        "roa": calculate_roa(data.get("net_income", 0), data.get("avg_total_assets", 0)),
        "gross_margin": calculate_gross_margin(data.get("revenue", 0), data.get("cost_of_goods", 0)),
        "net_margin": calculate_net_margin(data.get("net_income", 0), data.get("revenue", 0)),
        "debt_ratio": calculate_debt_ratio(data.get("total_liabilities", 0), data.get("total_assets", 0)),
        "current_ratio": calculate_current_ratio(data.get("current_assets", 0), data.get("current_liabilities", 0))
    }
    valuation["risk_score"] = calculate_risk_score({**valuation, **data})
    valuation["pe_source"] = "tencent" if data.get("pe_ttm") else "computed"
    valuation["pe_eps_used"] = eps_used if not data.get("pe_ttm") else None

    profitability = profitability_service.analyze(data)
    solvency = solvency_service.analyze(data)
    growth = growth_service.analyze(data)

    # Altman Z-Score
    z_score = calculate_altman_z_score(
        data.get("working_capital", 0),
        data.get("total_assets", 0),
        data.get("retained_earnings", 0),
        data.get("ebit", 0),
        data.get("market_cap", 0),
        data.get("total_liabilities", 0),
        data.get("revenue", 0)
    )

    # 技术分析
    prices = data.get("prices", [])
    technical = technical_service.analyze(prices) if prices else None

    # 预警检查
    alerts = monitor.check(data.get("code", "unknown"), {**valuation, **data})

    return {
        "valuation": valuation,
        "profitability": profitability,
        "solvency": solvency,
        "growth": growth,
        "z_score": z_score,
        "technical": technical,
        "alerts": alerts
    }


@router.post("/zscore")
async def analyze_zscore(data: dict):
    """Altman Z-Score 破产预测"""
    return calculate_altman_z_score(
        data.get("working_capital", 0),
        data.get("total_assets", 0),
        data.get("retained_earnings", 0),
        data.get("ebit", 0),
        data.get("market_cap", 0),
        data.get("total_liabilities", 0),
        data.get("revenue", 0)
    )


@router.post("/dupont")
async def analyze_dupont(data: dict):
    """杜邦分析"""
    return dupont_analysis(
        data.get("net_income", 0),
        data.get("revenue", 0),
        data.get("avg_total_assets", 0),
        data.get("avg_equity", 0)
    )
