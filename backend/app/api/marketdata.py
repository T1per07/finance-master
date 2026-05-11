"""
扩展市场数据 API — 融资融券/股东户数/限售解禁/大宗交易/分红送转/概念板块
"""
from fastapi import APIRouter, Query, HTTPException
from typing import Optional
import asyncio
import logging
import math
from datetime import datetime, timedelta

router = APIRouter()
logger = logging.getLogger(__name__)


def _safe_float(val, default=0.0):
    """安全转float，过滤NaN/Inf"""
    try:
        v = float(val or 0)
        return default if math.isnan(v) or math.isinf(v) else v
    except (ValueError, TypeError):
        return default


def _safe_int(val, default=0):
    try:
        v = float(val or 0)
        return int(v) if not (math.isnan(v) or math.isinf(v)) else default
    except (ValueError, TypeError):
        return default


# ─── 1. 融资融券 ───

@router.get("/margin-trading")
async def get_margin_trading(
    trade_date: str = Query(None, description="日期 YYYYMMDD，默认最新"),
):
    """融资融券数据（两市融资余额/融券余额）"""
    try:
        import akshare as ak

        # 获取最近交易日（跳过周末）
        def _get_trade_date(d):
            # 回退到最近的非周末日期
            dt = datetime.strptime(d, "%Y%m%d")
            while dt.weekday() >= 5:  # 周六=5, 周日=6
                dt = dt - timedelta(days=1)
            return dt.strftime("%Y%m%d")

        raw_date = trade_date or datetime.now().strftime("%Y%m%d")
        date = _get_trade_date(raw_date)

        # 沪市融资融券汇总
        sh_data = []
        sz_data = []
        for attempt in [date, _get_trade_date((datetime.strptime(date, "%Y%m%d") - timedelta(days=1)).strftime("%Y%m%d"))]:
            try:
                df_sh = await asyncio.to_thread(ak.stock_margin_sse, start_date=attempt, end_date=attempt)
                if hasattr(df_sh, 'to_dict') and not df_sh.empty:
                    sh_data = []
                    for _, r in df_sh.iterrows():
                        sh_data.append({
                            "date": str(r.get("信用交易日期", attempt)),
                            "margin_balance": _safe_float(r.get("融资余额", 0)),
                            "margin_buy": _safe_float(r.get("融资买入额", 0)),
                            "short_volume": _safe_float(r.get("融券余量", 0)),
                            "short_amount": _safe_float(r.get("融券余量金额", 0)),
                            "short_sell": _safe_float(r.get("融券卖出量", 0)),
                            "total_balance": _safe_float(r.get("融资融券余额", 0)),
                        })
                    date = attempt
                    break
            except Exception:
                continue

        # 深市融资融券详情
        try:
            df_sz = await asyncio.to_thread(ak.stock_margin_detail_szse, date=date)
            if hasattr(df_sz, 'to_dict'):
                sz_data = df_sz.to_dict(orient="records")[:200]
        except Exception:
            pass

        return {
            "date": date,
            "sh_market": sh_data,
            "sz_stocks": sz_data,
            "total_sz_count": len(sz_data),
            "time": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"融资融券数据获取失败: {e}")
        return {"error": str(e), "data": []}


@router.get("/margin-trading/stock")
async def get_stock_margin(
    code: str = Query(..., description="股票代码"),
    start_date: str = Query(None, description="开始日期"),
    end_date: str = Query(None, description="结束日期"),
):
    """个股融资融券数据"""
    try:
        import akshare as ak
        start = start_date or (datetime.now() - timedelta(days=30)).strftime("%Y%m%d")
        end = end_date or datetime.now().strftime("%Y%m%d")

        df = await asyncio.to_thread(ak.stock_margin_sse, start_date=start, end_date=end)
        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            return {"code": code, "records": records[-30:], "time": datetime.now().isoformat()}
        return {"code": code, "records": []}
    except Exception as e:
        return {"error": str(e), "records": []}


# ─── 2. 股东户数变化 ───

