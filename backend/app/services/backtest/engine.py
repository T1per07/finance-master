"""
策略回测引擎
支持多种策略类型、参数优化、完整绩效指标
"""
import math
from typing import Dict, List, Callable, Optional
from dataclasses import dataclass, field


@dataclass
class BacktestConfig:
    initial_capital: float = 100000
    commission_rate: float = 0.00025  # 0.025% (万2.5)
    slippage: float = 0.001  # 0.1% 滑点
    benchmark_returns: List[float] = field(default_factory=list)
    position_size_pct: float = 1.0  # 仓位比例
    min_hold_days: int = 1  # 最少持有天数


@dataclass
class Trade:
    date: str
    action: str  # buy / sell
    price: float
    shares: int
    amount: float
    commission: float
    reason: str = ""
    pnl: float = 0


@dataclass
class BacktestResult:
    config: BacktestConfig
    trades: List[Trade]
    daily_values: List[Dict]  # [{date, value, return, benchmark_return}]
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
    winning_trades: int
    losing_trades: int
    calmar_ratio: float
    turnover: float
    avg_hold_days: float
    monthly_returns: List[Dict]  # [{month, return}]


class BacktestEngine:
    """策略回测引擎"""

    def __init__(self, config: BacktestConfig = None):
        self.config = config or BacktestConfig()

    def run(
        self,
        data: List[Dict],
        signal_generator: Callable[[Dict, Dict], Optional[str]],
        strategy_params: Dict = None
    ) -> BacktestResult:
        """
        运行回测
        data: [{date, open, high, low, close, volume}, ...]
        signal_generator: (bar, context) -> "buy" | "sell" | None
        """
        cfg = self.config
        cash = cfg.initial_capital
        shares = 0
        trades = []
        daily_values = []
        context = {"params": strategy_params or {}}

        if not data:
            raise ValueError("回测数据为空")

        for i, bar in enumerate(data):
            price = bar["close"]
            date = bar.get("date", str(i))

            # 生成信号
            signal = signal_generator(bar, context)

            # 执行交易 — 买入前必须无持仓（防止覆盖旧仓位导致市值蒸发）
            if signal == "buy" and shares == 0 and cash > 0 and context.get("last_sell_idx", -999) + cfg.min_hold_days <= i:
                buy_price = price * (1 + cfg.slippage)
                max_spend = cash * cfg.position_size_pct
                qty = int(max_spend / buy_price / 100) * 100
                if qty >= 100:
                    cost = qty * buy_price
                    comm = cost * cfg.commission_rate
                    if cost + comm <= cash:
                        cash -= cost + comm
                        shares = qty
                        trades.append(Trade(date, "buy", buy_price, qty, cost, comm, "buy_signal"))
                        context["last_buy_idx"] = i
                        context["last_buy_price"] = buy_price
                        context["last_buy_commission"] = comm

            elif signal == "sell" and shares > 0 and context.get("last_buy_idx", -999) + cfg.min_hold_days <= i:
                sell_price = price * (1 - cfg.slippage)
                revenue = shares * sell_price
                comm = revenue * cfg.commission_rate
                buy_cost = context.get("last_buy_price", 0) * shares
                # 盈亏须扣除买入与卖出双边佣金
                buy_comm = context.get("last_buy_commission", 0)
                pnl = revenue - buy_cost - comm - buy_comm
                cash += revenue - comm
                trades.append(Trade(date, "sell", sell_price, shares, revenue, comm, "sell_signal", pnl))
                shares = 0
                context["last_sell_idx"] = i

            # 每日市值
            market_value = shares * price if shares else 0
            total_value = cash + market_value
            daily_return = (total_value / daily_values[-1]["value"] - 1) if daily_values else 0
            bench_ret = cfg.benchmark_returns[i] if i < len(cfg.benchmark_returns) else 0
            daily_values.append({
                "date": date, "value": round(total_value, 2), "return": round(daily_return, 4),
                "benchmark_return": bench_ret, "cash": round(cash, 2), "market_value": round(market_value, 2),
                "shares": shares
            })

        # 平仓未了结头寸 — 强平结果计入净值曲线末点（修复曲线与总收益不一致）
        if shares > 0:
            final_price = data[-1]["close"] * (1 - cfg.slippage)
            revenue = shares * final_price
            comm = revenue * cfg.commission_rate
            cash += revenue - comm
            total_value = cash
            last = daily_values[-1]
            daily_return = (total_value / last["value"] - 1) if last["value"] else 0
            daily_values.append({
                "date": last["date"], "value": round(total_value, 2), "return": round(daily_return, 4),
                "benchmark_return": last["benchmark_return"], "cash": round(cash, 2),
                "market_value": 0, "shares": 0
            })
        else:
            total_value = daily_values[-1]["value"] if daily_values else cfg.initial_capital

        # 计算指标
        return self._compute_metrics(trades, daily_values, total_value)

    def _compute_metrics(self, trades: List[Trade], daily_values: List[Dict], final_value: float) -> BacktestResult:
        cfg = self.config
        days = len(daily_values)
        total_return = (final_value / cfg.initial_capital - 1) if cfg.initial_capital else 0

        # 年化收益率
        cagr = (final_value / cfg.initial_capital) ** (252 / days) - 1 if days > 0 else 0

        # 年化波动率
        returns = [d["return"] for d in daily_values]
        if len(returns) > 1:
            mean_ret = sum(returns) / len(returns)
            var = sum((r - mean_ret) ** 2 for r in returns) / (len(returns) - 1)
            daily_vol = math.sqrt(var)
            annual_vol = daily_vol * math.sqrt(252)
        else:
            annual_vol = 0

        # Sharpe
        risk_free = 0.03
        sharpe = (cagr - risk_free) / annual_vol if annual_vol > 0 else 0

        # Sortino — 下行波动用下行样本数作分母（标准半方差）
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

        # Calmar
        calmar = cagr / max_dd if max_dd > 0 else 0

        # Turnover
        total_volume = sum(t.amount for t in trades)
        avg_value = sum(d["value"] for d in daily_values) / len(daily_values) if daily_values else cfg.initial_capital
        turnover = total_volume / avg_value / days * 252 if days > 0 else 0

        # 平均持有天数
        buy_dates = [t.date for t in trades if t.action == "buy"]
        sell_dates = [t.date for t in trades if t.action == "sell"]
        avg_hold = 0
        if buy_dates and sell_dates:
            hold_days_list = []
            for bd, sd in zip(buy_dates, sell_dates):
                b_idx = next((i for i, d in enumerate(daily_values) if d["date"] == bd), -1)
                s_idx = next((i for i, d in enumerate(daily_values) if d["date"] == sd), -1)
                if b_idx >= 0 and s_idx >= 0:
                    hold_days_list.append(s_idx - b_idx)
            avg_hold = sum(hold_days_list) / len(hold_days_list) if hold_days_list else 0

        # 月度收益
        monthly = {}
        for dv in daily_values:
            month = dv["date"][:7]
            if month not in monthly:
                monthly[month] = {"start_value": dv["value"], "end_value": dv["value"]}
            monthly[month]["end_value"] = dv["value"]
        monthly_returns = [
            {"month": m, "return": round((v["end_value"] / v["start_value"] - 1) * 100, 2)}
            for m, v in sorted(monthly.items())
        ]

        return BacktestResult(
            config=self.config,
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
            winning_trades=len(winning),
            losing_trades=len(losing),
            calmar_ratio=round(calmar, 2),
            turnover=round(turnover, 2),
            avg_hold_days=round(avg_hold, 1),
            monthly_returns=monthly_returns,
        )


