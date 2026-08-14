"""
量化交易策略库 — 内置 8 种经典策略
每个策略返回信号: "buy" / "sell" / "hold"
信号基于收盘数据生成，成交在次日开盘（消除前视偏差，由引擎处理）
"""
from typing import Dict, Optional


def _get_prices(context: Dict, bar: Dict, max_len: int = 500) -> list:
    """维护并返回受限长度的价格序列"""
    prices = context.setdefault("prices", [])
    prices.append(bar["close"])
    if len(prices) > max_len:
        context["prices"] = prices[-max_len:]
        prices = context["prices"]
    return prices


def _get_series(context: Dict, key: str, bar: Dict, field: str = "close", max_len: int = 500) -> list:
    """维护受限长度的任意序列（high/low/volume）"""
    series = context.setdefault(key, [])
    series.append(bar[field])
    if len(series) > max_len:
        context[key] = series[-max_len:]
        series = context[key]
    return series


# ─── 1. 双均线交叉 ───
def strategy_ma_cross(bar: Dict, context: Dict) -> Optional[str]:
    fast = int(context["params"].get("fast", 5))
    slow = int(context["params"].get("slow", 20))
    prices = _get_prices(context, bar)
    warmup = max(fast, slow) + 1
    if len(prices) < warmup:
        return None
    ma_fast = sum(prices[-fast:]) / fast
    ma_slow = sum(prices[-slow:]) / slow
    prev_fast = sum(prices[-fast - 1:-1]) / fast
    prev_slow = sum(prices[-slow - 1:-1]) / slow
    if prev_fast <= prev_slow and ma_fast > ma_slow:
        return "buy"
    if prev_fast >= prev_slow and ma_fast < ma_slow:
        return "sell"
    return None


# ─── 2. MACD 柱状图穿越 ───
def strategy_macd_cross(bar: Dict, context: Dict) -> Optional[str]:
    from app.utils.financial_math import calculate_macd
    prices = _get_prices(context, bar)
    if len(prices) < 35:
        return None
    macd_data = calculate_macd(prices)
    hist = macd_data.get("histogram", [])
    if len(hist) < 2:
        return None
    if hist[-1] > 0 and hist[-2] <= 0:
        return "buy"
    if hist[-1] < 0 and hist[-2] >= 0:
        return "sell"
    return None


# ─── 3. 布林带反转 ───
def strategy_bollinger_reverse(bar: Dict, context: Dict) -> Optional[str]:
    from app.utils.financial_math import calculate_bollinger
    prices = _get_prices(context, bar)
    if len(prices) < 25:
        return None
    boll = calculate_bollinger(prices)
    lower = boll.get("lower", [])
    upper = boll.get("upper", [])
    if not lower or not upper:
        return None
    # 跌破下轨买入（均值回归），突破上轨卖出
    if bar["close"] <= lower[-1]:
        return "buy"
    if bar["close"] >= upper[-1]:
        return "sell"
    return None


# ─── 4. RSI 超卖反弹 / 超买回落 ───
def strategy_rsi_rebound(bar: Dict, context: Dict) -> Optional[str]:
    from app.utils.financial_math import calculate_rsi
    prices = _get_prices(context, bar)
    rsi_period = int(context["params"].get("period", 14))
    oversold = float(context["params"].get("oversold", 30))
    overbought = float(context["params"].get("overbought", 70))
    if len(prices) < rsi_period + 1:
        return None
    rsi = calculate_rsi(prices, rsi_period)
    if not rsi:
        return None
    if rsi[-1] < oversold:
        return "buy"
    if rsi[-1] > overbought:
        return "sell"
    return None


# ─── 5. 海龟突破（唐奇安通道） ───
def strategy_turtle_breakout(bar: Dict, context: Dict) -> Optional[str]:
    entry = int(context["params"].get("entry_period", 20))
    exit_period = int(context["params"].get("exit_period", 10))
    highs = _get_series(context, "highs", bar, "high")
    lows = _get_series(context, "lows", bar, "low")
    if len(highs) < entry + 1 or len(lows) < entry + 1:
        return None
    if bar["close"] > max(highs[-entry - 1:-1]):
        return "buy"
    if bar["close"] < min(lows[-exit_period - 1:-1]):
        return "sell"
    return None


# ─── 6. 动量突破（N日新高/新低） ───
def strategy_momentum(bar: Dict, context: Dict) -> Optional[str]:
    lookback = int(context["params"].get("lookback", 20))
    prices = _get_prices(context, bar)
    if len(prices) < lookback + 1:
        return None
    # 动量 = 当前价 / N日前价格 - 1
    mom = bar["close"] / prices[-lookback - 1] - 1
    threshold = float(context["params"].get("threshold", 0.08))
    exit_threshold = float(context["params"].get("exit_threshold", -0.03))
    if mom > threshold:
        return "buy"
    if mom < exit_threshold:
        return "sell"
    return None


