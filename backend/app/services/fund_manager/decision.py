"""
投资决策引擎 — 多维度评分、股票池管理、仓位计算、买卖信号
"""
import asyncio
import logging
from datetime import datetime
from typing import Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class InvestmentDecisionEngine:
    """AI投资决策引擎"""

    def __init__(self):
        self.stock_pool: dict = {
            "core": [],      # 核心池
            "watch": [],     # 观察池
            "eliminated": [],# 淘汰池
        }
        self.decision_log: list = []

    # ─── 1. 综合评分模型 ───

    async def score_stock(self, code: str, name: str = "", market: str = "A") -> dict:
        """多维度综合评分：基本面40% + 技术面30% + 消息面20% + 宏观面10%"""
        scores = {}

        # 1.1 基本面评分 (40%)
        fundamental_score = await self._score_fundamental(code, market)
        scores["fundamental"] = fundamental_score

        # 1.2 技术面评分 (30%)
        technical_score = await self._score_technical(code, market)
        scores["technical"] = technical_score

        # 1.3 消息面评分 (20%)
        news_score = await self._score_news(code, name, market)
        scores["news"] = news_score

        # 1.4 宏观面评分 (10%)
        macro_score = await self._score_macro()
        scores["macro"] = macro_score

        # 加权综合
        composite = (
            fundamental_score.get("score", 50) * 0.4 +
            technical_score.get("score", 50) * 0.3 +
            news_score.get("score", 50) * 0.2 +
            macro_score.get("score", 50) * 0.1
        )

        # 信号判断
        if composite >= 75:
            signal = "strong_buy"
        elif composite >= 60:
            signal = "buy"
        elif composite >= 45:
            signal = "hold"
        elif composite >= 30:
            signal = "reduce"
        else:
            signal = "sell"

        return {
            "code": code,
            "name": name,
            "market": market,
            "composite_score": round(composite, 1),
            "signal": signal,
            "scores": scores,
            "time": datetime.now().isoformat(),
        }

    async def _score_fundamental(self, code: str, market: str) -> dict:
        """基本面评分（PE/PB/ROE/毛利率/负债率/增长率）"""
        score = 50
        details = {}
        try:
            from app.services.scrapers.a_share import AShareScraper
            from app.services.scrapers.us_stock import USStockScraper
            from app.services.scrapers.hk_stock import HKStockScraper

            scraper = {"A": AShareScraper(), "US": USStockScraper(), "HK": HKStockScraper()}.get(market)
            if not scraper:
                return {"score": 50, "details": {}, "status": "unsupported_market"}

            fin = await scraper.get_financial_data(code)
            if not fin or "error" in fin:
                return {"score": 50, "details": {}, "status": "no_data"}

            # PE评分：低PE高分
            pe = float(fin.get("pe", 0) or 0)
            if 0 < pe < 15:
                details["pe"] = {"value": pe, "grade": "A", "sub_score": 85}
                score += 17
            elif 15 <= pe < 25:
                details["pe"] = {"value": pe, "grade": "B", "sub_score": 70}
                score += 12
            elif 25 <= pe < 40:
                details["pe"] = {"value": pe, "grade": "C", "sub_score": 50}
                score += 0
            elif pe >= 40:
                details["pe"] = {"value": pe, "grade": "D", "sub_score": 30}
                score -= 10
            else:
                details["pe"] = {"value": pe, "grade": "N/A"}

            # ROE评分
            roe = float(fin.get("roe", 0) or 0)
            if roe > 20:
                details["roe"] = {"value": roe, "grade": "A", "sub_score": 90}
                score += 18
            elif roe > 10:
                details["roe"] = {"value": roe, "grade": "B", "sub_score": 70}
                score += 10
            elif roe > 5:
                details["roe"] = {"value": roe, "grade": "C", "sub_score": 50}
            else:
                details["roe"] = {"value": roe, "grade": "D", "sub_score": 30}
                score -= 8

            # 负债率评分
            debt = float(fin.get("debt_ratio", 50) or 50)
            if debt < 30:
                details["debt"] = {"value": debt, "grade": "A", "sub_score": 80}
                score += 10
            elif debt < 60:
                details["debt"] = {"value": debt, "grade": "B", "sub_score": 60}
                score += 3
            else:
                details["debt"] = {"value": debt, "grade": "D", "sub_score": 25}
                score -= 12

            # 营收增长率
            rev_growth = float(fin.get("revenue_growth", 0) or 0)
            if rev_growth > 20:
                details["growth"] = {"value": rev_growth, "grade": "A", "sub_score": 85}
                score += 15
            elif rev_growth > 5:
                details["growth"] = {"value": rev_growth, "grade": "B", "sub_score": 65}
                score += 5
            else:
                details["growth"] = {"value": rev_growth, "grade": "C", "sub_score": 40}
                score -= 3

            score = max(0, min(100, score))
            return {"score": score, "details": details, "status": "ok"}
        except Exception as e:
            logger.error(f"基本面评分失败 {code}: {e}")
            return {"score": 50, "details": {}, "status": f"error: {e}"}

    async def _score_technical(self, code: str, market: str) -> dict:
        """技术面评分（趋势/动量/成交量/波动）"""
        try:
            from app.services.scrapers.a_share import AShareScraper
            from app.services.scrapers.us_stock import USStockScraper
            from app.services.scrapers.hk_stock import HKStockScraper

            scraper = {"A": AShareScraper(), "US": USStockScraper(), "HK": HKStockScraper()}.get(market)
            if not scraper:
                return {"score": 50, "details": {}, "status": "unsupported"}

            hist = await scraper.get_historical_prices(code, period="3m")
            if not hist or len(hist) < 50:
                return {"score": 50, "details": {}, "status": "insufficient_data"}

            prices = [float(h.get("close", 0)) for h in hist]
            volumes = [float(h.get("volume", 0)) for h in hist]
            highs = [float(h.get("high", 0)) for h in hist]
            lows = [float(h.get("low", 0)) for h in hist]

            from app.utils.financial_math import (
                calculate_ma, calculate_rsi, calculate_macd,
                calculate_bollinger, calculate_dmi
            )

            score = 50
            details = {}

            # RSI
            rsi_vals = calculate_rsi(prices, 14)
            rsi = rsi_vals[-1] if rsi_vals else 50
            details["rsi"] = round(rsi, 1)
            if 30 <= rsi <= 70:
                score += 8
            elif rsi < 30:
                score += 12  # 超卖反弹机会
            else:
                score -= 10  # 超买

            # MACD
            macd_data = calculate_macd(prices)
            if macd_data["macd"] and macd_data["signal"]:
                macd_val = macd_data["macd"][-1]
                signal_val = macd_data["signal"][-1]
                hist_val = macd_data["histogram"][-1]
                details["macd"] = round(macd_val, 3)
                details["macd_signal"] = round(signal_val, 3)
                if hist_val > 0:
                    score += 8
                else:
                    score -= 5

            # 均线趋势
            if len(prices) >= 20:
                ma5 = sum(prices[-5:]) / 5
                ma20 = sum(prices[-20:]) / 20
                details["ma5"] = round(ma5, 2)
                details["ma20"] = round(ma20, 2)
                if ma5 > ma20:
                    score += 10
                else:
                    score -= 6
                # 当前价格 vs MA20
                if prices[-1] > ma20:
                    score += 5
                else:
                    score -= 3

            # 布林带
            boll = calculate_bollinger(prices, 20)
            if boll["lower"] and boll["upper"]:
                bb_low = boll["lower"][-1]
                bb_up = boll["upper"][-1]
                bb_mid = boll["middle"][-1]
                details["boll_width"] = round((bb_up - bb_low) / bb_mid * 100, 1)
                if prices[-1] <= bb_low:
                    score += 10  # 下轨超卖
                elif prices[-1] >= bb_up:
                    score -= 8  # 上轨超买

            # DMI
            dmi = calculate_dmi(highs, lows, prices, 14)
            if dmi["adx"] and dmi["pdi"] and dmi["mdi"]:
                adx = dmi["adx"][-1]
                pdi = dmi["pdi"][-1]
                mdi = dmi["mdi"][-1]
                details["adx"] = round(adx, 1)
                if adx > 25 and pdi > mdi:
                    score += 8
                elif adx > 25 and mdi > pdi:
                    score -= 8

            score = max(0, min(100, score))
            return {"score": score, "details": details, "status": "ok"}
        except Exception as e:
            logger.error(f"技术面评分失败 {code}: {e}")
            return {"score": 50, "details": {}, "status": f"error: {e}"}

    async def _score_news(self, code: str, name: str, market: str) -> dict:
        """消息面评分"""
        try:
            from .intelligence import intelligence
            sentiment = await intelligence.news_sentiment(code, name, market)
            s_score = sentiment.get("score", 0)
            # 映射到0-100
            score = 50 + s_score * 40  # -1→10, 0→50, +1→90
            score = max(0, min(100, score))
            return {"score": round(score, 1), "sentiment": sentiment.get("sentiment"),
                    "details": sentiment}
        except Exception as e:
            return {"score": 50, "status": f"error: {e}"}

    async def _score_macro(self) -> dict:
        """宏观面评分"""
        try:
            from .intelligence import intelligence
            macro = await intelligence.macro_tracker()
            condition = macro.get("condition", "neutral")
            score_map = {"favorable": 70, "neutral": 50, "unfavorable": 30}
            return {"score": score_map.get(condition, 50), "condition": condition,
                    "details": macro.get("summary", "")}
        except Exception:
            return {"score": 50, "status": "unavailable"}

    # ─── 2. 股票池管理 ───

    def manage_pool(self, code: str, name: str, score_result: dict) -> dict:
        """根据评分自动管理股票池"""
        composite = score_result.get("composite_score", 50)
        signal = score_result.get("signal", "hold")

        action = "keep"
        target_pool = None

        if composite >= 70:
            target_pool = "core"
            if code not in [s["code"] for s in self.stock_pool["core"]]:
                action = "promote_to_core"
        elif composite >= 50:
            target_pool = "watch"
            if code not in [s["code"] for s in self.stock_pool["watch"]]:
                action = "add_to_watch"
        else:
            target_pool = "eliminated"
            action = "eliminate"

        # 执行移动
        for pool_name in ["core", "watch", "eliminated"]:
            self.stock_pool[pool_name] = [
                s for s in self.stock_pool[pool_name] if s["code"] != code
            ]

        if target_pool:
            self.stock_pool[target_pool].append({
                "code": code, "name": name,
                "score": composite, "signal": signal,
                "updated": datetime.now().isoformat()
            })

        return {
            "code": code, "name": name, "action": action,
            "target_pool": target_pool, "score": composite,
            "pools": {k: len(v) for k, v in self.stock_pool.items()},
        }

    def get_pools(self) -> dict:
        """获取当前股票池"""
        return {
            "core": self.stock_pool["core"],
            "watch": self.stock_pool["watch"],
            "eliminated": self.stock_pool["eliminated"][:20],
            "summary": {k: len(v) for k, v in self.stock_pool.items()},
        }

    # ─── 3. 仓位计算 ───

    def calculate_position_size(
        self,
        capital: float,
        score: float,
        volatility: float = 0.02,
        win_prob: float = 0.55,
        risk_per_trade: float = 0.02,
        method: str = "kelly"
    ) -> dict:
        """仓位计算：凯利公式/风险平价/等权重/波动率倒数"""
        results = {}

        # 凯利公式
        if method in ("kelly", "all"):
            b = 2.0  # 盈亏比
            p = min(0.7, max(0.1, win_prob))
            q = 1 - p
            kelly_f = (b * p - q) / b
            kelly_f = max(0.05, min(0.4, kelly_f))  # 半凯利
            kelly_size = capital * kelly_f
            results["kelly"] = {
                "ratio": round(kelly_f * 100, 1),
                "amount": round(kelly_size, 2),
                "formula": f"f* = (b*p - q) / b = ({b}*{p:.2f} - {q:.2f}) / {b}",
            }

        # 风险平价 (等风险贡献)
        if method in ("risk_parity", "all"):
            rp_ratio = 0.15  # 默认单只15%
            results["risk_parity"] = {
                "ratio": round(rp_ratio * 100, 1),
                "amount": round(capital * rp_ratio, 2),
            }

        # 等权重
        if method in ("equal_weight", "all"):
            n = max(1, len(self.stock_pool["core"]) + len(self.stock_pool["watch"]))
            eq_ratio = min(0.25, 1.0 / max(n, 4))
            results["equal_weight"] = {
                "ratio": round(eq_ratio * 100, 1),
                "amount": round(capital * eq_ratio, 2),
            }

        # 波动率倒数
        if method in ("inverse_vol", "all"):
            target_vol = 0.15
            iv_ratio = min(0.3, target_vol / max(volatility, 0.005))
            results["inverse_volatility"] = {
                "ratio": round(iv_ratio * 100, 1),
                "amount": round(capital * iv_ratio, 2),
            }

        return {
            "capital": capital,
            "volatility": volatility,
            "scores": results,
            "recommended": results.get(method, results.get("kelly", {})),
        }

    # ─── 4. 止损止盈策略 ───

    def calculate_stop_loss_take_profit(
        self, entry_price: float, atr: float = 0, volatility: float = 0.02
    ) -> dict:
        """计算止损止盈位"""
        if atr <= 0:
            atr = entry_price * volatility

        return {
            "entry_price": entry_price,
            "atr": round(atr, 2),
            "stop_loss": {
                "trailing_stop": round(entry_price * 0.93, 2),     # -7%
                "hard_stop": round(entry_price * 0.90, 2),         # -10%
                "atr_stop": round(entry_price - 3 * atr, 2),       # -3ATR
                "time_stop_days": 20,                               # 20天不涨止损
            },
            "take_profit": {
                "target_1": round(entry_price * 1.10, 2),          # +10%
                "target_2": round(entry_price * 1.20, 2),          # +20%
                "target_3": round(entry_price * 1.30, 2),          # +30%
            },
        }

    # ─── 5. 投资建议生成 ───
    async def generate_recommendation(self, code: str, name: str = "", market: str = "A",
                                       capital: float = 100000) -> dict:
        """综合评分 + 仓位 + 止损止盈 = 完整投资建议"""
        scoring = await self.score_stock(code, name, market)
        pool_action = self.manage_pool(code, name, scoring)

        position = self.calculate_position_size(
            capital=capital,
            score=scoring["composite_score"],
            win_prob=0.5 + (scoring["composite_score"] - 50) / 100,
        )

        # 获取ATR用于止损
        atr_val = 0
        try:
            from app.services.scrapers.a_share import AShareScraper
            hist = await AShareScraper().get_historical_prices(code, period="1m")
            if hist and len(hist) >= 14:
                highs = [float(h.get("high", 0)) for h in hist[-14:]]
                lows = [float(h.get("low", 0)) for h in hist[-14:]]
                closes = [float(h.get("close", 0)) for h in hist[-14:]]
                tr_sum = 0
                for i in range(1, len(closes)):
                    tr = max(highs[i] - lows[i], abs(highs[i] - closes[i-1]), abs(lows[i] - closes[i-1]))
                    tr_sum += tr
                atr_val = tr_sum / (len(closes) - 1)
        except Exception:
            pass

        entry_price = scoring.get("scores", {}).get("technical", {}).get("details", {}).get("ma5", 0)
        if not entry_price:
            entry_price = 10
        sltp = self.calculate_stop_loss_take_profit(entry_price, atr_val)

        self.decision_log.append({
            "time": datetime.now().isoformat(),
            "code": code, "name": name,
            "signal": scoring["signal"],
            "score": scoring["composite_score"],
        })

        return {
            **scoring,
            "pool_action": pool_action,
            "position": position,
            "risk_management": sltp,
            "summary": self._format_recommendation(scoring, position, sltp),
        }

    def _format_recommendation(self, scoring: dict, position: dict, sltp: dict) -> str:
        signal_text = {
            "strong_buy": "强烈买入", "buy": "买入", "hold": "持有",
            "reduce": "减持", "sell": "卖出"
        }
        s = signal_text.get(scoring["signal"], "观望")
        rec = position.get("recommended", {})
        return (
            f"【{scoring.get('name', '') or scoring.get('code', '')}】综合评分{scoring['composite_score']}分 → {s}；"
            f"建议仓位{rec.get('ratio', 'N/A')}%（约{rec.get('amount', 'N/A')}元）；"
            f"止损{sltp['stop_loss']['hard_stop']} / 止盈{sltp['take_profit']['target_1']}"
        )

    def get_decision_log(self, limit: int = 50) -> list:
        return self.decision_log[-limit:]


# 全局实例
engine = InvestmentDecisionEngine()
