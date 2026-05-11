"""
多因子选股器 API
支持估值/盈利能力/成长性/质量/动量/规模多维度筛选 + 预设策略模板
"""
import logging
import asyncio
from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from app.api.market import _get_cached_stocks

logger = logging.getLogger(__name__)
router = APIRouter()

# ── 因子定义 ──

FACTOR_CATEGORIES = {
    "valuation": {
        "name": "估值因子",
        "factors": [
            {"id": "pe_max", "label": "市盈率(PE) ≤", "type": "max", "unit": "倍", "default": 50},
            {"id": "pb_max", "label": "市净率(PB) ≤", "type": "max", "unit": "倍", "default": 5},
            {"id": "ps_max", "label": "市销率(PS) ≤", "type": "max", "unit": "倍"},
        ]
    },
    "profitability": {
        "name": "盈利能力",
        "factors": [
            {"id": "roe_min", "label": "ROE ≥", "type": "min", "unit": "%", "default": 10},
            {"id": "gross_margin_min", "label": "毛利率 ≥", "type": "min", "unit": "%", "default": 20},
            {"id": "net_margin_min", "label": "净利率 ≥", "type": "min", "unit": "%", "default": 5},
        ]
    },
    "growth": {
        "name": "成长性",
        "factors": [
            {"id": "change_min", "label": "当日涨跌幅 ≥", "type": "min", "unit": "%"},
            {"id": "change_max", "label": "当日涨跌幅 ≤", "type": "max", "unit": "%"},
        ]
    },
    "quality": {
        "name": "质量因子",
        "factors": [
            {"id": "debt_ratio_max", "label": "资产负债率 ≤", "type": "max", "unit": "%", "default": 70},
            {"id": "current_ratio_min", "label": "流动比率 ≥", "type": "min", "unit": ""},
        ]
    },
    "momentum": {
        "name": "动量因子",
        "factors": [
            {"id": "turnover_min", "label": "换手率 ≥", "type": "min", "unit": "%"},
            {"id": "volume_min", "label": "成交量 ≥", "type": "min", "unit": "手"},
        ]
    },
    "size": {
        "name": "规模因子",
        "factors": [
            {"id": "market_cap_min", "label": "总市值 ≥", "type": "min", "unit": "亿"},
            {"id": "market_cap_max", "label": "总市值 ≤", "type": "max", "unit": "亿"},
            {"id": "price_min", "label": "股价 ≥", "type": "min", "unit": "元"},
            {"id": "price_max", "label": "股价 ≤", "type": "max", "unit": "元"},
        ]
    },
}

# ── 预设策略模板 ──

PRESET_STRATEGIES = [
    {
        "id": "graham",
        "name": "格雷厄姆价值",
        "description": "低PE+低PB，寻找被低估的优质股票",
        "icon": "Search",
        "factors": {"pe_max": 15, "pb_max": 1.5, "debt_ratio_max": 50, "current_ratio_min": 2},
    },
    {
        "id": "buffett",
        "name": "巴菲特护城河",
        "description": "高ROE+低负债+合理估值",
        "icon": "Lock",
        "factors": {"roe_min": 15, "debt_ratio_max": 60, "pe_max": 25, "gross_margin_min": 30},
    },
    {
        "id": "growth",
        "name": "成长股猎手",
        "description": "高增长+高换手+合理价格",
        "icon": "TrendCharts",
        "factors": {"roe_min": 12, "gross_margin_min": 25, "pe_max": 40, "change_min": 0},
    },
    {
        "id": "cigarbutt",
        "name": "烟蒂股策略",
        "description": "极度低估，PE<10，PB<1",
        "icon": "Money",
        "factors": {"pe_max": 10, "pb_max": 1.0, "price_min": 1},
    },
    {
        "id": "quality",
        "name": "高质量组合",
        "description": "高ROE+高毛利率+低负债",
        "icon": "Trophy",
        "factors": {"roe_min": 20, "gross_margin_min": 40, "debt_ratio_max": 40, "net_margin_min": 15},
    },
    {
        "id": "momentum",
        "name": "动量追踪",
        "description": "强势上涨+高换手+放量",
        "icon": "Top",
        "factors": {"change_min": 3, "turnover_min": 3, "volume_min": 100000},
    },
    {
        "id": "smallcap_value",
        "name": "小盘价值",
        "description": "小市值+低PE+低PB",
        "icon": "Grid",
        "factors": {"market_cap_max": 200, "pe_max": 20, "pb_max": 2, "price_max": 30},
    },
]


class ScreenerRequest(BaseModel):
    factors: dict = {}
    board: Optional[str] = None
    sort_by: str = "pe"
    sort_order: str = "asc"
    limit: int = 50


@router.get("/factors")
async def get_factor_definitions():
    """获取所有因子定义和分类"""
    return {"categories": FACTOR_CATEGORIES, "presets": PRESET_STRATEGIES}