# ─── 内置策略信号生成器 ───

def signal_ma_cross(bar: Dict, context: Dict) -> Optional[str]:
    """双均线交叉策略"""
    prices = context.setdefault("prices", [])
    prices.append(bar["close"])
    if len(prices) > 200:
        context["prices"] = prices[-200:]
        prices = context["prices"]

    fast = int(context["params"].get("fast", 5))
    slow = int(context["params"].get("slow", 20))
    # 预热长度按用户参数动态计算（修复硬编码 26 导致大周期参数前段失真）
    warmup = max(fast, slow) + 1
    if len(prices) < warmup:
        return None
    pr = prices
    ma_fast = sum(pr[-fast:]) / fast
    ma_slow = sum(pr[-slow:]) / slow
    prev_ma_fast = sum(pr[-fast-1:-1]) / fast
    prev_ma_slow = sum(pr[-slow-1:-1]) / slow

    if prev_ma_fast <= prev_ma_slow and ma_fast > ma_slow:
        return "buy"
    elif prev_ma_fast >= prev_ma_slow and ma_fast < ma_slow:
        return "sell"
    return None


def signal_macd_cross(bar: Dict, context: Dict) -> Optional[str]:
    """MACD金叉死叉策略"""
    from app.utils.financial_math import calculate_ema, calculate_macd
    prices = context.setdefault("prices", [])
    prices.append(bar["close"])
    if len(prices) > 200:
        context["prices"] = prices[-200:]
        prices = context["prices"]
    if len(prices) < 35:
        return None

    macd_data = calculate_macd(prices)
    hist = macd_data.get("histogram", [])
    if len(hist) < 2:
        return None
    if hist[-1] > 0 and hist[-2] <= 0:
        return "buy"
    elif hist[-1] < 0 and hist[-2] >= 0:
        return "sell"
    return None


def signal_bollinger_breakout(bar: Dict, context: Dict) -> Optional[str]:
    """布林带突破策略"""
    from app.utils.financial_math import calculate_bollinger
    prices = context.setdefault("prices", [])
    prices.append(bar["close"])
    if len(prices) > 200:
        context["prices"] = prices[-200:]
        prices = context["prices"]
    if len(prices) < 25:
        return None

    boll = calculate_bollinger(prices)
    lower = boll.get("lower", [])
    upper = boll.get("upper", [])
    middle = boll.get("middle", [])
    if not lower or not middle:
        return None

    if bar["close"] <= lower[-1]:
        return "buy"
    elif bar["close"] >= upper[-1]:
        return "sell"
    return None


BUILTIN_STRATEGIES = {
    "ma_cross": {"name": "双均线交叉", "func": signal_ma_cross, "params": {"fast": 5, "slow": 20}},
    "macd_cross": {"name": "MACD金叉死叉", "func": signal_macd_cross, "params": {}},
    "boll_breakout": {"name": "布林带突破", "func": signal_bollinger_breakout, "params": {}},
}
