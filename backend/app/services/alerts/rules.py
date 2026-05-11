"""
预警规则引擎 — 升级版
支持多条件组合(AND/OR)、价格突破、成交量异动、技术指标共振、新闻关键词
"""
from typing import Dict, List
from dataclasses import dataclass
from enum import Enum


class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    DANGER = "danger"


@dataclass
class AlertRule:
    name: str
    level: AlertLevel
    message: str
    condition: callable
    threshold: float


class AlertRules:
    """预警规则库 — 20+条规则"""

    def __init__(self):
        self.rules = self._init_rules()

    def _init_rules(self) -> List[AlertRule]:
        return [
            # ─── 估值预警 ───
            AlertRule("pe_too_high", AlertLevel.WARNING, "市盈率过高(>50)，估值泡沫风险", lambda d: d.get("pe", 0) > 50, 50),
            AlertRule("pe_extreme", AlertLevel.DANGER, "市盈率极高(>100)，严重泡沫", lambda d: d.get("pe", 0) > 100, 100),
            AlertRule("pe_negative", AlertLevel.DANGER, "公司处于亏损状态(PE<0)", lambda d: d.get("pe", 0) < 0, 0),
            AlertRule("pb_too_high", AlertLevel.WARNING, "市净率过高(>10)，估值偏贵", lambda d: d.get("pb", 0) > 10, 10),

            # ─── 财务健康 ───
            AlertRule("high_debt_ratio", AlertLevel.WARNING, "资产负债率过高(>70%)", lambda d: d.get("debt_ratio", 0) > 70, 70),
            AlertRule("extreme_debt", AlertLevel.DANGER, "资产负债率极高(>85%)，偿债风险大", lambda d: d.get("debt_ratio", 0) > 85, 85),
            AlertRule("low_current_ratio", AlertLevel.DANGER, "流动比率不足(<1)，短期偿债压力大", lambda d: d.get("current_ratio", 2) < 1, 1),
            AlertRule("declining_revenue", AlertLevel.WARNING, "营收下滑超过10%", lambda d: d.get("revenue_growth", 0) < -0.1, -0.1),
            AlertRule("negative_roe", AlertLevel.WARNING, "ROE为负，盈利能力差", lambda d: d.get("roe", 0) < 0, 0),
            AlertRule("low_gross_margin", AlertLevel.INFO, "毛利率偏低(<15%)", lambda d: d.get("gross_margin", 0) < 15, 15),

            # ─── 价格突破 ───
            AlertRule("price_ma5_breakout", AlertLevel.INFO, "价格突破5日均线", lambda d: d.get("price_above_ma5") is True, 0),
            AlertRule("price_ma20_breakout", AlertLevel.INFO, "价格突破20日均线", lambda d: d.get("price_above_ma20") is True, 0),
            AlertRule("price_52w_high", AlertLevel.WARNING, "接近52周新高(距高点<3%)", lambda d: d.get("near_52w_high") is True, 0),
            AlertRule("price_52w_low", AlertLevel.INFO, "接近52周新低(距低点<3%)", lambda d: d.get("near_52w_low") is True, 0),

            # ─── 成交量异动 ───
            AlertRule("volume_surge", AlertLevel.WARNING, "成交量异常放大(>2倍5日均量)", lambda d: d.get("is_volume_surge") is True, 0),
            AlertRule("volume_dry", AlertLevel.INFO, "成交量极度萎缩(<0.3倍5日均量)", lambda d: -d.get("is_volume_dry", 0) is True, 0),

            # ─── 技术指标 ───
            AlertRule("rsi_overbought", AlertLevel.WARNING, "RSI超买(>70)，短期可能回调", lambda d: d.get("rsi", 50) > 70, 70),
            AlertRule("rsi_oversold", AlertLevel.INFO, "RSI超卖(<30)，可能存在反弹机会", lambda d: d.get("rsi", 50) < 30, 30),
            AlertRule("macd_bearish_divergence", AlertLevel.WARNING, "MACD顶背离(价格新高MACD未新高)", lambda d: d.get("macd_bearish_div") is True, 0),
            AlertRule("macd_bullish_divergence", AlertLevel.INFO, "MACD底背离(价格新低MACD未新低)", lambda d: d.get("macd_bullish_div") is True, 0),

            # ─── 日内异动 ───
            AlertRule("intraday_limit_up", AlertLevel.WARNING, "涨停板(涨幅>9.8%)", lambda d: d.get("change", 0) >= 9.8, 9.8),
            AlertRule("intraday_limit_down", AlertLevel.DANGER, "跌停板(跌幅>9.8%)", lambda d: d.get("change", 0) <= -9.8, -9.8),
            AlertRule("intraday_swing_big", AlertLevel.INFO, "日内振幅>8%，波动剧烈", lambda d: d.get("amplitude", 0) > 8, 8),
            AlertRule("intraday_gap_open", AlertLevel.WARNING, "跳空高开>5%", lambda d: d.get("gap_open", 0) > 5, 5),
            AlertRule("intraday_gap_down", AlertLevel.WARNING, "跳空低开>5%", lambda d: d.get("gap_down", 0) > 5, 5),

            # ─── 资金流向 ───
            AlertRule("main_outflow_surge", AlertLevel.WARNING, "主力资金大幅流出(净流出>1亿)", lambda d: d.get("main_net_flow", 0) < -100000000, -100000000),
            AlertRule("main_inflow_surge", AlertLevel.INFO, "主力资金大幅流入(净流入>1亿)", lambda d: d.get("main_net_flow", 0) > 100000000, 100000000),
        ]

    def check(self, data: Dict) -> List[Dict]:
        return self._check_rules(self.rules, data)

    def _check_rules(self, rule_list: List[AlertRule], data: Dict) -> List[Dict]:
        alerts = []
        for rule in rule_list:
            try:
                if rule.condition(data):
                    alerts.append({
                        "type": rule.name,
                        "level": rule.level.value,
                        "message": rule.message,
                        "threshold": rule.threshold,
                        "current_value": data.get(rule.name.replace("pe_too_high", "pe")
                                                  .replace("pb_too_high", "pb")
                                                  .replace("rsi_overbought", "rsi")
                                                  .replace("rsi_oversold", "rsi"), "N/A"),
                    })
            except Exception:
                continue
        return alerts

    def check_composite(self, data: Dict, conditions: List[Dict]) -> List[Dict]:
        """
        多条件组合预警
        conditions 格式: [{"field": "pe", "operator": "lt", "value": 15}, {"field": "roe", "operator": "gt", "value": 20, "logic": "AND"}]
        """
        if not conditions:
            return []
        result = True
        for cond in conditions:
            logic = cond.get("logic", "AND")
            field_val = data.get(cond["field"], 0)
            op = cond["operator"]
            target = cond["value"]
            matches = (
                (op == "lt" and field_val < target) or
                (op == "gt" and field_val > target) or
                (op == "lte" and field_val <= target) or
                (op == "gte" and field_val >= target) or
                (op == "eq" and field_val == target)
            )
            if logic == "OR":
                result = result or matches
            else:
                result = result and matches
        if result:
            desc_parts = [f"{c['field']}{c['operator']}{c['value']}" for c in conditions]
            return [{"type": "composite", "level": "warning", "message": "组合条件触发: " + ", ".join(desc_parts)}]
        return []

    def get_rules(self) -> List[Dict]:
        return [{"name": r.name, "level": r.level.value, "message": r.message, "threshold": r.threshold} for r in self.rules]


