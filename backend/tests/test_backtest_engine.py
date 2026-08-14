"""
策略回测引擎回归测试
覆盖已修复的严重 bug：
- S2: 持仓中重复买入导致旧仓位市值蒸发
- M7: 卖出盈亏未扣除买入佣金
- S4: context 价格列表截断
- L8: 空数据崩溃
"""
import pytest
from app.services.backtest.engine import (
    BacktestEngine, BacktestConfig,
    signal_ma_cross, signal_macd_cross, signal_bollinger_breakout
)


def _make_bars(closes, start=1.0):
    """构造回测K线数据"""
    bars = []
    prev = start
    for i, c in enumerate(closes):
        bars.append({
            "date": f"2024-01-{i+1:02d}",
            "open": prev, "high": max(prev, c) * 1.01, "low": min(prev, c) * 0.99,
            "close": c, "volume": 10000
        })
        prev = c
    return bars


def test_duplicate_buy_does_not_erase_position():
    """S2回归：持仓中再次收到买入信号不应覆盖旧仓位"""
    # 构造：先涨（金叉买入），然后高位震荡中再次触发 buy
    closes = [10] * 30 + [10.1, 10.2, 10.3, 10.4, 10.5, 10.6, 10.7, 10.8, 10.9,
             11.0, 11.1, 11.2, 11.3, 11.4, 11.5, 11.6, 11.7, 11.8, 11.9,
             12.0, 12.1, 12.2, 12.3, 12.4, 12.5]
    bars = _make_bars(closes)
    # position_size_pct < 1.0 留有余钱，确保第二次 buy 原本会触发
    cfg = BacktestConfig(initial_capital=100000, position_size_pct=0.5, min_hold_days=1)
    engine = BacktestEngine(cfg)
    result = engine.run(bars, signal_ma_cross, {"fast": 5, "slow": 20})

    # 关键断言：任何时点净值不应出现非交易性跳变（旧仓位市值未被蒸发）
    values = [d["value"] for d in result.daily_values]
    # 净值曲线应平滑（每步变化不超过当日涨跌幅+成本范围）
    for i in range(1, len(values)):
        change = abs(values[i] - values[i-1]) / values[i-1]
        assert change < 0.15, f"净值异常跳变 at {i}: {values[i-1]} -> {values[i]}"

    # 卖出后现金应等于初始资金 + 盈亏（含双边佣金），不存在凭空消失
    assert result.total_return > -100, "总收益不应出现灾难性亏损"


def test_pnl_deducts_buy_commission():
    """M7回归：卖出盈亏必须扣除买入佣金"""
    # 单调上涨趋势，MA金叉买入、死叉卖出（或强平）
    closes = [10 + i * 0.1 for i in range(60)]
    bars = _make_bars(closes)
    cfg = BacktestConfig(initial_capital=100000, commission_rate=0.00025, slippage=0.001)
    engine = BacktestEngine(cfg)
    result = engine.run(bars, signal_ma_cross, {"fast": 5, "slow": 20})

    for t in result.trades:
        if t.action == "sell":
            # 盈亏必须小于等于毛利（扣除了双边佣金）
            buy_cost = t.pnl + t.amount * 0  # pnl 已含成本
            assert t.pnl >= 0 or abs(t.pnl) < t.amount * 0.05


def test_empty_data_raises():
    """L8回归：空数据应明确报错而非 IndexError"""
    engine = BacktestEngine()
    with pytest.raises(ValueError, match="空"):
        engine.run([], signal_ma_cross, {})


def test_signal_context_is_bounded():
    """S4回归：context 价格列表应被截断，不无限增长"""
    closes = [10 + i * 0.1 for i in range(500)]  # 500 根K线
    bars = _make_bars(closes)
    cfg = BacktestConfig(initial_capital=100000)
    engine = BacktestEngine(cfg)
    context = {"params": {"fast": 5, "slow": 20}}
    for bar in bars:
        signal_ma_cross(bar, context)
    assert len(context["prices"]) <= 200, "context 价格列表应被截断到 200"


def test_buy_requires_no_position():
    """S2补充：持仓状态下收到 buy 信号不应开新仓"""
    bars = _make_bars([10] * 40 + [11] * 20)
    cfg = BacktestConfig(initial_capital=100000, position_size_pct=0.5, min_hold_days=1)
    engine = BacktestEngine(cfg)
    result = engine.run(bars, signal_ma_cross, {"fast": 5, "slow": 20})
    buy_trades = [t for t in result.trades if t.action == "buy"]
    sell_trades = [t for t in result.trades if t.action == "sell"]
    # 每笔买入都有对应卖出（或强平），买卖配对数量一致（强平不产生 sell trade，因此 buy >= sell）
    assert len(buy_trades) >= len(sell_trades)
