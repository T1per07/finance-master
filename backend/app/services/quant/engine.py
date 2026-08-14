"""
量化回测引擎 — 支持风控、次日成交、完整绩效评估

与旧引擎的关键区别：
1. 信号在 T 日收盘生成，成交在 T+1 日开盘价执行（消除前视偏差）
2. 集成 RiskManager，止损/止盈/回撤熔断强制生效
3. 绩效指标更完整（含 VaR、最大连续亏损）
"""
import math
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from .risk import RiskManager, RiskConfig


@dataclass
class QuantConfig:
    initial_capital: float = 100000
    commission_rate: float = 0.00025      # 万2.5
    stamp_tax_rate: float = 0.0005        # 印花税（仅卖出，A股）
    slippage: float = 0.001               # 滑点
    risk: RiskConfig = field(default_factory=RiskConfig)


@dataclass
class Trade:
    date: str
    action: str
    price: float
    shares: int
    amount: float
    commission: float
    tax: float = 0
    reason: str = ""
    pnl: float = 0


@dataclass
class QuantResult:
    config: QuantConfig
    trades: List[Trade]
    daily_values: List[Dict]
    total_return: float
    cagr: float
    annual_volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    max_drawdown: float
    max_drawdown_days: int
    win_rate: float
    profit_loss_ratio: float
    total_trades: int
    calmar_ratio: float
    var_95: float
    max_consecutive_losses: int
    benchmark_return: float
    excess_return: float
    monthly_returns: List[Dict]


