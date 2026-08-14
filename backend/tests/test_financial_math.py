"""
金融计算工具测试
"""
import pytest
from app.utils.financial_math import (
    calculate_pe, calculate_pb, calculate_ps,
    calculate_roe, calculate_roa, calculate_gross_margin,
    calculate_net_margin, calculate_debt_ratio,
    calculate_current_ratio, calculate_quick_ratio,
    calculate_revenue_growth, calculate_net_income_growth,
    calculate_cagr, calculate_altman_z_score,
    calculate_ma, calculate_ema, calculate_macd, calculate_rsi,
    calculate_risk_score, dupont_analysis
)

# ==================== 估值分析测试 ====================

def test_calculate_pe():
    assert calculate_pe(100, 5) == 20
    assert calculate_pe(100, 0) is None
    assert calculate_pe(100, -2) == -50

def test_calculate_pb():
    assert calculate_pb(100, 20) == 5
    assert calculate_pb(100, 0) is None

def test_calculate_ps():
    assert calculate_ps(1000, 100) == 10
    assert calculate_ps(1000, 0) is None

# ==================== 盈利能力测试 ====================

def test_calculate_roe():
    assert calculate_roe(1000, 5000) == 0.2
    assert calculate_roe(1000, 0) is None

def test_calculate_roa():
    assert calculate_roa(1000, 20000) == 0.05
    assert calculate_roa(1000, 0) is None

def test_calculate_gross_margin():
    assert calculate_gross_margin(10000, 6000) == 0.4
    assert calculate_gross_margin(0, 6000) is None

def test_calculate_net_margin():
    assert calculate_net_margin(1000, 10000) == 0.1
    assert calculate_net_margin(1000, 0) is None

def test_dupont_analysis():
    result = dupont_analysis(1000, 10000, 20000, 5000)
    assert abs(result['roe'] - 0.2) < 0.001
    assert abs(result['net_profit_margin'] - 0.1) < 0.001
    assert abs(result['asset_turnover'] - 0.5) < 0.001
    assert abs(result['equity_multiplier'] - 4) < 0.001

# ==================== 偿债能力测试 ====================

def test_calculate_debt_ratio():
    assert calculate_debt_ratio(12000, 20000) == 0.6
    assert calculate_debt_ratio(12000, 0) is None

def test_calculate_current_ratio():
    assert calculate_current_ratio(8000, 5000) == 1.6
    assert calculate_current_ratio(8000, 0) is None

def test_calculate_quick_ratio():
    assert calculate_quick_ratio(8000, 2000, 5000) == 1.2
    assert calculate_quick_ratio(8000, 2000, 0) is None

# ==================== 成长性测试 ====================

def test_calculate_revenue_growth():
    assert calculate_revenue_growth(12000, 10000) == 0.2
    assert calculate_revenue_growth(12000, 0) is None

def test_calculate_net_income_growth():
    assert calculate_net_income_growth(1200, 1000) == 0.2
    assert calculate_net_income_growth(1200, 0) is None

def test_calculate_cagr():
    assert abs(calculate_cagr(100, 200, 5) - 0.1487) < 0.001
    assert calculate_cagr(0, 200, 5) is None

# ==================== Z-Score测试 ====================

def test_calculate_altman_z_score():
    result = calculate_altman_z_score(
        working_capital=5000,
        total_assets=20000,
        retained_earnings=3000,
        ebit=2000,
        market_cap=50000,
        total_liabilities=12000,
        revenue=10000
    )
    assert result['z_score'] is not None
    assert result['zone'] in ['safe', 'gray', 'danger']

# ==================== 技术分析测试 ====================

def test_calculate_ma():
    prices = [10, 11, 12, 13, 14, 15]
    ma = calculate_ma(prices, 3)
    assert len(ma) == 4
    assert abs(ma[0] - 11) < 0.001

def test_calculate_ema():
    prices = [10, 11, 12, 13, 14, 15]
    ema = calculate_ema(prices, 3)
    assert len(ema) == 6

def test_calculate_rsi():
    prices = [44, 44.34, 44.09, 43.61, 44.33, 44.83, 45.10, 45.42, 45.84, 46.08]
    rsi = calculate_rsi(prices, 5)
    assert len(rsi) > 0
    assert all(0 <= r <= 100 for r in rsi)

def test_rsi_up_only_is_100():
    """回归测试：连续上涨（无亏损区间）RSI 必须为 100，而非反向的 0"""
    prices = [10 + i for i in range(20)]
    rsi = calculate_rsi(prices, 14)
    assert rsi[-1] == 100

def test_rsi_down_only_is_0():
    """回归测试：连续下跌（无盈利区间）RSI 必须为 0"""
    prices = [30 - i for i in range(20)]
    rsi = calculate_rsi(prices, 14)
    assert rsi[-1] == 0

def test_rsi_flat_is_50():
    """横盘（无涨跌）RSI 应为 50 中性"""
    prices = [10] * 20
    rsi = calculate_rsi(prices, 14)
    assert rsi[-1] == 50

def test_rsi_zero_period_returns_empty():
    assert calculate_rsi([1, 2, 3], 0) == []

# ==================== 风险评分测试 ====================

def test_calculate_risk_score():
    data = {
        'pe': 20,
        'debt_ratio': 0.5,
        'current_ratio': 1.5,
        'revenue_growth': 0.1,
        'rsi': 50
    }
    score = calculate_risk_score(data)
    assert 0 <= score <= 100
