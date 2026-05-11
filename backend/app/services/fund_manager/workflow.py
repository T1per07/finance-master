"""
每日自动工作流 — 盘前→盘中→收盘→晚间自动化
"""
import asyncio
import logging
from datetime import datetime, time
from typing import Optional

logger = logging.getLogger(__name__)


class DailyWorkflow:
    """AI基金经理每日自动工作流"""

    def __init__(self):
        self.workflow_log: list = []
        self.exec_mode: str = "suggestion"  # suggestion / semi_auto / full_auto
        self.max_position_ratio: float = 0.8
        self.max_single_ratio: float = 0.25
        self.max_drawdown_limit: float = 0.15
        self.max_daily_loss: float = 0.05

    # ─── 工作流 ───

    async def pre_market_briefing(self) -> dict:
        """08:00 盘前简报：隔夜美股/期货/汇率/重大新闻"""
        logger.info("执行盘前简报...")
        from .intelligence import intelligence

        global_market = await intelligence.global_market_linkage()

        # 隔夜美股表现
        us_info = global_market.get("us", {})
        hk_info = global_market.get("hk", {})
        fx_info = global_market.get("fx", {})
        impact = global_market.get("impact", "neutral")

        briefing = {
            "title": "盘前简报",
            "time": datetime.now().isoformat(),
            "session": "pre_market",
            "overnight_us": {
                "indices": us_info.get("indices", []),
                "summary": us_info.get("summary", "数据不可用"),
            } if isinstance(us_info, dict) else {"status": "unavailable"},
            "overnight_hk": {
                "indices": hk_info.get("indices", []),
                "summary": hk_info.get("summary", "数据不可用"),
            } if isinstance(hk_info, dict) else {"status": "unavailable"},
            "fx_rate": fx_info,
            "impact_on_a_share": impact,
            "key_points": [],
        }

        # 影响判断
        if impact == "positive":
            briefing["key_points"].append("隔夜美股走强，利好A股开盘")
        elif impact == "negative":
            briefing["key_points"].append("隔夜美股走弱，A股或承压")

        if isinstance(fx_info, dict) and fx_info.get("change", 0) > 0.1:
            briefing["key_points"].append("人民币升值，利好外资流入")
        elif isinstance(fx_info, dict) and fx_info.get("change", 0) < -0.1:
            briefing["key_points"].append("人民币贬值，注意外资流出风险")

        self._log("pre_market_briefing", "completed", f"影响判断: {impact}")
        return briefing

    async def auction_analysis(self) -> dict:
        """09:15 集合竞价分析"""
        logger.info("执行集合竞价分析...")
        try:
            from app.api.market import _get_cached_stocks
            stocks = await _get_cached_stocks()
            if not isinstance(stocks, list):
                return {"status": "no_data", "session": "auction"}

            # 找异动
            anomalies = []
            for s in stocks[:2000]:
                try:
                    chg = float(s.get("change", 0) or 0)
                    vol = float(s.get("volume", 0) or 0)
                    if abs(chg) >= 3 and vol > 0:
                        anomalies.append({
                            "code": s.get("code", ""),
                            "name": s.get("name", ""),
                            "change": chg,
                            "price": float(s.get("price", 0) or 0),
                        })
                except Exception:
                    continue

            anomalies.sort(key=lambda x: abs(x["change"]), reverse=True)

            return {
                "time": datetime.now().isoformat(),
                "session": "auction",
                "anomalies_count": len(anomalies),
                "top_anomalies": anomalies[:15],
                "market_sentiment": "bullish" if len([a for a in anomalies if a["change"] > 0]) > len(anomalies) * 0.6 else "bearish" if len([a for a in anomalies if a["change"] < 0]) > len(anomalies) * 0.6 else "neutral",
            }
        except Exception as e:
            logger.error(f"集合竞价分析失败: {e}")
            return {"status": "error", "session": "auction", "message": str(e)}

    async def open_monitoring(self) -> dict:
        """09:30 开盘监控"""
        logger.info("执行开盘监控...")
        from .intelligence import intelligence
        anomalies = await intelligence.scan_anomalies()
        return {
            "time": datetime.now().isoformat(),
            "session": "open_monitoring",
            "limit_up_count": len(anomalies.get("limit_up", [])),
            "limit_down_count": len(anomalies.get("limit_down", [])),
            "volume_spike_count": len(anomalies.get("volume_spike", [])),
            "market_breadth": self._calc_breadth(anomalies),
        }

    def _calc_breadth(self, anomalies: dict) -> str:
        up = len(anomalies.get("limit_up", []))
        down = len(anomalies.get("limit_down", []))
        if up > down * 3:
            return "强势普涨"
        elif up > down:
            return "偏强"
        elif down > up * 3:
            return "恐慌下跌"
        elif down > up:
            return "偏弱"
        return "平衡"

    async def morning_summary(self) -> dict:
        """10:00 早盘小结"""
        logger.info("执行早盘小结...")
        from .intelligence import intelligence
        sectors = await intelligence.sector_rotation_analysis()
        return {
            "time": datetime.now().isoformat(),
            "session": "morning_summary",
            "top_sectors": sectors.get("top_sectors", []),
            "bottom_sectors": sectors.get("bottom_sectors", []),
            "rotation_signal": sectors.get("rotation_signal", "neutral"),
        }

    async def midday_analysis(self) -> dict:
        """11:30 午盘分析"""
        logger.info("执行午盘分析...")
        from .intelligence import intelligence
        anomalies = await intelligence.scan_anomalies()
        sectors = await intelligence.sector_rotation_analysis()

        return {
            "time": datetime.now().isoformat(),
            "session": "midday",
            "halfday_summary": {
                "limit_up": len(anomalies.get("limit_up", [])),
                "limit_down": len(anomalies.get("limit_down", [])),
                "volume_anomalies": len(anomalies.get("volume_spike", [])),
            },
            "leading_sectors": sectors.get("top_sectors", [])[:3],
            "afternoon_outlook": self._afternoon_preview(anomalies, sectors),
        }

    def _afternoon_preview(self, anomalies: dict, sectors: dict) -> str:
        up = len(anomalies.get("limit_up", []))
        down = len(anomalies.get("limit_down", []))
        if up > down * 2:
            return "上午强势，午后有望延续反弹"
        elif down > up * 2:
            return "上午弱势，午后注意进一步回落风险"
        return "上午震荡，午后关注量能变化"

    async def close_analysis(self) -> dict:
        """15:00 收盘分析"""
        logger.info("执行收盘分析...")
        from .intelligence import intelligence

        anomalies, sectors = await asyncio.gather(
            intelligence.scan_anomalies(),
            intelligence.sector_rotation_analysis(),
        )

        return {
            "time": datetime.now().isoformat(),
            "session": "close",
            "daily_summary": {
                "limit_up": len(anomalies.get("limit_up", [])),
                "limit_down": len(anomalies.get("limit_down", [])),
                "volume_spike": len(anomalies.get("volume_spike", [])),
                "top_gainers": anomalies.get("limit_up", [])[:5],
                "top_losers": anomalies.get("limit_down", [])[:5],
            },
            "sector_performance": {
                "top": sectors.get("top_sectors", []),
                "bottom": sectors.get("bottom_sectors", []),
            },
            "tomorrow_watch": anomalies.get("volume_spike", [])[:5],
        }

    async def dragon_tiger_analysis(self) -> dict:
        """16:00 龙虎榜+资金流向"""
        logger.info("执行龙虎榜分析...")
        try:
            from app.api.fundflow import _get_cached_north_bound
            north = await _get_cached_north_bound()
        except Exception:
            north = {"status": "unavailable"}

        try:
            from app.api.dragontiger import _get_cached_daily
            dt = await _get_cached_daily()
        except Exception:
            dt = {"status": "unavailable"}

        return {
            "time": datetime.now().isoformat(),
            "session": "dragon_tiger",
            "north_bound": north if isinstance(north, dict) else {},
            "dragon_tiger": dt if isinstance(dt, dict) else {},
        }

    async def announcement_review(self, watched_codes: list = None) -> dict:
        """18:00 公告解读"""
        logger.info("执行公告解读...")
        if not watched_codes:
            from app.services.scheduler import scheduler
            watched_codes = [s["code"] for s in scheduler.get_watched_stocks()]

        announcements = []
        for code in (watched_codes or [])[:5]:
            try:
                import akshare as ak
                code_clean = code.replace("sz", "").replace("sh", "").replace("gb_", "").replace("rt_hk", "")
                df = await asyncio.to_thread(ak.stock_notice_report, code_clean)
                if hasattr(df, 'to_dict'):
                    for row in df.to_dict(orient="records")[:3]:
                        announcements.append({
                            "code": code,
                            "title": str(row.get("notice_title", "")),
                            "date": str(row.get("notice_date", "")),
                        })
            except Exception:
                continue

        return {
            "time": datetime.now().isoformat(),
            "session": "announcement_review",
            "announcements": announcements,
            "key_attention": [a for a in announcements if any(
                kw in a.get("title", "") for kw in ["业绩", "回购", "减持", "增减持", "合同", "中标"]
            )],
        }

    async def evening_report(self, use_ai: bool = True) -> dict:
        """20:00 晚间报告：交易日记+明日策略+调仓建议（AI驱动）"""
        logger.info("执行晚间报告...")
        from .intelligence import intelligence
        from .decision import engine

        briefing = await intelligence.generate_briefing()
        pools = engine.get_pools()
        journal = self._build_trade_journal()

        # 构建基础数据
        base_report = {
            "title": "晚间投资报告",
            "time": datetime.now().isoformat(),
            "session": "evening_report",
            "market_data": {
                "risk_level": briefing.get("risk_level", "low"),
                "risk_signals": briefing.get("risk_signals", []),
                "rotation": briefing.get("rotation_signal", "neutral"),
                "macro": briefing.get("macro_condition", "neutral"),
                "macro_summary": briefing.get("macro_summary", ""),
                "anomalies": briefing.get("anomalies_summary", {}),
                "top_sectors": briefing.get("top_sectors", []),
                "bottom_sectors": briefing.get("bottom_sectors", []),
            },
            "portfolio": {
                "core_count": len(pools.get("core", [])),
                "watch_count": len(pools.get("watch", [])),
                "core_stocks": pools.get("core", [])[:10],
            },
            "recent_decisions": journal.get("recent_signals", []),
            "tomorrow_strategy": self._build_tomorrow_strategy(briefing),
        }

        if use_ai:
            ai_analysis = await self._ai_evening_report(base_report)
            if ai_analysis:
                base_report["ai_analysis"] = ai_analysis

        return base_report

    async def _ai_evening_report(self, data: dict) -> dict:
        """使用DeepSeek AI生成晚间报告分析"""
        try:
            from app.services.ai import ai_service
            if not ai_service.available:
                return None

            import json as _json
            market = _json.dumps(data.get("market_data", {}), ensure_ascii=False)
            portfolio = _json.dumps(data.get("portfolio", {}), ensure_ascii=False)

            prompt = f"""请根据以下今日市场数据和持仓情况，生成一份专业的晚间投资报告分析。请用基金经理的口吻，给出明确的观点和建议。

今日市场数据：
{market}

当前持仓概况：
{portfolio}

请返回JSON格式（只返回JSON）：
{{
    "market_commentary": "今日市场回顾（100字以内，分析关键驱动因素）",
    "portfolio_diagnosis": "持仓诊断（80字以内，指出现有持仓的问题和机会）",
    "trading_suggestions": ["具体操作建议1", "具体操作建议2", "具体操作建议3"],
    "tomorrow_outlook": "明日展望和关注要点（80字以内）",
    "risk_alert": "需要关注的风险点（50字以内）"
}}"""

            response = await ai_service._client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是财智通AI基金经理，负责每日市场分析和投资决策。请给出专业、明确、有观点的分析。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.5,
                response_format={"type": "json_object"}
            )
            result = _json.loads(response.choices[0].message.content)
            result["ai_powered"] = True
            return result
        except Exception as e:
            logger.warning(f"AI晚间报告生成失败: {e}")
            return None

    def _build_tomorrow_strategy(self, briefing: dict) -> dict:
        risk = briefing.get("risk_level", "low")
        strategies = {
            "low": {"position_bias": "偏多", "action": "正常操作，关注核心池机会"},
            "medium": {"position_bias": "中性", "action": "控制仓位，减少追高"},
            "high": {"position_bias": "偏空", "action": "减仓防守，等待企稳信号"},
        }
        return strategies.get(risk, strategies["low"])

    def _build_trade_journal(self) -> dict:
        from .decision import engine
        log = engine.get_decision_log(10)
        return {
            "today_decisions": len([l for l in log if l.get("time", "").startswith(datetime.now().strftime("%Y-%m-%d"))]),
            "recent_signals": [{"code": l["code"], "signal": l["signal"], "score": l["score"]} for l in log[-5:]],
        }

    # ─── AI决策执行模式 ───

    def set_exec_mode(self, mode: str, **params):
        """设置执行模式：suggestion / semi_auto / full_auto"""
        assert mode in ("suggestion", "semi_auto", "full_auto")
        self.exec_mode = mode
        if "max_position_ratio" in params:
            self.max_position_ratio = params["max_position_ratio"]
        if "max_single_ratio" in params:
            self.max_single_ratio = params["max_single_ratio"]
        if "max_drawdown_limit" in params:
            self.max_drawdown_limit = params["max_drawdown_limit"]
        logger.info(f"执行模式切换: {mode}")

    def get_mode_config(self) -> dict:
        return {
            "mode": self.exec_mode,
            "max_position_ratio": self.max_position_ratio,
            "max_single_ratio": self.max_single_ratio,
            "max_drawdown_limit": self.max_drawdown_limit,
            "max_daily_loss": self.max_daily_loss,
        }

    def should_auto_execute(self, signal: str, amount: float, capital: float) -> tuple[bool, str]:
        """判断是否自动执行交易"""
        if self.exec_mode == "suggestion":
            return False, "仅建议模式，需人工确认"
        ratio = amount / capital if capital > 0 else 0
        if self.exec_mode == "semi_auto":
            if ratio > self.max_single_ratio:
                return False, f"仓位{ratio:.1%}超过单只上限{self.max_single_ratio:.1%}，需人工确认"
            if signal in ("strong_buy", "buy", "sell"):
                return True, f"半自动模式-信号{signal}自动执行"
            return False, f"信号{signal}未达自动执行条件"
        # full_auto
        if ratio > self.max_position_ratio:
            return False, f"总仓位{ratio:.1%}超限"
        return True, f"全自动模式-自动执行"

    # ─── 周度/月度报告 ───

    async def weekly_report(self, use_ai: bool = True) -> dict:
        """周末周度报告（AI驱动）"""
        from .intelligence import intelligence
        from .decision import engine
        from .performance import evaluator

        briefing = await intelligence.generate_briefing()
        pools = engine.get_pools()
        journal = self._build_trade_journal()

        base = {
            "title": "周度投资报告",
            "time": datetime.now().isoformat(),
            "period": "weekly",
            "market_review": {
                "risk_level": briefing.get("risk_level"),
                "rotation": briefing.get("rotation_signal"),
                "macro": briefing.get("macro_summary"),
            },
            "portfolio": {
                "core": pools.get("core", [])[:10],
                "watch": pools.get("watch", [])[:10],
            },
            "recent_decisions": journal.get("recent_signals", []),
            "next_week_outlook": "关注宏观数据和行业轮动信号",
        }

        if use_ai:
            ai = await self._ai_periodic_report(base, "weekly")
            if ai:
                base["ai_analysis"] = ai
        return base

    async def monthly_report(self, use_ai: bool = True) -> dict:
        """月末月度报告（AI驱动）"""
        from .intelligence import intelligence
        from .performance import evaluator

        briefing = await intelligence.generate_briefing()
        perf = await evaluator.monthly_performance_report()

        base = {
            "title": "月度投资报告",
            "time": datetime.now().isoformat(),
            "period": "monthly",
            "market_environment": {
                "macro": briefing.get("macro_summary"),
                "risk_level": briefing.get("risk_level"),
            },
            "performance_summary": perf.get("returns", {}),
            "risk_summary": perf.get("risk_metrics", {}),
            "rebalance_suggestions": [],
        }

        if use_ai:
            ai = await self._ai_periodic_report(base, "monthly")
            if ai:
                base["ai_analysis"] = ai
        return base

    async def _ai_periodic_report(self, data: dict, period: str) -> dict:
        """使用DeepSeek AI生成周度/月度报告"""
        try:
            from app.services.ai import ai_service
            if not ai_service.available:
                return None

            import json as _json
            period_name = "周度" if period == "weekly" else "月度"
            context = _json.dumps(data, ensure_ascii=False)

            prompt = f"""请根据以下市场数据和持仓情况，生成一份专业的{period_name}投资报告分析。

数据：
{context}

请返回JSON格式（只返回JSON）：
{{
    "market_review": "本期市场回顾（100字以内）",
    "strategy_review": "策略执行回顾（80字以内）",
    "performance_comment": "绩效点评（60字以内）",
    "winners_losers": "表现最好和最差的持仓分析（60字以内）",
    "adjustment_plan": ["调仓计划1", "调仓计划2", "调仓计划3"],
    "next_period_outlook": "下期展望和策略方向（100字以内）",
    "key_risks": ["需要关注的风险1", "风险2"]
}}"""

            response = await ai_service._client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": f"你是财智通AI基金经理，负责{period_name}投资报告撰写。请给出专业、明确的分析。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=800,
                temperature=0.5,
                response_format={"type": "json_object"}
            )
            result = _json.loads(response.choices[0].message.content)
            result["ai_powered"] = True
            return result
        except Exception as e:
            logger.warning(f"AI{period}报告生成失败: {e}")
            return None

    def _log(self, task: str, status: str, message: str = ""):
        self.workflow_log.append({
            "task": task, "status": status, "message": message,
            "time": datetime.now().isoformat(),
        })
        if len(self.workflow_log) > 200:
            self.workflow_log = self.workflow_log[-100:]

    def get_log(self, limit: int = 30) -> list:
        return self.workflow_log[-limit:]


# 全局实例
workflow = DailyWorkflow()
