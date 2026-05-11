"""
资金流向 API
数据源: akshare (北向资金/个股资金流/板块资金流) + 新浪 (实时资金流向)
"""
import logging
import asyncio
import requests
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
import json

logger = logging.getLogger(__name__)
router = APIRouter()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://finance.sina.com.cn/",
}

# 缓存
_cache = {"north_flow": {"data": None, "ts": 0}, "sector_flow": {"data": None, "ts": 0}}
CACHE_TTL = 120  # 资金流向数据2分钟过期


def _fresh(entry):
    import time
    return entry["data"] is not None and (time.time() - entry["ts"]) < CACHE_TTL


@router.get("/north-bound")
async def get_north_bound_flow():
    """北向资金（沪股通+深股通）实时/历史净流入"""
    import time
    if _fresh(_cache["north_flow"]):
        return _cache["north_flow"]["data"]

    def _fetch():
        import akshare as ak
        try:
            df = ak.stock_hsgt_fund_flow_summary_em()
            if df.empty:
                return {"error": "No data"}
            # 列名: 交易日, 类型, 板块, 资金方向, 资金净流入, ...
            north = df[df["资金方向"] == "北向"]
            df_agg = north.groupby("交易日")["资金净流入"].sum().reset_index()
            df_agg = df_agg.tail(30)
            records = []
            for _, row in df_agg.iterrows():
                records.append({
                    "date": str(row["交易日"]),
                    "net_flow": float(row["资金净流入"] or 0),
                })
            latest = float(df_agg.iloc[-1]["资金净流入"] or 0) if len(df_agg) > 0 else 0
            return {
                "latest_net_flow": latest,
                "direction": "流入" if latest > 0 else "流出",
                "history": records,
                "updated": True,
            }
        except Exception as e:
            logger.warning(f"北向资金获取失败: {e}")
            return {"error": str(e), "data": []}

    result = await asyncio.to_thread(_fetch)
    _cache["north_flow"] = {"data": result, "ts": time.time()}
    return result


@router.get("/sector")
async def get_sector_fund_flow(
    indicator: str = Query("今日", description="指标: 今日/3日/5日/10日"),
):
    """板块资金流向排行"""
    import time
    if _fresh(_cache["sector_flow"]):
        return _cache["sector_flow"]["data"]

    def _fetch():
        import akshare as ak
        try:
            df = ak.stock_sector_fund_flow_rank(indicator=indicator, sector_type="行业资金流")
            if df.empty:
                return {"error": "No data", "data": []}
            records = []
            for _, row in df.head(30).iterrows():
                records.append({
                    "sector": str(row.get("名称", "")),
                    "price_change": float(row.get("涨跌幅", 0) or 0),
                    "net_flow": float(row.get("主力净流入", row.get("净流入", 0)) or 0),
                    "net_flow_ratio": float(row.get("主力净流入占比", row.get("净流入占比", 0)) or 0),
                    "super_large_net": float(row.get("超大单净流入", 0) or 0),
                    "large_net": float(row.get("大单净流入", 0) or 0),
                    "mid_net": float(row.get("中单净流入", 0) or 0),
                    "small_net": float(row.get("小单净流入", 0) or 0),
                })
            return {"indicator": indicator, "data": records, "updated": True}
        except Exception as e:
            logger.warning(f"板块资金流获取失败: {e}")
            # 降级：尝试概念板块
            try:
                df = ak.stock_sector_fund_flow_rank(indicator=indicator, sector_type="概念资金流")
                records = []
                for _, row in df.head(30).iterrows():
                    records.append({
                        "sector": str(row.get("名称", "")),
                        "price_change": float(row.get("涨跌幅", 0) or 0),
                        "net_flow": float(row.get("主力净流入", row.get("净流入", 0)) or 0),
                        "net_flow_ratio": float(row.get("主力净流入占比", row.get("净流入占比", 0)) or 0),
                        "super_large_net": float(row.get("超大单净流入", 0) or 0),
                        "large_net": float(row.get("大单净流入", 0) or 0),
                        "mid_net": float(row.get("中单净流入", 0) or 0),
                        "small_net": float(row.get("小单净流入", 0) or 0),
                    })
                return {"indicator": indicator, "data": records, "updated": True}
            except Exception as e2:
                logger.warning(f"概念板块资金流也失败: {e2}")
                return {"error": str(e2), "data": []}

    result = await asyncio.to_thread(_fetch)
    _cache["sector_flow"] = {"data": result, "ts": time.time()}
    return result


