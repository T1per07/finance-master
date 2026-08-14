"""公司信息API路由"""
import logging
from fastapi import APIRouter, HTTPException, Query
from app.services.scrapers.a_share import AShareScraper
from app.services.scrapers.us_stock import USStockScraper
from app.services.scrapers.hk_stock import HKStockScraper

logger = logging.getLogger(__name__)
router = APIRouter()

scrapers = {
    "A": AShareScraper(),
    "US": USStockScraper(),
    "HK": HKStockScraper()
}


async def _safe_call(scraper, method: str, *args, **kwargs):
    """统一封装 scraper 调用，网络异常转 503 而非 500"""
    try:
        return await getattr(scraper, method)(*args, **kwargs)
    except Exception as e:
        logger.error(f"scraper {method} 调用失败: {e}")
        raise HTTPException(status_code=503, detail=f"数据源暂时不可用: {str(e)}")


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
    except Exception as e:
        logger.warning(f"A股指数获取失败: {e}")

    # 美股指数: 使用新浪API获取道指/纳指/标普
    try:
        u = USStockScraper()
        indices = await u.get_us_indices()
        for idx in indices:
            result["indices"].append({**idx, "market": "US"})
    except Exception as e:
        logger.warning(f"美股指数获取失败，降级SPY: {e}")
        # 降级为SPY代理
        try:
            u = USStockScraper()
            data = await u.get_stock_price("SPY")
            if "error" not in data:
                result["indices"].append({"name": "标普500(SPY)", "code": "SPY", "market": "US", "price": data.get("price"), "change": data.get("change")})
        except Exception as e2:
            logger.warning(f"SPY降级也失败: {e2}")

    # 港股指数: 使用新浪API获取恒生/国企/恒生科技
    try:
        h = HKStockScraper()
        indices = await h.get_hk_indices()
        for idx in indices:
            result["indices"].append({**idx, "market": "HK"})
    except Exception as e:
        logger.warning(f"港股指数获取失败，降级腾讯: {e}")
        try:
            h = HKStockScraper()
            data = await h.get_stock_price("00700")
            if "error" not in data:
                result["indices"].append({"name": "腾讯控股", "code": "00700", "market": "HK", "price": data.get("price"), "change": data.get("change")})
        except Exception as e2:
            logger.warning(f"腾讯降级也失败: {e2}")

    return result


@router.get("/{market}/list")
async def get_stock_list(market: str, limit: int = Query(default=50, ge=1, le=500)):
    """获取股票列表"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")

    if not hasattr(scraper, 'get_stock_list'):
        raise HTTPException(status_code=400, detail="Market does not support stock listing")

    result = await _safe_call(scraper, "get_stock_list")
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=502, detail=result["error"])
    return {"market": market, "count": min(len(result), limit), "data": result[:limit]}


# ========== 参数路由（两段及以上路径） ==========

@router.get("/{market}/{code}")
async def get_company(market: str, code: str):
    """获取公司信息"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await _safe_call(scraper, "get_company_info", code)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{market}/{code}/price")
async def get_stock_price(market: str, code: str):
    """获取实时行情"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await _safe_call(scraper, "get_stock_price", code)
    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.get("/{market}/{code}/financial")
async def get_financial_data(market: str, code: str):
    """获取财务数据"""
    scraper = scrapers.get(market)
    if not scraper:
        raise HTTPException(status_code=400, detail="Unsupported market")
    result = await _safe_call(scraper, "get_financial_data", code)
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
        result = await _safe_call(scraper, "get_historical_prices", code, period=yf_period)
    else:
        result = await _safe_call(scraper, "get_historical_prices", code, period=period, days=days)

    if isinstance(result, dict) and "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return {"code": code, "market": market, "data": result}
