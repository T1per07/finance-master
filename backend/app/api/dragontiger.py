"""
龙虎榜 API
数据源: akshare (每日龙虎榜/机构游资统计)
"""
import logging
import asyncio
import time
from fastapi import APIRouter, Query
from typing import Optional

import math

logger = logging.getLogger(__name__)
router = APIRouter()

_cache = {"daily": {"data": None, "ts": 0}, "detail": {}}
CACHE_TTL = 300  # 龙虎榜5分钟缓存


def _safe_float(val, default=0.0):
    """安全转float，过滤NaN/Inf"""
    try:
        v = float(val or 0)
        return default if math.isnan(v) or math.isinf(v) else v
    except (ValueError, TypeError):
        return default


@router.get("/daily")
async def get_daily_dragon_tiger(
    trade_date: Optional[str] = Query(None, description="交易日，格式YYYYMMDD，默认最新"),
):
    """每日龙虎榜股票列表"""
    if _fresh_daily() and not trade_date:
        return _cache["daily"]["data"]

    def _fetch():
        import akshare as ak
        try:
            if trade_date:
                df = ak.stock_lhb_detail_em(date=trade_date)
            else:
                df = ak.stock_lhb_detail_em()
            if df.empty:
                return {"error": "暂无龙虎榜数据", "data": [], "date": trade_date or "latest"}
            records = []
            for _, row in df.iterrows():
                records.append({
                    "code": str(row.get("代码", "")),
                    "name": str(row.get("名称", "")),
                    "price_change": _safe_float(row.get("涨跌幅", 0)),
                    "turnover_rate": _safe_float(row.get("换手率", 0)),
                    "reason": str(row.get("上榜原因", "")),
                    "net_buy": _safe_float(row.get("净买额", 0)),
                    "buy_amount": _safe_float(row.get("买入额", 0)),
                    "sell_amount": _safe_float(row.get("卖出额", 0)),
                    "amount": _safe_float(row.get("成交额", 0)),
                    "reason_detail": str(row.get("解读", "")),
                })
            # 按净买入排序
            records.sort(key=lambda x: x["net_buy"], reverse=True)
            return {"data": records, "count": len(records), "date": trade_date or "latest", "updated": True}
        except Exception as e:
            logger.warning(f"龙虎榜获取失败: {e}")
            # 尝试旧版API
            try:
                df = ak.stock_lhb_stock_detail_em()
                if df.empty:
                    return {"error": str(e), "data": []}
                records = []
                for _, row in df.iterrows():
                    records.append({
                        "code": str(row.get("代码", "")),
                        "name": str(row.get("名称", "")),
                        "price_change": float(row.get("涨跌幅", 0) or 0),
                        "turnover_rate": float(row.get("换手率", 0) or 0),
                        "reason": str(row.get("上榜原因", "")),
                        "net_buy": float(row.get("净买额", 0) or 0),
                        "buy_amount": float(row.get("买入额", 0) or 0),
                        "sell_amount": float(row.get("卖出额", 0) or 0),
                        "amount": float(row.get("成交额", 0) or 0),
                        "reason_detail": str(row.get("解读", "")),
                    })
                records.sort(key=lambda x: x["net_buy"], reverse=True)
                return {"data": records, "count": len(records), "date": "latest", "updated": True}
            except Exception as e2:
                return {"error": f"{e} / {e2}", "data": []}

    result = await asyncio.to_thread(_fetch)
    _cache["daily"] = {"data": result, "ts": time.time()}
    return result


@router.get("/stock/{code}")
async def get_stock_lhb_detail(
    code: str,
    days: int = Query(5, ge=1, le=30, description="查询天数"),
):
    """个股龙虎榜详情（营业部买卖明细）"""
    cache_key = f"{code}_{days}"
    if cache_key in _cache["detail"]:
        entry = _cache["detail"][cache_key]
        if time.time() - entry["ts"] < CACHE_TTL:
            return entry["data"]

    def _fetch():
        import akshare as ak
        try:
            # 获取个股龙虎榜明细
            df = ak.stock_lhb_stock_detail_em(symbol=code, recent_days=days)
            if df.empty:
                return {"error": "暂无该股票龙虎榜数据", "code": code, "data": []}
            records = []
            for _, row in df.iterrows():
                records.append({
                    "trade_date": str(row.get("交易日", "")),
                    "reason": str(row.get("上榜原因", "")),
                    "buy_value": _safe_float(row.get("买入额", 0)),
                    "sell_value": _safe_float(row.get("卖出额", 0)),
                    "net_value": _safe_float(row.get("净买额", 0)),
                    "broker_name": str(row.get("营业部名称", "")),
                    "broker_type": str(row.get("营业部类型", "")),
                    "buy_rank": int(row.get("买入排名", 0) or 0),
                    "sell_rank": int(row.get("卖出排名", 0) or 0),
                })
            return {"code": code, "data": records, "count": len(records), "updated": True}
        except Exception as e:
            logger.warning(f"个股龙虎榜获取失败({code}): {e}")
            return {"error": str(e), "code": code, "data": []}

    result = await asyncio.to_thread(_fetch)
    _cache["detail"][cache_key] = {"data": result, "ts": time.time()}
    return result


@router.get("/stats")
async def get_lhb_stats():
    """龙虎榜统计（机构vs游资，买入vs卖出汇总）"""
    daily = await get_daily_dragon_tiger()
    data = daily.get("data", [])

    total_net_buy = sum(s.get("net_buy", 0) for s in data)
    total_buy = sum(s.get("buy_amount", 0) for s in data)
    total_sell = sum(s.get("sell_amount", 0) for s in data)
    up_count = sum(1 for s in data if s.get("price_change", 0) > 0)
    down_count = sum(1 for s in data if s.get("price_change", 0) < 0)
    top_net_buy = sorted(data, key=lambda x: x.get("net_buy", 0), reverse=True)[:10]
    top_net_sell = sorted(data, key=lambda x: x.get("net_buy", 0))[:10]

    return {
        "total_stocks": len(data),
        "total_net_buy": total_net_buy,
        "total_buy_amount": total_buy,
        "total_sell_amount": total_sell,
        "up_stocks": up_count,
        "down_stocks": down_count,
        "top_net_buy": top_net_buy,
        "top_net_sell": top_net_sell,
        "updated": True,
    }


def _fresh_daily():
    return _cache["daily"]["data"] is not None and (time.time() - _cache["daily"]["ts"]) < CACHE_TTL