@router.get("/stock/{code}")
async def get_stock_fund_flow(
    code: str,
    market: str = Query("A", description="市场: A/US/HK"),
):
    """个股资金流向（主力/超大单/大单/中单/小单）"""
    def _fetch():
        import akshare as ak
        try:
            df = ak.stock_individual_fund_flow(stock=code, market=market.lower())
            if df.empty:
                return {"error": "No data", "data": []}
            records = []
            for _, row in df.tail(20).iterrows():
                records.append({
                    "date": str(row.get("日期", "")),
                    "price": float(row.get("收盘价", 0) or 0),
                    "price_change": float(row.get("涨跌幅", 0) or 0),
                    "main_net_flow": float(row.get("主力净流入", row.get("主力净流入", 0)) or 0),
                    "main_net_ratio": float(row.get("主力净流入占比", 0) or 0),
                    "super_large_net": float(row.get("超大单净流入", 0) or 0),
                    "large_net": float(row.get("大单净流入", 0) or 0),
                    "mid_net": float(row.get("中单净流入", 0) or 0),
                    "small_net": float(row.get("小单净流入", 0) or 0),
                })
            # 汇总指标
            last = records[-1] if records else {}
            return {
                "code": code,
                "market": market,
                "latest": last,
                "history": records,
                "summary": {
                    "main_net_30d": sum(r["main_net_flow"] for r in records),
                    "avg_price_change": sum(r["price_change"] for r in records) / len(records) if records else 0,
                },
                "updated": True,
            }
        except Exception as e:
            logger.warning(f"个股资金流获取失败({code}): {e}")
            return {"error": str(e), "data": []}

    return await asyncio.to_thread(_fetch)


@router.get("/individual-order/{code}")
async def get_individual_order_detail(
    code: str,
):
    """个股大单/中单/小单成交分布（新浪实时数据）"""
    def _fetch():
        try:
            # 新浪实时资金流向
            url = "http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/MoneyFlow.ssi_qqzj_hyf"
            resp = requests.get(url, headers=HEADERS, timeout=10)
            if resp.status_code != 200:
                return {"error": "Failed to fetch"}
            data = resp.json()
            # 查找对应代码
            for item in data:
                if item.get("symbol") == code or item.get("code") == code:
                    return {
                        "code": code,
                        "name": item.get("name", ""),
                        "price": float(item.get("trade", 0) or 0),
                        "price_change": float(item.get("changeratio", 0) or 0),
                        "main_flow": float(item.get("superlarge", 0) or 0),
                        "large_flow": float(item.get("large", 0) or 0),
                        "mid_flow": float(item.get("middle", 0) or 0),
                        "small_flow": float(item.get("small", 0) or 0),
                        "updated": True,
                    }
            return {"error": f"未找到代码 {code} 的资金流数据", "data": None}
        except Exception as e:
            return {"error": str(e), "data": None}

    return await asyncio.to_thread(_fetch)


@router.get("/overview")
async def get_fund_flow_overview():
    """资金流向总览（北向+板块汇总）"""
    north = await get_north_bound_flow()
    sector = await get_sector_fund_flow()

    # 板块净流入/流出汇总
    sector_data = sector.get("data", [])
    top_inflow = sorted(
        [s for s in sector_data if s.get("net_flow", 0) > 0],
        key=lambda x: x.get("net_flow", 0), reverse=True
    )[:5]
    top_outflow = sorted(
        [s for s in sector_data if s.get("net_flow", 0) < 0],
        key=lambda x: x.get("net_flow", 0)
    )[:5]

    return {
        "north_bound": north,
        "top_inflow_sectors": top_inflow,
        "top_outflow_sectors": top_outflow,
        "updated": True,
    }
