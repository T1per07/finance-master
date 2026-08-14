"""
高级分析工具 — DCF/DDM估值 + 筹码分布 + 可转债 + ETF
"""
import asyncio
import logging
import math
from datetime import datetime

logger = logging.getLogger(__name__)


class AdvancedAnalyzer:
    """高级分析工具集"""

    # ─── DCF 两阶段估值模型 ───
    def dcf_valuation(
        self,
        free_cash_flow: float,
        growth_rate: float = 0.10,
        terminal_growth: float = 0.03,
        wacc: float = 0.09,
        high_growth_years: int = 5,
        shares_outstanding: float = 1.0,
        net_debt: float = 0,
    ) -> dict:
        """
        两阶段DCF估值
        Stage 1: 高增长期 (high_growth_years年)
        Stage 2: 永续增长期 (terminal_growth)
        """
        fcf = free_cash_flow
        if fcf <= 0:
            return {"error": "自由现金流必须大于0", "fair_value": 0}

        # 参数校验：永续增长率必须小于折现率（否则终值无意义/除零）
        if wacc <= terminal_growth:
            return {
                "error": f"折现率 WACC ({wacc:.1%}) 必须大于永续增长率 ({terminal_growth:.1%})",
                "fair_value": 0
            }

        # Stage 1: 逐年折现高增长期现金流
        pv_stage1 = 0
        stage1_cashflows = []
        for year in range(1, high_growth_years + 1):
            fcf *= (1 + growth_rate)
            pv = fcf / ((1 + wacc) ** year)
            pv_stage1 += pv
            stage1_cashflows.append({"year": year, "fcf": round(fcf, 2), "pv": round(pv, 2)})

        # Stage 2: 永续增长终端价值（wacc > terminal_growth 已保证）
        terminal_fcf = fcf * (1 + terminal_growth)
        terminal_value = terminal_fcf / (wacc - terminal_growth)
        pv_terminal = terminal_value / ((1 + wacc) ** high_growth_years)

        enterprise_value = pv_stage1 + pv_terminal
        equity_value = enterprise_value - net_debt
        fair_value_per_share = equity_value / shares_outstanding if shares_outstanding > 0 else 0

        # 敏感性分析: WACC vs 永续增长率
        sensitivity = []
        wacc_range = [wacc - 0.02, wacc - 0.01, wacc, wacc + 0.01, wacc + 0.02]
        tgr_range = [terminal_growth - 0.01, terminal_growth - 0.005, terminal_growth, terminal_growth + 0.005, terminal_growth + 0.01]
        for w in wacc_range:
            if w <= 0.03:
                continue
            row = {"wacc": round(w * 100, 1), "values": []}
            for tg in tgr_range:
                if tg >= w:
                    row["values"].append(None)
                    continue
                fcf2 = free_cash_flow
                pv1 = 0
                for y in range(1, high_growth_years + 1):
                    fcf2 *= (1 + growth_rate)
                    pv1 += fcf2 / ((1 + w) ** y)
                tv = fcf2 * (1 + tg) / (w - tg)
                pvt = tv / ((1 + w) ** high_growth_years)
                ev = pv1 + pvt
                eq = ev - net_debt
                fv = eq / shares_outstanding if shares_outstanding > 0 else 0
                row["values"].append(round(fv, 2))
            sensitivity.append(row)

        return {
            "model": "DCF两阶段",
            "params": {
                "free_cash_flow": free_cash_flow,
                "growth_rate": f"{growth_rate:.1%}",
                "terminal_growth": f"{terminal_growth:.1%}",
                "wacc": f"{wacc:.1%}",
                "high_growth_years": high_growth_years,
                "shares_outstanding_m": shares_outstanding,
                "net_debt": net_debt,
            },
            "stage1_cashflows": stage1_cashflows,
            "pv_stage1": round(pv_stage1, 2),
            "terminal_value": round(terminal_value, 2),
            "pv_terminal": round(pv_terminal, 2),
            "enterprise_value": round(enterprise_value, 2),
            "equity_value": round(equity_value, 2),
            "fair_value_per_share": round(fair_value_per_share, 2),
            "sensitivity": sensitivity,
            "time": datetime.now().isoformat(),
        }

    # ─── DDM 股利贴现模型 ───
    def ddm_valuation(
        self,
        dividend_per_share: float,
        growth_rate: float = 0.08,
        terminal_growth: float = 0.03,
        required_return: float = 0.10,
        high_growth_years: int = 5,
        payout_ratio: float = 0.40,
        eps: float = 0,
    ) -> dict:
        """多阶段DDM估值"""
        dps = dividend_per_share
        if dps <= 0:
            return {"error": "每股股利必须大于0", "fair_value": 0}

        # 参数校验：永续增长率必须小于要求回报率
        if required_return <= terminal_growth:
            return {
                "error": f"要求回报率 ({required_return:.1%}) 必须大于永续增长率 ({terminal_growth:.1%})",
                "fair_value": 0
            }

        # Stage 1: 高增长期
        pv_stage1 = 0
        stage1_divs = []
        for year in range(1, high_growth_years + 1):
            dps *= (1 + growth_rate)
            pv = dps / ((1 + required_return) ** year)
            pv_stage1 += pv
            stage1_divs.append({"year": year, "dps": round(dps, 3), "pv": round(pv, 3)})

        # Stage 2: 永续（required_return > terminal_growth 已保证）
        terminal_dps = dps * (1 + terminal_growth)
        terminal_value = terminal_dps / (required_return - terminal_growth)
        pv_terminal = terminal_value / ((1 + required_return) ** high_growth_years)

        fair_value = pv_stage1 + pv_terminal

        # 基于EPS的合理PE推算
        implied_pe = fair_value / eps if eps > 0 else 0
        dividend_yield = dividend_per_share / fair_value * 100 if fair_value > 0 else 0

        return {
            "model": "DDM多阶段",
            "params": {
                "dividend_per_share": dividend_per_share,
                "growth_rate": f"{growth_rate:.1%}",
                "terminal_growth": f"{terminal_growth:.1%}",
                "required_return": f"{required_return:.1%}",
                "high_growth_years": high_growth_years,
                "eps": eps,
                "payout_ratio": f"{payout_ratio:.1%}",
            },
            "stage1_dividends": stage1_divs,
            "pv_stage1": round(pv_stage1, 2),
            "terminal_value": round(terminal_value, 2),
            "pv_terminal": round(pv_terminal, 2),
            "fair_value": round(fair_value, 2),
            "implied_pe": round(implied_pe, 1),
            "dividend_yield_pct": round(dividend_yield, 2),
            "time": datetime.now().isoformat(),
        }

    # ─── 筹码分布分析 ───
    async def chip_distribution(self, code: str, market: str = "A") -> dict:
        """筹码分布与成本集中度分析"""
        try:
            import akshare as ak

            code_clean = code.replace("sz", "").replace("sh", "").replace("SZ", "").replace("SH", "")
            # 获取历史K线计算筹码分布
            if market == "A":
                symbol = code_clean
                df = await asyncio.to_thread(ak.stock_zh_a_hist, symbol=symbol, period="daily", adjust="qfq")
            else:
                return {"error": "仅支持A股筹码分析", "code": code}

            if df is None or df.empty:
                return {"error": "无法获取历史数据", "code": code}

            closes = df["收盘"].tolist()[-250:]  # 近250个交易日
            volumes = df["成交量"].tolist()[-250:]

            if not closes:
                return {"error": "无数据", "code": code}

            current_price = closes[-1]

            # 将价格区间分10档，计算每档成交量加权
            price_min, price_max = min(closes), max(closes)
            if price_max == price_min:
                return {"error": "价格无变化", "code": code}

            bins = 15
            bin_width = (price_max - price_min) / bins
            total_vol = sum(volumes)
            distribution = []
            for i in range(bins):
                lo = price_min + i * bin_width
                hi = lo + bin_width
                # 最后一档包含最高价（修复最高价样本被丢弃）
                if i == bins - 1:
                    hi = price_max + 1e-9
                vol_sum = 0
                for p, v in zip(closes, volumes):
                    if lo <= p < hi:
                        vol_sum += v
                pct = vol_sum / total_vol * 100 if total_vol > 0 else 0
                distribution.append({
                    "price_low": round(lo, 2),
                    "price_high": round(hi, 2),
                    "volume_pct": round(pct, 1),
                })

            # 成本集中度: 获利盘比例 — 按成交量加权（修复按天数占比的错误口径）
            profit_vol = sum(v for p, v in zip(closes, volumes) if p <= current_price)
            profit_ratio = profit_vol / total_vol * 100 if total_vol > 0 else 0

            # 压力位/支撑位 (筹码密集区)
            sorted_dist = sorted(distribution, key=lambda x: x["volume_pct"], reverse=True)
            resistance = []
            support = []
            for d in sorted_dist[:3]:
                price_mid = (d["price_high"] + d["price_low"]) / 2
                if price_mid > current_price:
                    resistance.append({"price": round(price_mid, 2), "volume_pct": d["volume_pct"]})
                else:
                    support.append({"price": round(price_mid, 2), "volume_pct": d["volume_pct"]})

            # 平均成本
            total_cost_volume = sum(p * v for p, v in zip(closes, volumes))
            avg_cost = total_cost_volume / total_vol if total_vol > 0 else current_price
            cost_position = (current_price / avg_cost - 1) * 100 if avg_cost > 0 else 0

            return {
                "code": code,
                "current_price": round(current_price, 2),
                "avg_cost": round(avg_cost, 2),
                "cost_position_pct": round(cost_position, 1),
                "profit_ratio_pct": round(profit_ratio, 1),
                "distribution": distribution,
                "resistance_levels": resistance,
                "support_levels": support,
                "time": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"筹码分布分析失败: {e}")
            return {"error": str(e), "code": code}

    # ─── 可转债数据 ───
    async def convertible_bonds(self, keyword: str = "", sort_by: str = "溢价率", limit: int = 50) -> dict:
        """可转债行情数据"""
        try:
            import akshare as ak
            df = await asyncio.to_thread(ak.bond_cb_jsl, cookie="")
            if df is None or df.empty:
                return {"bonds": [], "total": 0}

            records = df.to_dict(orient="records")
            result = []
            for r in records:
                bond = {
                    "code": str(r.get("bond_id", r.get("代码", ""))),
                    "name": str(r.get("bond_nm", r.get("名称", ""))),
                    "price": float(r.get("price", r.get("现价", 0)) or 0),
                    "premium_rt": float(r.get("premium_rt", r.get("溢价率", 0)) or 0),
                    "stock_code": str(r.get("stock_id", r.get("正股代码", ""))),
                    "stock_name": str(r.get("stock_nm", r.get("正股名称", ""))),
                    "convert_price": float(r.get("convert_price", r.get("转股价", 0)) or 0),
                    "convert_value": float(r.get("convert_value", r.get("转股价值", 0)) or 0),
                    "rating": str(r.get("rating", r.get("评级", ""))),
                    "maturity_dt": str(r.get("maturity_dt", r.get("到期日", ""))),
                    "volume": float(r.get("volume", r.get("成交量", 0)) or 0),
                    "ytm_rt": float(r.get("ytm_rt", r.get("到期收益率", 0)) or 0),
                }
                if keyword:
                    kw = keyword.lower()
                    if kw in bond["code"].lower() or kw in bond["name"].lower() or kw in bond["stock_code"].lower() or kw in bond["stock_name"].lower():
                        result.append(bond)
                else:
                    result.append(bond)

            # 排序
            if sort_by == "溢价率":
                result.sort(key=lambda x: abs(x["premium_rt"]) if x["premium_rt"] else 999)
            elif sort_by == "价格":
                result.sort(key=lambda x: x["price"], reverse=True)
            elif sort_by == "成交量":
                result.sort(key=lambda x: x["volume"], reverse=True)

            result = result[:limit]
            return {
                "bonds": result,
                "total": len(result),
                "time": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"可转债数据获取失败: {e}")
            return {"error": str(e), "bonds": []}

    # ─── ETF 数据 ───
    async def etf_data(self, keyword: str = "", etf_type: str = "all", sort_by: str = "成交额", limit: int = 50) -> dict:
        """ETF行情数据"""
        try:
            import akshare as ak
            df = await asyncio.to_thread(ak.fund_etf_category_sina, symbol="ETF基金")
            if df is None or df.empty:
                return {"etfs": [], "total": 0}

            records = df.to_dict(orient="records")
            result = []
            type_keywords = {
                "index": ["指数", "300", "500", "1000", "创业板", "科创", "上证", "深证", "沪深", "中证"],
                "sector": ["行业", "板块", "消费", "医药", "科技", "芯片", "新能源", "军工", "银行", "证券", "地产"],
                "bond": ["债", "债券", "国债", "企业债"],
                "commodity": ["黄金", "白银", "原油", "商品"],
                "overseas": ["恒生", "港股", "纳斯达克", "标普", "道指", "德国", "日本", "海外"],
            }

            for r in records:
                name = str(r.get("name", r.get("基金简称", "")))
                code = str(r.get("symbol", r.get("代码", "")))
                etf = {
                    "code": code,
                    "name": name,
                    "price": float(r.get("trade", r.get("最新价", 0)) or 0),
                    "change": float(r.get("pricechange", r.get("涨跌额", 0)) or 0),
                    "change_pct": float(r.get("changepercent", r.get("涨跌幅", 0)) or 0),
                    "volume": float(r.get("volume", r.get("成交量", 0)) or 0),
                    "amount": float(r.get("amount", r.get("成交额", 0)) or 0),
                }

                # 类型筛选
                if etf_type != "all":
                    matched = False
                    for kw in type_keywords.get(etf_type, []):
                        if kw in name:
                            matched = True
                            break
                    if not matched:
                        continue

                # 关键词搜索
                if keyword:
                    kw = keyword.lower()
                    if kw not in name.lower() and kw not in code.lower():
                        continue

                result.append(etf)

            # 排序
            if sort_by == "成交额":
                result.sort(key=lambda x: x["amount"], reverse=True)
            elif sort_by == "涨跌幅":
                result.sort(key=lambda x: x["change_pct"], reverse=True)
            elif sort_by == "成交量":
                result.sort(key=lambda x: x["volume"], reverse=True)

            result = result[:limit]

            # 统计
            if result:
                gainers = sum(1 for e in result if e["change_pct"] > 0)
                avg_change = sum(e["change_pct"] for e in result) / len(result)
            else:
                gainers = 0
                avg_change = 0

            return {
                "etfs": result,
                "total": len(result),
                "stats": {
                    "gainers": gainers,
                    "losers": len(result) - gainers,
                    "avg_change_pct": round(avg_change, 2),
                },
                "time": datetime.now().isoformat(),
            }
        except Exception as e:
            logger.error(f"ETF数据获取失败: {e}")
            return {"error": str(e), "etfs": []}


analyzer = AdvancedAnalyzer()