@router.get("/shareholders")
async def get_shareholder_changes(
    code: str = Query(..., description="股票代码"),
):
    """股东户数变化（筹码集中度）"""
    try:
        import akshare as ak
        import pandas as pd

        # 获取最近几个季度的股东户数（季报截止日: 0331/0630/0930/1231）
        results = []
        now = datetime.now()
        quarter_ends = ["0331", "0630", "0930", "1231"]
        year = now.year
        month = now.month
        if month <= 3:
            quarters = [f"{year-1}1231", f"{year-1}0930", f"{year-1}0630", f"{year-1}0331"]
        elif month <= 6:
            quarters = [f"{year}0331", f"{year-1}1231", f"{year-1}0930", f"{year-1}0630"]
        elif month <= 9:
            quarters = [f"{year}0630", f"{year}0331", f"{year-1}1231", f"{year-1}0930"]
        else:
            quarters = [f"{year}0930", f"{year}0630", f"{year}0331", f"{year-1}1231"]

        for q in quarters:
            try:
                df = await asyncio.to_thread(ak.stock_hold_num_cninfo, date=q)
                row = df[df["证券代码"].astype(str).str.strip() == code.strip()]
                if not row.empty:
                    r = row.iloc[0]
                    results.append({
                        "date": str(r.get("变动日期", q)),
                        "shareholders": _safe_int(r.get("本期股东人数", 0)),
                        "prev_shareholders": _safe_int(r.get("上期股东人数", 0)),
                        "change_ratio": round(_safe_float(r.get("股东人数增幅", 0)), 2),
                        "avg_hold": _safe_int(r.get("本期人均持股数量", 0)),
                    })
            except Exception:
                continue

        # 筹码集中度趋势
        if len(results) >= 2:
            recent = results[0]["shareholders"]
            prev = results[-1]["shareholders"]
            if prev > 0:
                trend = "集中" if recent < prev else "分散"
                change_pct = round((recent - prev) / prev * 100, 2)
            else:
                trend = "不变"
                change_pct = 0
        else:
            trend = "数据不足"
            change_pct = 0

        return {
            "code": code,
            "trend": trend,
            "change_pct": change_pct,
            "history": results,
            "time": datetime.now().isoformat(),
        }
    except Exception as e:
        logger.error(f"股东户数获取失败: {e}")
        return {"error": str(e), "history": []}


# ─── 3. 限售解禁 ───

@router.get("/lockup-expiry")
async def get_lockup_expiry(
    days: int = Query(30, ge=1, le=365, description="未来N天"),
):
    """限售解禁日历"""
    try:
        import akshare as ak
        today = datetime.now()
        start = today.strftime("%Y%m%d")
        end = (today + timedelta(days=days)).strftime("%Y%m%d")

        df = await asyncio.to_thread(
            ak.stock_restricted_release_summary_em,
            symbol="全部股票", start_date=start, end_date=end,
        )
        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            result = []
            total_value = 0.0
            for r in records:
                val = _safe_float(r.get("实际解禁市值", 0))
                result.append({
                    "date": str(r.get("解禁时间", "")),
                    "stock_count": _safe_int(r.get("当日解禁股票家数", 0)),
                    "unlock_shares": _safe_float(r.get("解禁数量", 0)),
                    "unlock_value": val,
                    "actual_shares": _safe_float(r.get("实际解禁数量", 0)),
                    "index_level": _safe_float(r.get("沪深300指数", 0)),
                    "index_change": _safe_float(r.get("沪深300指数涨跌幅", 0)),
                })
                total_value += val
            return {
                "upcoming": result,
                "total_value": round(total_value, 2),
                "days": days,
                "time": datetime.now().isoformat(),
            }
        return {"upcoming": []}
    except Exception as e:
        logger.error(f"限售解禁数据获取失败: {e}")
        return {"error": str(e), "upcoming": []}


# ─── 4. 大宗交易 ───

@router.get("/block-trades")
async def get_block_trades(
    date: str = Query(None, description="日期 YYYYMMDD"),
):
    """大宗交易数据"""
    try:
        import akshare as ak
        trade_date = date or datetime.now().strftime("%Y%m%d")
        # 往前推2天以防周末
        end_date = trade_date
        start_date = (datetime.strptime(trade_date, "%Y%m%d") - timedelta(days=3)).strftime("%Y%m%d")

        df = await asyncio.to_thread(
            ak.stock_dzjy_mrtj, start_date=start_date, end_date=end_date,
        )
        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            result = []
            for r in records:
                # 只保留目标日期的数据
                if str(r.get("交易日期", "")) == trade_date or not date:
                    result.append({
                        "code": str(r.get("证券代码", "")),
                        "name": str(r.get("证券简称", "")),
                        "price": _safe_float(r.get("成交价", 0)),
                        "close_price": _safe_float(r.get("收盘价", 0)),
                        "premium": round(_safe_float(r.get("折溢率", 0)), 4),
                        "volume": _safe_float(r.get("成交总量", 0)),
                        "amount": _safe_float(r.get("成交总额", 0)),
                        "trades_count": _safe_int(r.get("成交笔数", 0)),
                        "change_pct": _safe_float(r.get("涨跌幅", 0)),
                    })
            if not result and not date:
                result = [
                    {
                        "code": str(r.get("证券代码", "")),
                        "name": str(r.get("证券简称", "")),
                        "price": _safe_float(r.get("成交价", 0)),
                        "close_price": _safe_float(r.get("收盘价", 0)),
                        "premium": round(_safe_float(r.get("折溢率", 0)), 4),
                        "volume": _safe_float(r.get("成交总量", 0)),
                        "amount": _safe_float(r.get("成交总额", 0)),
                        "trades_count": _safe_int(r.get("成交笔数", 0)),
                        "change_pct": _safe_float(r.get("涨跌幅", 0)),
                    }
                    for r in records[-50:]
                ]
            return {
                "date": trade_date,
                "trades": result,
                "total_count": len(result),
                "time": datetime.now().isoformat(),
            }
        return {"date": trade_date, "trades": []}
    except Exception as e:
        logger.error(f"大宗交易数据获取失败: {e}")
        return {"error": str(e), "trades": []}


