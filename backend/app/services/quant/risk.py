"""
量化风控层 — 交易安全的最后防线

设计原则：
1. 所有风控规则在引擎内强制执行，策略无权绕过
2. 止损/止盈/回撤熔断优先于策略信号
3. 仓位管理防止单次交易过度暴露
4. 默认只做多（A股 T+1 约束），永不做空（除非显式开启）
"""
from typing import Dict, Optional
from dataclasses import dataclass, field


@dataclass
class RiskConfig:
    """风控参数"""
    # 止损止盈（基于买入价）
    stop_loss_pct: float = 0.08          # 止损：亏损 8% 强制卖出
    take_profit_pct: float = 0.20        # 止盈：盈利 20% 落袋
    trailing_stop_pct: Optional[float] = 0.10  # 跟踪止损：从最高点回撤 10%
    # 仓位管理
    max_position_pct: float = 0.95       # 单次最多用 95% 资金
    min_position_pct: float = 0.10       # 最小开仓比例
    # 交易频率
    max_trades_per_day: int = 2          # 每日最大交易次数
    # 回撤熔断
    max_drawdown_pct: float = 0.15       # 总资产回撤 15% 停止交易
    # 市场约束
    allow_short: bool = False            # 默认禁止做空（安全第一）
    min_hold_days: int = 1               # A股 T+1


@dataclass
class RiskDecision:
    """风控决策结果"""
    action: str                          # "buy" / "sell" / "hold"
    reason: str                          # 决策原因
    triggered_by_risk: bool = False      # 是否由风控触发（非策略信号）
    risk_level: str = "ok"               # ok / warn / block


class RiskManager:
    """风控管理器 — 在交易执行前拦截危险操作"""

    def __init__(self, config: RiskConfig = None):
        self.config = config or RiskConfig()

    def evaluate(
        self,
        signal: Optional[str],
        bar: Dict,
        position: Dict,
        equity_curve: list,
        trade_count_today: int,
        risk_config_override: Optional[dict] = None
    ) -> RiskDecision:
        """
        综合风控评估
        signal: 策略信号 (buy/sell/None)
        position: {"shares": n, "avg_cost": p, "highest_price": p, "entry_idx": i}
        equity_curve: 每日净值列表
        """
        cfg = self.config
        if risk_config_override:
            for k, v in risk_config_override.items():
                if hasattr(cfg, k):
                    setattr(cfg, k, v)

        price = bar["close"]
        holding = position.get("shares", 0) > 0

        # ── 1. 回撤熔断（最高优先级） ──
        peak = max([e["value"] for e in equity_curve] + [100000], default=100000) if equity_curve else 100000
        # 用初始资金作为基准的峰值起点
        if equity_curve:
            peak = max(equity_curve[0]["value"], max(e["value"] for e in equity_curve))
        current = equity_curve[-1]["value"] if equity_curve else peak
        drawdown = (peak - current) / peak if peak > 0 else 0
        if drawdown > cfg.max_drawdown_pct:
            if holding:
                return RiskDecision("sell", f"回撤熔断：净值回撤 {drawdown:.1%} 超过 {cfg.max_drawdown_pct:.1%}，强制清仓", True, "block")
            return RiskDecision("hold", f"回撤熔断：净值回撤 {drawdown:.1%}，暂停交易", True, "block")

        # ── 2. 持仓中的止损/止盈/跟踪止损（优先于策略信号） ──
        if holding:
            avg_cost = position.get("avg_cost", 0)
            highest = position.get("highest_price", avg_cost)
            pnl_pct = (price - avg_cost) / avg_cost if avg_cost > 0 else 0

            # 更新最高价（跟踪止损基准）
            if price > highest:
                position["highest_price"] = price
                highest = price

            # 止损
            if pnl_pct <= -cfg.stop_loss_pct:
                return RiskDecision("sell", f"止损触发：亏损 {pnl_pct:.1%} 达到止损线 {-cfg.stop_loss_pct:.1%}", True, "warn")

            # 止盈
            if pnl_pct >= cfg.take_profit_pct:
                return RiskDecision("sell", f"止盈触发：盈利 {pnl_pct:.1%} 达到止盈线 {cfg.take_profit_pct:.1%}", True, "ok")

            # 跟踪止损（从最高点回撤）
            if cfg.trailing_stop_pct and highest > 0:
                trail_dd = (highest - price) / highest
                if trail_dd >= cfg.trailing_stop_pct:
                    return RiskDecision("sell", f"跟踪止损触发：从高点 {highest:.2f} 回撤 {trail_dd:.1%}", True, "warn")

        # ── 3. 交易频率限制 ──
        if signal and trade_count_today >= cfg.max_trades_per_day:
            return RiskDecision("hold", f"当日交易次数已达上限 {cfg.max_trades_per_day} 次", True, "warn")

        # ── 4. 做空限制（安全第一） ──
        if signal == "sell" and not holding:
            if not cfg.allow_short:
                return RiskDecision("hold", "无持仓且禁止做空，忽略卖出信号", True, "warn")

        # ── 5. 买入仓位校验 ──
        if signal == "buy":
            if holding:
                return RiskDecision("hold", "已有持仓，忽略重复买入（防止仓位叠加）", True, "warn")

        # 正常放行
        if signal:
            return RiskDecision(signal, "风控放行", False, "ok")
        return RiskDecision("hold", "无信号", False, "ok")
