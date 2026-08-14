"""
金融计算工具库
所有公式严格按金融学原理和会计准则实现
"""
from typing import Optional, List, Dict

def calculate_pe(price: float, eps: float) -> Optional[float]:
    """市盈率 (P/E Ratio)"""
    if eps == 0:
        return None
    return price / eps

def calculate_pb(price: float, bvps: float) -> Optional[float]:
    """市净率 (P/B Ratio)"""
    if bvps == 0:
        return None
    return price / bvps

def calculate_ps(market_cap: float, revenue: float) -> Optional[float]:
    """市销率 (P/S Ratio)"""
    if revenue == 0:
        return None
    return market_cap / revenue

def calculate_roe(net_income: float, avg_equity: float) -> Optional[float]:
    """净资产收益率 (ROE)"""
    if avg_equity == 0:
        return None
    return net_income / avg_equity

def calculate_roa(net_income: float, avg_total_assets: float) -> Optional[float]:
    """总资产收益率 (ROA)"""
    if avg_total_assets == 0:
        return None
    return net_income / avg_total_assets

def calculate_gross_margin(revenue: float, cost_of_goods: float) -> Optional[float]:
    """毛利率 (Gross Margin)"""
    if revenue == 0:
        return None
    return (revenue - cost_of_goods) / revenue

def calculate_net_margin(net_income: float, revenue: float) -> Optional[float]:
    """净利率 (Net Margin)"""
    if revenue == 0:
        return None
    return net_income / revenue

def dupont_analysis(net_income: float, revenue: float, avg_assets: float, avg_equity: float) -> Dict:
    """杜邦分析分解"""
    net_profit_margin = net_income / revenue if revenue != 0 else 0
    asset_turnover = revenue / avg_assets if avg_assets != 0 else 0
    equity_multiplier = avg_assets / avg_equity if avg_equity != 0 else 0
    roe = net_profit_margin * asset_turnover * equity_multiplier
    return {
        "roe": roe,
        "net_profit_margin": net_profit_margin,
        "asset_turnover": asset_turnover,
        "equity_multiplier": equity_multiplier
    }

def calculate_debt_ratio(total_liabilities: float, total_assets: float) -> Optional[float]:
    """资产负债率"""
    if total_assets == 0:
        return None
    return total_liabilities / total_assets

def calculate_current_ratio(current_assets: float, current_liabilities: float) -> Optional[float]:
    """流动比率"""
    if current_liabilities == 0:
        return None
    return current_assets / current_liabilities

def calculate_quick_ratio(current_assets: float, inventory: float, current_liabilities: float) -> Optional[float]:
    """速动比率"""
    if current_liabilities == 0:
        return None
    return (current_assets - inventory) / current_liabilities

def calculate_interest_coverage(ebit: float, interest_expense: float) -> Optional[float]:
    """利息保障倍数"""
    if interest_expense == 0:
        return None
    return ebit / interest_expense

def calculate_revenue_growth(current_revenue: float, previous_revenue: float) -> Optional[float]:
    """营收增长率"""
    if previous_revenue == 0:
        return None
    return (current_revenue - previous_revenue) / previous_revenue

def calculate_net_income_growth(current_income: float, previous_income: float) -> Optional[float]:
    """净利润增长率"""
    if previous_income == 0:
        return None
    return (current_income - previous_income) / previous_income

def calculate_cagr(begin_value: float, end_value: float, years: int) -> Optional[float]:
    """复合年增长率 (CAGR)"""
    if begin_value == 0 or years == 0:
        return None
    ratio = end_value / begin_value
    if ratio <= 0:
        return None  # 负底数分数次幂会产生复数，直接返回 None
    return ratio ** (1 / years) - 1