class QuantBacktestEngine:
    """量化回测引擎"""

    def __init__(self, config: QuantConfig = None):
        self.config = config or QuantConfig()
        self.risk_manager = RiskManager(self.config.risk)

    def run(
        self,
        data: List[Dict],
        signal_generator,
        strategy_params: Dict = None,
        risk_override: Optional[dict] = None
    ) -> QuantResult:
        """
        运行回测
        data: [{date, open, high, low, close, volume}, ...] 按时间升序
        signal_generator: (bar, context) -> "buy" | "sell" | None
        """
        if not data:
            raise ValueError("回测数据为空")

        cfg = self.config
        cash = cfg.initial_capital
        shares = 0
        trades = []
        daily_values = []
        context = {"params": strategy_params or {}}

        position = {"shares": 0, "avg_cost": 0, "highest_price": 0, "entry_idx": -1}
        pending_signal = None     # T 日收盘生成的信号，T+1 开盘执行
        pending_signal_date = ""
        trade_count_today = 0
        last_trade_date = ""

        benchmark_initial = data[0]["close"]

        for i, bar in enumerate(data):
            date = bar.get("date", str(i))
            open_price = bar["open"]
            close_price = bar["close"]

            # ── 1. 执行 T-1 收盘生成的信号（在今日开盘价成交） ──
            if pending_signal and pending_signal_date != date:
                exec_price = open_price
                # 信号在 T 日收盘生成，T+1 开盘成交（前视偏差消除）
                if pending_signal == "buy" and shares == 0:
                    buy_price = exec_price * (1 + cfg.slippage)
                    if buy_price > 0:
                        # 仓位上限控制（风控要求）
                        max_spend = cash * self.risk_manager.config.max_position_pct
                        qty = int(max_spend / buy_price / 100) * 100
                        if qty >= 100:
                            cost = qty * buy_price
                            comm = cost * cfg.commission_rate
                            if cost + comm <= cash:
                                cash -= cost + comm
                                shares = qty
                                position.update({
                                    "shares": qty, "avg_cost": buy_price,
                                    "highest_price": buy_price, "entry_idx": i,
                                })
                                context["holding"] = True
                                trades.append(Trade(date, "buy", buy_price, qty, cost, comm, 0, "策略买入信号"))
                                trade_count_today += 1
                                last_trade_date = date
                elif pending_signal == "sell" and shares > 0:
                    sell_price = exec_price * (1 - cfg.slippage)
                    revenue = shares * sell_price
                    comm = revenue * cfg.commission_rate
                    tax = revenue * cfg.stamp_tax_rate
                    buy_cost = position.get("avg_cost", 0) * shares
                    buy_comm = sum(t.commission for t in trades if t.action == "buy")
                    pnl = revenue - buy_cost - comm - tax - buy_comm
                    cash += revenue - comm - tax
                    trades.append(Trade(date, "sell", sell_price, shares, revenue, comm, tax, "策略卖出信号", pnl))
                    shares = 0
                    position.update({"shares": 0, "avg_cost": 0, "entry_idx": -1})
                    context["holding"] = False
                    trade_count_today += 1
                    last_trade_date = date
                pending_signal = None

            # ── 2. 新交易日重置交易计数 ──
            if date != last_trade_date:
                trade_count_today = 0

            # ── 3. 生成信号（T 日收盘） ──
            signal = signal_generator(bar, context)

            # ── 4. 风控评估（在信号生效前拦截） ──
            risk_decision = self.risk_manager.evaluate(
                signal, bar, position, daily_values, trade_count_today, risk_override
            )

            if risk_decision.action == "sell" and risk_decision.triggered_by_risk and shares > 0:
                # 风控强制卖出（当日收盘价成交，因为风控是即时的）
                sell_price = close_price * (1 - cfg.slippage)
                revenue = shares * sell_price
                comm = revenue * cfg.commission_rate
                tax = revenue * cfg.stamp_tax_rate
                buy_cost = position.get("avg_cost", 0) * shares
                buy_comm = sum(t.commission for t in trades if t.action == "buy")
                pnl = revenue - buy_cost - comm - tax - buy_comm
                cash += revenue - comm - tax
                trades.append(Trade(date, "sell", sell_price, shares, revenue, comm, tax,
                                    f"风控卖出：{risk_decision.reason}", pnl))
                shares = 0
                position.update({"shares": 0, "avg_cost": 0, "entry_idx": -1})
                context["holding"] = False
                trade_count_today += 1
                last_trade_date = date
                pending_signal = None
            elif risk_decision.action == "buy" and not risk_decision.triggered_by_risk:
                pending_signal = "buy"
                pending_signal_date = date
            elif risk_decision.action == "sell" and not risk_decision.triggered_by_risk:
                pending_signal = "sell"
                pending_signal_date = date
            else:
                pending_signal = None
                pending_signal_date = ""

            # ── 5. 每日市值记录 ──
            market_value = shares * close_price if shares else 0
            total_value = cash + market_value
            daily_return = (total_value / daily_values[-1]["value"] - 1) if daily_values else 0
            benchmark_ret = (close_price / benchmark_initial - 1) if benchmark_initial else 0
            daily_values.append({
                "date": date,
                "value": round(total_value, 2),
                "return": round(daily_return, 4),
                "benchmark_return": round(benchmark_ret, 4),
                "cash": round(cash, 2),
                "market_value": round(market_value, 2),
                "shares": shares,
            })

        # ── 6. 平仓未了结头寸 ──
        if shares > 0:
            final_price = data[-1]["close"] * (1 - cfg.slippage)
            revenue = shares * final_price
            comm = revenue * cfg.commission_rate
            tax = revenue * cfg.stamp_tax_rate
            buy_cost = position.get("avg_cost", 0) * shares
            buy_comm = sum(t.commission for t in trades if t.action == "buy")
            pnl = revenue - buy_cost - comm - tax - buy_comm
            cash += revenue - comm - tax
            trades.append(Trade(data[-1]["date"], "sell", final_price, shares, revenue, comm, tax, "回测结束强平", pnl))
            shares = 0
            last = daily_values[-1]
            daily_values.append({
                "date": last["date"], "value": round(cash, 2), "return": round((cash / last["value"] - 1) if last["value"] else 0, 4),
                "benchmark_return": last["benchmark_return"], "cash": round(cash, 2),
                "market_value": 0, "shares": 0,
            })
        final_value = cash

        return self._compute_metrics(trades, daily_values, final_value, data[0]["close"], data[-1]["close"])

    def _compute_metrics(self, trades, daily_values, final_value, bench_start, bench_end):
        cfg = self.config
        days = max(len(daily_values), 1)
        total_return = (final_value / cfg.initial_capital - 1) if cfg.initial_capital else 0
        cagr = (final_value / cfg.initial_capital) ** (252 / days) - 1 if days > 0 and final_value > 0 else 0

        returns = [d["return"] for d in daily_values]
        # 年化波动率
        if len(returns) > 1:
            mean_ret = sum(returns) / len(returns)
            var = sum((r - mean_ret) ** 2 for r in returns) / (len(returns) - 1)
            annual_vol = math.sqrt(var) * math.sqrt(252)
        else:
            annual_vol = 0

        risk_free = 0.03
        sharpe = (cagr - risk_free) / annual_vol if annual_vol > 0 else 0

        down_returns = [r for r in returns if r < 0]
        if down_returns:
            down_var = sum(r ** 2 for r in down_returns) / len(down_returns)
            down_dev = math.sqrt(down_var) * math.sqrt(252) if down_var > 0 else 0
        else:
            down_dev = 0
        sortino = (cagr - risk_free) / down_dev if down_dev > 0 else 0

        # 最大回撤
        peak = cfg.initial_capital
        max_dd = 0
        max_dd_days = 0
        current_dd_days = 0
        for dv in daily_values:
            if dv["value"] > peak:
                peak = dv["value"]
                current_dd_days = 0
            else:
                current_dd_days += 1
                dd = (peak - dv["value"]) / peak
                if dd > max_dd:
                    max_dd = dd
                    max_dd_days = current_dd_days

        # 交易统计
        sell_trades = [t for t in trades if t.action == "sell"]
        winning = [t for t in sell_trades if t.pnl > 0]
        losing = [t for t in sell_trades if t.pnl < 0]
        win_rate = len(winning) / len(sell_trades) if sell_trades else 0
        avg_win = sum(t.pnl for t in winning) / len(winning) if winning else 0
        avg_loss = abs(sum(t.pnl for t in losing) / len(losing)) if losing else 0
        pl_ratio = avg_win / avg_loss if avg_loss > 0 else 0
        calmar = cagr / max_dd if max_dd > 0 else 0

        # VaR 95%（历史模拟法）
        var_95 = 0
        if len(returns) > 1:
            sorted_rets = sorted(returns)
            idx = max(0, int(len(sorted_rets) * 0.05) - 1)
            var_95 = sorted_rets[idx]

        # 最大连续亏损次数
        max_consec = 0
        current_consec = 0
        for t in sell_trades:
            if t.pnl < 0:
                current_consec += 1
                max_consec = max(max_consec, current_consec)
            else:
                current_consec = 0

        # 基准收益
        benchmark_return = (bench_end / bench_start - 1) if bench_start > 0 else 0
        excess_return = total_return - benchmark_return

        # 月度收益
        monthly = {}
        for dv in daily_values:
            month = dv["date"][:7]
            if month not in monthly:
                monthly[month] = {"start": dv["value"], "end": dv["value"]}
            monthly[month]["end"] = dv["value"]
        monthly_returns = [
            {"month": m, "return": round((v["end"] / v["start"] - 1) * 100, 2)}
            for m, v in sorted(monthly.items())
        ]

        return QuantResult(
            config=cfg,
            trades=trades,
            daily_values=daily_values,
            total_return=round(total_return * 100, 2),
            cagr=round(cagr * 100, 2),
            annual_volatility=round(annual_vol * 100, 2),
            sharpe_ratio=round(sharpe, 3),
            sortino_ratio=round(sortino, 3),
            max_drawdown=round(max_dd * 100, 2),
            max_drawdown_days=max_dd_days,
            win_rate=round(win_rate * 100, 2),
            profit_loss_ratio=round(pl_ratio, 2),
            total_trades=len(sell_trades),
            calmar_ratio=round(calmar, 2),
            var_95=round(var_95 * 100, 2),
            max_consecutive_losses=max_consec,
            benchmark_return=round(benchmark_return * 100, 2),
            excess_return=round(excess_return * 100, 2),
            monthly_returns=monthly_returns,
        )
