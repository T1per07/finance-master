"""公司信息API路由"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.services.scrapers.a_share import AShareScraper
from app.services.scrapers.us_stock import USStockScraper
from app.services.scrapers.hk_stock import HKStockScraper

router = APIRouter()

scrapers = {
    "A": AShareScraper(),
    "US": USStockScraper(),
    "HK": HKStockScraper()
}


# ========== 静态路由（必须在参数路由之前） ==========

@router.get("/markets")
async def get_supported_markets():
    """获取支持的市场列表"""
    return {
        "markets": [
            {"code": "A", "name": "A股", "description": "中国A股市场"},
            {"code": "US", "name": "美股", "description": "美国股票市场"},
            {"code": "HK", "name": "港股", "description": "香港股票市场"}
        ]
    }


@router.get("/indices/overview")
async def get_market_indices():
    """获取主要市场指数实时数据"""
    result = {"indices": [], "updated_at": None}
    from datetime import datetime
    result["updated_at"] = datetime.now().isoformat()

    # A股指数: 上证综指
    try:
        a = AShareScraper()
        data = await a.get_stock_price("000001")
        if "error" not in data:
            result["indices"].append({"name": "上证综指", "code": "000001", "market": "A", "price": data.get("price"), "change": data.get("change")})
    except: pass

    # 美股指数: 使用新浪API获取道指/纳指/标普
    try:
        u = USStockScraper()
        indices = await u.get_us_indices()
        for idx in indices:
            result["indices"].append({**idx, "market": "US"})
    except:
        # 降级为SPY代理
        try:
            u = USStockScraper()
            data = await u.get_stock_price("SPY")
            if "error" not in data:
                result["indices"].append({"name": "标普500(SPY)", "code": "SPY", "market": "US", "price": data.get("price"), "change": data.get("change")})
        except: pass

    # 港股指数: 使用新浪API获取恒生/国企/恒生科技
    try:
        h = HKStockScraper()
        indices = await h.get_hk_indices()
        for idx in indices:
            result["indices"].append({**idx, "market": "HK"})
    except:
        try:
            h = HKStockScraper()
            data = await h.get_stock_price("00700")
            if "error" not in data:
                result["indices"].append({"name": "腾讯控股", "code": "00700", "market": "HK", "price": data.get("price"), "change": data.get("change")})
        except: pass

    return result


@router.get("/{market}/list")
async def get_stock_list(market: str, limit: int = Query(default=50, le=500)):
    """获取股票列表"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")

    if not hasattr(scraper, 'get_stock_list'):
        raise HTTPException(status_code=400, detail="Market does not support stock listing")

    result = await scraper.get_stock_list()
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=500, detail=result["error"])
    return {"market": market, "count": min(len(result), limit), "data": result[:limit]}


# ========== 参数路由（两段及以上路径） ==========

@router.get("/{market}/{code}")
async def get_company(market: str, code: str):
    """获取公司信息"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await scraper.get_company_info(code)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{market}/{code}/price")
async def get_stock_price(market: str, code: str):
    """获取实时行情"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await scraper.get_stock_price(code)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{market}/{code}/financial")
async def get_financial_data(market: str, code: str):
    """获取财务数据"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await scraper.get_financial_data(code)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{market}/{code}/history")
async def get_historical_prices(
    market: str,
    code: str,
    period: str = Query(default="daily", description="周期: daily/weekly/monthly"),
    days: int = Query(default=365, description="天数")
):
    """获取历史行情数据"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")

    if market == "US":
        period_map = {"daily": "1d", "weekly": "1wk", "monthly": "1mo"}
        yf_period = period_map.get(period, "1y")
        result = await scraper.get_historical_prices(code, period=yf_period)
    else:
        result = await scraper.get_historical_prices(code, period=period, days=days)

    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return {"code": code, "market": market, "data": result}