def calculate_altman_z_score(
    working_capital: float,
    total_assets: float,
    retained_earnings: float,
    ebit: float,
    market_cap: float,
    total_liabilities: float,
    revenue: float
) -> Dict:
    """Altman Z-Score 破产预测模型"""
    if total_assets == 0 or total_liabilities == 0:
        return {"z_score": None, "zone": "unknown"}
    x1 = working_capital / total_assets
    x2 = retained_earnings / total_assets
    x3 = ebit / total_assets
    x4 = market_cap / total_liabilities
    x5 = revenue / total_assets
    z_score = 1.2 * x1 + 1.4 * x2 + 3.3 * x3 + 0.6 * x4 + 1.0 * x5
    if z_score > 2.99:
        zone = "safe"
    elif z_score > 1.81:
        zone = "gray"
    else:
        zone = "danger"
    return {"z_score": z_score, "zone": zone, "x1": x1, "x2": x2, "x3": x3, "x4": x4, "x5": x5}

def calculate_ma(prices: List[float], period: int) -> List[float]:
    """移动平均线 (MA)"""
    if period < 1 or len(prices) < period:
        return []
    return [sum(prices[i-period:i]) / period for i in range(period, len(prices) + 1)]

def calculate_ema(prices: List[float], period: int) -> List[float]:
    """指数移动平均 (EMA)"""
    if not prices or period < 1:
        return []
    multiplier = 2 / (period + 1)
    ema = [prices[0]]
    for price in prices[1:]:
        ema.append((price - ema[-1]) * multiplier + ema[-1])
    return ema