@router.get("/presets")
async def get_presets():
    """获取预设策略模板"""
    return {"presets": PRESET_STRATEGIES}


@router.post("/screen")
async def screen_stocks(req: ScreenerRequest):
    """
    多因子选股
    参数示例: {"factors": {"pe_max": 15, "roe_min": 10}, "board": "sh_main", "sort_by": "pe", "sort_order": "asc", "limit": 50}
    """
    stocks = await _get_cached_stocks()
    if not stocks or isinstance(stocks, dict) and "error" in stocks:
        raise HTTPException(status_code=500, detail="获取股票列表失败")

    factors = req.factors or {}

    # 板块筛选
    from app.api.market import BOARDS
    if req.board and req.board in BOARDS:
        prefix = BOARDS[req.board]["prefix"]
        stocks = [s for s in stocks if str(s.get("code", "")).startswith(prefix)]

    # 因子筛选
    results = []
    for s in stocks:
        if _passes_filters(s, factors):
            results.append(s)

    # 排序
    results.sort(key=lambda x: float(x.get(req.sort_by, 0) or 0), reverse=(req.sort_order == "desc"))

    return {
        "total": len(results),
        "limit": req.limit,
        "factors_applied": factors,
        "data": results[:req.limit],
    }


@router.get("/quick/{preset_id}")
async def quick_screen(
    preset_id: str,
    board: Optional[str] = Query(None),
    limit: int = Query(50, ge=5, le=200),
):
    """快速选股：使用预设策略模板"""
    preset = next((p for p in PRESET_STRATEGIES if p["id"] == preset_id), None)
    if not preset:
        raise HTTPException(status_code=404, detail=f"未找到策略: {preset_id}")

    stocks = await _get_cached_stocks()
    if not stocks or isinstance(stocks, dict) and "error" in stocks:
        raise HTTPException(status_code=500, detail="获取股票列表失败")

    from app.api.market import BOARDS
    if board and board in BOARDS:
        prefix = BOARDS[board]["prefix"]
        stocks = [s for s in stocks if str(s.get("code", "")).startswith(prefix)]

    factors = preset["factors"]
    results = []
    for s in stocks:
        if _passes_filters(s, factors):
            results.append(s)

    # 按PE排序（默认）
    results.sort(key=lambda x: float(x.get("pe", 9999) or 9999))

    return {
        "preset": preset["name"],
        "description": preset["description"],
        "total": len(results),
        "limit": limit,
        "data": results[:limit],
    }


def _passes_filters(stock: dict, factors: dict) -> bool:
    """检查股票是否通过所有因子筛选"""
    # 价格
    price = float(stock.get("price", 0) or 0)
    if price <= 0:
        return False

    # PE
    pe = float(stock.get("pe", 0) or 0)
    if "pe_max" in factors and pe > 0 and pe > factors["pe_max"]:
        return False

    # PB
    pb = float(stock.get("pb", 0) or 0)
    if "pb_max" in factors and pb > 0 and pb > factors["pb_max"]:
        return False

    # 市值(亿)
    market_cap = float(stock.get("market_cap", 0) or 0)
    if "market_cap_min" in factors and market_cap > 0 and market_cap < factors["market_cap_min"]:
        return False
    if "market_cap_max" in factors and market_cap > 0 and market_cap > factors["market_cap_max"]:
        return False

    # 股价
    if "price_min" in factors and price < factors["price_min"]:
        return False
    if "price_max" in factors and price > factors["price_max"]:
        return False

    # 涨跌幅
    change = float(stock.get("change", 0) or 0)
    if "change_min" in factors and change < factors["change_min"]:
        return False
    if "change_max" in factors and change > factors["change_max"]:
        return False

    # 换手率
    turnover = float(stock.get("turnover", 0) or 0)
    if "turnover_min" in factors and turnover < factors["turnover_min"]:
        return False

    # 成交量
    volume = float(stock.get("volume", 0) or 0)
    if "volume_min" in factors and volume < factors["volume_min"]:
        return False

    # ROE / 毛利率 / 净利率 / 资产负债率 / 流动比率
    # 这些需要财务数据，从stock的额外字段获取（如果可用）
    roe = float(stock.get("roe", 0) or 0)
    if "roe_min" in factors and roe < factors["roe_min"]:
        return False

    gross_margin = float(stock.get("gross_margin", 0) or 0)
    if "gross_margin_min" in factors and gross_margin < factors["gross_margin_min"]:
        return False

    net_margin = float(stock.get("net_margin", 0) or 0)
    if "net_margin_min" in factors and net_margin < factors["net_margin_min"]:
        return False

    debt_ratio = float(stock.get("debt_ratio", 0) or 0)
    if "debt_ratio_max" in factors and debt_ratio > factors["debt_ratio_max"]:
        return False

    current_ratio = float(stock.get("current_ratio", 0) or 0)
    if "current_ratio_min" in factors and current_ratio > 0 and current_ratio < factors["current_ratio_min"]:
        return False

    return True