# ─── 5. 分红送转 ───

@router.get("/dividends")
async def get_dividends(
    code: str = Query(None, description="股票代码（可选）"),
    year: str = Query(None, description="年份"),
):
    """分红送转数据"""
    try:
        import akshare as ak
        if code:
            code_clean = code.replace("sz", "").replace("sh", "")
            df = await asyncio.to_thread(
                ak.stock_history_dividend_detail, symbol=code_clean, indicator="分红"
            )
        else:
            df = await asyncio.to_thread(ak.stock_dividend_cninfo)

        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            result = []
            for r in records[:50]:
                result.append({
                    "code": str(r.get("代码", r.get("证券代码", code or ""))),
                    "name": str(r.get("名称", r.get("证券简称", ""))),
                    "ex_date": str(r.get("除权日", r.get("除权除息日", ""))),
                    "record_date": str(r.get("股权登记日", "")),
                    "pay_date": str(r.get("派息日", "")),
                    "cash_div": _safe_float(r.get("派息比例", r.get("每股派息", 0))),
                    "bonus_ratio": _safe_float(r.get("送股比例", 0)),
                    "transfer_ratio": _safe_float(r.get("转增比例", 0)),
                    "dividend_type": str(r.get("分红类型", "")),
                    "description": str(r.get("实施方案分红说明", "")),
                })
            # 计算股息率（如果每股派息和最新价都有）
            return {"dividends": result, "time": datetime.now().isoformat()}
        return {"dividends": []}
    except Exception as e:
        logger.error(f"分红数据获取失败: {e}")
        return {"error": str(e), "dividends": []}


# ─── 6. 概念板块 ───

@router.get("/concept-boards")
async def get_concept_boards():
    """概念板块行情"""
    try:
        import akshare as ak
        df = await asyncio.to_thread(ak.stock_board_concept_name_em)
        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            result = []
            for r in records[:50]:
                result.append({
                    "name": str(r.get("板块名称", "")),
                    "code": str(r.get("板块代码", "")),
                    "change": _safe_float(r.get("最新价", 0)),
                    "volume": _safe_float(r.get("成交量", 0)),
                    "turnover": _safe_float(r.get("换手率", 0)),
                    "leading_stock": str(r.get("领涨股", "")),
                })
            result.sort(key=lambda x: x.get("change", 0), reverse=True)
            return {
                "boards": result,
                "top_gainers": [b for b in result if b["change"] > 0][:10],
                "top_losers": [b for b in result if b["change"] < 0][:10],
                "time": datetime.now().isoformat(),
            }
        return {"boards": []}
    except Exception as e:
        logger.error(f"概念板块数据获取失败: {e}")
        return {"error": str(e), "boards": []}


@router.get("/concept-boards/{board_code}/stocks")
async def get_concept_board_stocks(board_code: str):
    """概念板块成分股"""
    try:
        import akshare as ak
        df = await asyncio.to_thread(ak.stock_board_concept_cons_em, symbol=board_code)
        if hasattr(df, 'to_dict'):
            records = df.to_dict(orient="records")
            result = []
            for r in records[:50]:
                result.append({
                    "code": str(r.get("代码", "")),
                    "name": str(r.get("名称", "")),
                    "price": _safe_float(r.get("最新价", 0)),
                    "change": _safe_float(r.get("涨跌幅", 0)),
                    "volume": _safe_float(r.get("成交量", 0)),
                })
            return {"board_code": board_code, "stocks": result, "total": len(records)}
        return {"board_code": board_code, "stocks": []}
    except Exception as e:
        return {"error": str(e), "stocks": []}