def calculate_macd(prices: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict:
    """MACD 指标"""
    ema_fast = calculate_ema(prices, fast)
    ema_slow = calculate_ema(prices, slow)
    min_len = min(len(ema_fast), len(ema_slow))
    macd_line = [f - s for f, s in zip(ema_fast[-min_len:], ema_slow[-min_len:])]
    signal_line = calculate_ema(macd_line, signal)
    histogram = [m - s for m, s in zip(macd_line, signal_line)]
    return {"macd": macd_line, "signal": signal_line, "histogram": histogram}

def calculate_rsi(prices: List[float], period: int = 14) -> List[float]:
    """相对强弱指数 (RSI)

    标准 Wilder 平滑算法：
    - avg_loss == 0 且 avg_gain > 0 → RSI = 100（极度超买）
    - avg_gain == 0 且 avg_loss == 0 → RSI = 50（中性）
    - 其余情况按 RS 公式计算
    """
    if len(prices) < period + 1:
        return []
    if period <= 0:
        return []
    deltas = [prices[i] - prices[i-1] for i in range(1, len(prices))]
    gains = [d if d > 0 else 0 for d in deltas]
    losses = [-d if d < 0 else 0 for d in deltas]
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    rsi = []
    # 标准 RSI 从 period-1 开始（第一个基于初始 SMA 的值）
    for i in range(period - 1, len(deltas)):
        if i >= period:
            avg_gain = (avg_gain * (period - 1) + gains[i]) / period
            avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        if avg_loss == 0:
            rsi.append(100 if avg_gain > 0 else 50)
        elif avg_gain == 0:
            rsi.append(0)
        else:
            rs = avg_gain / avg_loss
            rsi.append(100 - (100 / (1 + rs)))
    return rsi

def calculate_kdj(high: List[float], low: List[float], close: List[float], n: int = 9) -> Dict:
    """KDJ 指标"""
    if len(close) < n:
        return {"k": [], "d": [], "j": []}
    k_values = [50]
    d_values = [50]
    for i in range(n - 1, len(close)):
        period_high = max(high[i-n+1:i+1])
        period_low = min(low[i-n+1:i+1])
        if period_high == period_low:
            rsv = 50
        else:
            rsv = (close[i] - period_low) / (period_high - period_low) * 100
        k = 2/3 * k_values[-1] + 1/3 * rsv
        d = 2/3 * d_values[-1] + 1/3 * k
        k_values.append(k)
        d_values.append(d)
    j_values = [3 * k - 2 * d for k, d in zip(k_values, d_values)]
    return {"k": k_values[1:], "d": d_values[1:], "j": j_values[1:]}

def calculate_ev_ebitda(
    market_cap: float,
    total_debt: float,
    cash: float,
    ebitda: float
) -> Optional[float]:
    """企业价值/EBITDA (EV/EBITDA)"""
    if ebitda == 0:
        return None
    ev = market_cap + total_debt - cash
    return ev / ebitda


def calculate_dcf(
    free_cash_flows: List[float],
    wacc: float,
    terminal_growth: float = 0.02,
    terminal_value_multiple: float = 10.0
) -> Dict:
    """贴现现金流模型 (DCF)"""
    if not free_cash_flows or wacc == 0:
        return {"dcf_value": None, "terminal_value": None, "pv_fcfs": []}

    pv_fcfs = []
    for i, fcf in enumerate(free_cash_flows):
        pv = fcf / (1 + wacc) ** (i + 1)
        pv_fcfs.append(pv)

    # 终值
    last_fcf = free_cash_flows[-1]
    terminal_value = last_fcf * (1 + terminal_growth) / (wacc - terminal_growth) if wacc > terminal_growth else last_fcf * terminal_value_multiple
    pv_terminal = terminal_value / (1 + wacc) ** len(free_cash_flows)

    dcf_value = sum(pv_fcfs) + pv_terminal

    return {
        "dcf_value": dcf_value,
        "terminal_value": terminal_value,
        "pv_terminal": pv_terminal,
        "pv_fcfs": pv_fcfs,
        "sum_pv_fcfs": sum(pv_fcfs)
    }


def calculate_risk_score(financial_data: Dict) -> float:
    """综合风险评分 (0-100分，分数越高风险越大)"""
    score = 0
    pe = financial_data.get("pe", 0)
    pe_score = min(pe / 50 * 100, 100) if pe > 0 else 80
    score += pe_score * 0.3
    debt_ratio = financial_data.get("debt_ratio", 0.5)
    current_ratio = financial_data.get("current_ratio", 1.5)
    debt_score = debt_ratio * 100
    current_score = max(0, (2 - current_ratio) * 50)
    health_score = (debt_score + current_score) / 2
    score += health_score * 0.4
    revenue_growth = financial_data.get("revenue_growth", 0)
    growth_score = max(0, (1 - revenue_growth) * 50)
    score += growth_score * 0.2
    rsi = financial_data.get("rsi", 50)
    tech_score = abs(rsi - 50) * 2
    score += tech_score * 0.1
    return min(100, max(0, score))


# ─── 扩展技术指标 ───

def calculate_bollinger(prices: List[float], period: int = 20, std_dev: float = 2.0) -> Dict:
    """布林带 BOLL"""
    if len(prices) < period or period < 2:
        return {"middle": [], "upper": [], "lower": [], "width": []}
    import statistics
    middle = calculate_ma(prices, period)
    upper = []
    lower = []
    width = []
    for i in range(period - 1, len(prices)):
        window = prices[i - period + 1:i + 1]
        std = statistics.stdev(window)
        mid = middle[i - period + 1]
        upper.append(mid + std_dev * std)
        lower.append(mid - std_dev * std)
        width.append(2 * std_dev * std)
    return {"middle": middle, "upper": upper, "lower": lower, "width": width}


def calculate_obv(prices: List[float], volumes: List[float]) -> List[float]:
    """能量潮 OBV"""
    if len(prices) < 2 or len(prices) != len(volumes):
        return []
    obv = [0.0]
    for i in range(1, len(prices)):
        if prices[i] > prices[i - 1]:
            obv.append(obv[-1] + volumes[i])
        elif prices[i] < prices[i - 1]:
            obv.append(obv[-1] - volumes[i])
        else:
            obv.append(obv[-1])
    return obv


def calculate_bias(prices: List[float], period: int = 6) -> List[float]:
    """乖离率 BIAS"""
    ma = calculate_ma(prices, period)
    bias = []
    for i in range(len(ma)):
        idx = i + period - 1
        if ma[i] != 0:
            bias.append((prices[idx] - ma[i]) / ma[i] * 100)
        else:
            bias.append(0)
    return bias


def calculate_wr(high: List[float], low: List[float], close: List[float], period: int = 14) -> List[float]:
    """威廉指标 WR"""
    if len(close) < period:
        return []
    wr = []
    for i in range(period - 1, len(close)):
        highest = max(high[i - period + 1:i + 1])
        lowest = min(low[i - period + 1:i + 1])
        if highest == lowest:
            wr.append(-50)
        else:
            wr.append((highest - close[i]) / (highest - lowest) * -100)
    return wr


def calculate_cci(high: List[float], low: List[float], close: List[float], period: int = 20) -> List[float]:
    """商品通道指数 CCI"""
    if len(close) < period:
        return []
    tp = [(h + l + c) / 3 for h, l, c in zip(high, low, close)]
    ma_tp = calculate_ma(tp, period)
    cci = []
    for i in range(len(ma_tp)):
        idx_start = i
        idx_end = i + period
        window_tp = tp[idx_start:idx_end]
        mean_dev = sum(abs(t - ma_tp[i]) for t in window_tp) / period
        if mean_dev == 0:
            cci.append(0)
        else:
            cci.append((tp[idx_end - 1] - ma_tp[i]) / (0.015 * mean_dev))
    return cci


def calculate_dmi(high: List[float], low: List[float], close: List[float], period: int = 14) -> Dict:
    """趋向指标 DMI (+DI, -DI, ADX)"""
    if len(close) < period + 1:
        return {"pdi": [], "mdi": [], "adx": []}

    tr = []
    pdm = []
    ndm = []
    for i in range(1, len(close)):
        h_diff = high[i] - high[i - 1]
        l_diff = low[i - 1] - low[i]
        tr.append(max(high[i] - low[i], abs(high[i] - close[i - 1]), abs(low[i] - close[i - 1])))
        pdm.append(h_diff if h_diff > 0 and h_diff > l_diff else 0)
        ndm.append(l_diff if l_diff > 0 and l_diff > h_diff else 0)

    # Wilder smoothing
    atr = sum(tr[:period]) / period
    spdm = sum(pdm[:period]) / period
    sndm = sum(ndm[:period]) / period
    atr_list = [atr]
    pdi_list = [spdm / atr * 100 if atr else 0]
    mdi_list = [sndm / atr * 100 if atr else 0]

    for i in range(period, len(tr)):
        atr = (atr * (period - 1) + tr[i]) / period
        spdm = (spdm * (period - 1) + pdm[i]) / period
        sndm = (sndm * (period - 1) + ndm[i]) / period
        atr_list.append(atr)
        pdi_list.append(spdm / atr * 100 if atr else 0)
        mdi_list.append(sndm / atr * 100 if atr else 0)

    # ADX
    adx = []
    adx_smooth = 0
    for i in range(len(pdi_list)):
        denom = pdi_list[i] + mdi_list[i]
        dx = abs(pdi_list[i] - mdi_list[i]) / denom * 100 if denom else 0
        if i == 0:
            adx_smooth = dx
        else:
            adx_smooth = (adx_smooth * (period - 1) + dx) / period
        adx.append(adx_smooth)

    return {"pdi": pdi_list, "mdi": mdi_list, "adx": adx}


def calculate_sar(high: List[float], low: List[float], acceleration: float = 0.02, max_accel: float = 0.2) -> List[float]:
    """抛物线转向 SAR"""
    if len(high) < 2:
        return []
    sar = [low[0]]
    ep = high[0]
    af = acceleration
    is_uptrend = True

    for i in range(1, len(high)):
        prev_sar = sar[-1]
        new_sar = prev_sar + af * (ep - prev_sar)

        if is_uptrend:
            new_sar = min(new_sar, low[i - 1], low[i - 2] if i >= 2 else low[i - 1])
            if low[i] < new_sar:
                is_uptrend = False
                new_sar = ep
                ep = low[i]
                af = acceleration
            else:
                if high[i] > ep:
                    ep = high[i]
                    af = min(af + acceleration, max_accel)
        else:
            new_sar = max(new_sar, high[i - 1], high[i - 2] if i >= 2 else high[i - 1])
            if high[i] > new_sar:
                is_uptrend = True
                new_sar = ep
                ep = high[i]
                af = acceleration
            else:
                if low[i] < ep:
                    ep = low[i]
                    af = min(af + acceleration, max_accel)
        sar.append(round(new_sar, 4))

    return sar