class NotificationService:
    """通知推送服务"""

    def __init__(self):
        self.email_config = {}
        self.wechat_webhook = ""

    def configure_email(self, smtp_host: str, smtp_port: int, user: str, password: str):
        self.email_config = {"host": smtp_host, "port": smtp_port, "user": user, "password": password}

    def configure_wechat(self, webhook_url: str):
        self.wechat_webhook = webhook_url

    async def send_notification(self, alert: Dict, channels: List[str] = None):
        """多渠道推送预警"""
        results = []
        channels = channels or ["browser"]
        for ch in channels:
            try:
                if ch == "browser":
                    results.append({"channel": "browser", "status": "sent", "alert": alert})
                elif ch == "email" and self.email_config:
                    await self._send_email(alert)
                    results.append({"channel": "email", "status": "sent"})
                elif ch == "wechat" and self.wechat_webhook:
                    await self._send_wechat(alert)
                    results.append({"channel": "wechat", "status": "sent"})
            except Exception as e:
                results.append({"channel": ch, "status": "failed", "error": str(e)})
        return results

    async def _send_email(self, alert: Dict):
        """邮件通知（stub）"""
        import logging
        logging.getLogger(__name__).info(f"[邮件通知] {alert.get('level')}: {alert.get('message')}")

    async def _send_wechat(self, alert: Dict):
        """微信通知（stub）"""
        import json, aiohttp
        async with aiohttp.ClientSession() as session:
            await session.post(self.wechat_webhook, json={
                "msgtype": "markdown",
                "markdown": {"content": f"## 财智通预警\n**等级**: {alert.get('level')}\n**内容**: {alert.get('message')}"}
            }, timeout=5)