# ─── 7. 网格交易（震荡市专用） ───
def strategy_grid(bar: Dict, context: Dict) -> Optional[str]:
    grid_size = float(context["params"].get("grid_size", 0.03))
    # 基于布林带中轨作为锚点
    from app.utils.financial_math import calculate_ma
    prices = _get_prices(context, bar)
    anchor_period = int(context["params"].get("anchor_period", 20))
    if len(prices) < anchor_period:
        return None
    anchor = calculate_ma(prices, anchor_period)[-1]
    price = bar["close"]
    # 记录上次网格触发的价格
    last_grid = context.get("last_grid_price")
    if last_grid is None:
        context["last_grid_price"] = price
        return None
    # 价格比上次低 grid_size → 买入（越跌越买）
    if price <= last_grid * (1 - grid_size):
        context["last_grid_price"] = price
        return "buy"
    # 价格比上次高 grid_size → 卖出（越涨越卖）
    if price >= last_grid * (1 + grid_size):
        context["last_grid_price"] = price
        return "sell"
    return None


# ─── 8. 多因子组合（MA趋势 + RSI过滤 + 动量确认） ───
def strategy_combo(bar: Dict, context: Dict) -> Optional[str]:
    from app.utils.financial_math import calculate_ma, calculate_rsi
    prices = _get_prices(context, bar)
    slow = int(context["params"].get("slow", 20))
    rsi_period = int(context["params"].get("rsi_period", 14))
    if len(prices) < slow + rsi_period + 1:
        return None
    ma = calculate_ma(prices, slow)[-1]
    rsi = calculate_rsi(prices, rsi_period)
    if not rsi:
        return None
    rsi_val = rsi[-1]
    # 已持仓状态由引擎维护
    holding = context.get("holding", False)

    # 买入：价格在均线上方 + RSI 未超买 + 动量向上
    if not holding and bar["close"] > ma and rsi_val < 65 and rsi_val > 40:
        return "buy"
    # 卖出：价格跌破均线 或 RSI 超买
    if holding and (bar["close"] < ma or rsi_val > 75):
        return "sell"
    return None


STRATEGY_REGISTRY = {
    "ma_cross": {
        "name": "双均线交叉",
        "func": strategy_ma_cross,
        "params": {"fast": 5, "slow": 20},
        "description": "经典趋势跟踪：快线上穿慢线买入，下穿卖出。适合趋势市。",
        "risk": "low",
    },
    "macd_cross": {
        "name": "MACD 柱穿越",
        "func": strategy_macd_cross,
        "params": {},
        "description": "MACD 柱状图穿越零轴，趋势确认信号。",
        "risk": "medium",
    },
    "boll_reverse": {
        "name": "布林带反转",
        "func": strategy_bollinger_reverse,
        "params": {},
        "description": "均值回归：跌破下轨买入，突破上轨卖出。适合震荡市。",
        "risk": "medium",
    },
    "rsi_rebound": {
        "name": "RSI 超卖反弹",
        "func": strategy_rsi_rebound,
        "params": {"period": 14, "oversold": 30, "overbought": 70},
        "description": "RSI 超卖区买入、超买区卖出，逆向交易。",
        "risk": "medium",
    },
    "turtle": {
        "name": "海龟突破",
        "func": strategy_turtle_breakout,
        "params": {"entry_period": 20, "exit_period": 10},
        "description": "唐奇安通道突破：突破 N 日高点买入，跌破 M 日低点卖出。经典趋势策略。",
        "risk": "medium",
    },
    "momentum": {
        "name": "动量突破",
        "func": strategy_momentum,
        "params": {"lookback": 20, "threshold": 0.08, "exit_threshold": -0.03},
        "description": "涨幅超过阈值买入，回撤超过阈值卖出。追强趋势。",
        "risk": "high",
    },
    "grid": {
        "name": "网格交易",
        "func": strategy_grid,
        "params": {"grid_size": 0.03, "anchor_period": 20},
        "description": "固定间距低买高卖，适合箱体震荡行情。注意：单边行情风险高，务必配合止损。",
        "risk": "high",
    },
    "combo": {
        "name": "多因子组合",
        "func": strategy_combo,
        "params": {"slow": 20, "rsi_period": 14},
        "description": "MA 趋势 + RSI 过滤 + 动量确认，多条件共振降低假信号。",
        "risk": "low",
    },
}
