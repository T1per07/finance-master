"""
技术分析服务 - 含全部主流技术指标
"""
from typing import Dict, List
from app.utils.financial_math import (
    calculate_ma, calculate_ema, calculate_macd,
    calculate_rsi, calculate_kdj, calculate_bollinger,
    calculate_obv, calculate_bias, calculate_wr,
    calculate_cci, calculate_dmi, calculate_sar
)

class TechnicalService:
    """技术分析服务"""

    def analyze(self, prices: List[float], highs: List[float] = None, lows: List[float] = None,
                volumes: List[float] = None) -> Dict:
        """综合技术分析"""
        result = {
            "ma5": calculate_ma(prices, 5),
            "ma10": calculate_ma(prices, 10),
            "ma20": calculate_ma(prices, 20),
            "ema12": calculate_ema(prices, 12),
            "ema26": calculate_ema(prices, 26),
            "macd": calculate_macd(prices),
            "rsi": calculate_rsi(prices),
            "boll": calculate_bollinger(prices),
        }

        if highs and lows and len(highs) == len(lows) == len(prices):
            result["kdj"] = calculate_kdj(highs, lows, prices)
            result["wr"] = calculate_wr(highs, lows, prices)
            result["cci"] = calculate_cci(highs, lows, prices)
            result["dmi"] = calculate_dmi(highs, lows, prices)
            result["sar"] = calculate_sar(highs, lows)
            result["bias"] = calculate_bias(prices)

        if volumes and len(volumes) == len(prices):
            result["obv"] = calculate_obv(prices, volumes)

        result["signal"] = self._generate_signal(result, prices)
        return result

    def _generate_signal(self, indicators: Dict, prices: List[float]) -> Dict:
        """生成综合交易信号"""
        signals = []

        # MA信号 — 真正的交叉事件检测（状态在上方≠当日上穿）
        ma5 = indicators.get("ma5", [])
        ma20 = indicators.get("ma20", [])
        if len(ma5) >= 2 and len(ma20) >= 2:
            # 注意 ma5 比 ma20 长，对齐到各自末尾（都对应最后一日）
            if ma5[-2] <= ma20[-2] and ma5[-1] > ma20[-1]:
                signals.append({"type": "ma_cross", "direction": "bullish", "desc": "5日均线上穿20日均线（金叉）"})
            elif ma5[-2] >= ma20[-2] and ma5[-1] < ma20[-1]:
                signals.append({"type": "ma_cross", "direction": "bearish", "desc": "5日均线下穿20日均线（死叉）"})

        # RSI信号
        rsi = indicators.get("rsi", [])
        if rsi:
            if rsi[-1] > 70:
                signals.append({"type": "rsi", "direction": "bearish", "desc": "RSI超买(>70)"})
            elif rsi[-1] < 30:
                signals.append({"type": "rsi", "direction": "bullish", "desc": "RSI超卖(<30)"})

        # MACD信号 — 柱状图穿越零轴（DIF-DEA 差值与零轴交叉）
        macd = indicators.get("macd", {})
        if macd.get("histogram"):
            hist = macd["histogram"]
            if len(hist) >= 2:
                if hist[-1] > 0 and hist[-2] <= 0:
                    signals.append({"type": "macd", "direction": "bullish", "desc": "MACD柱穿越零轴转多"})
                elif hist[-1] < 0 and hist[-2] >= 0:
                    signals.append({"type": "macd", "direction": "bearish", "desc": "MACD柱穿越零轴转空"})

        # KDJ信号
        kdj = indicators.get("kdj", {})
        k_vals = kdj.get("k", [])
        d_vals = kdj.get("d", [])
        if k_vals and d_vals:
            if k_vals[-1] > 80:
                signals.append({"type": "kdj", "direction": "bearish", "desc": "KDJ超买区(K>80)"})
            elif k_vals[-1] < 20:
                signals.append({"type": "kdj", "direction": "bullish", "desc": "KDJ超卖区(K<20)"})

        # BOLL信号
        boll = indicators.get("boll", {})
        upper = boll.get("upper", [])
        lower = boll.get("lower", [])
        if upper and lower and prices:
            if prices[-1] > upper[-1]:
                signals.append({"type": "boll", "direction": "bearish", "desc": "价格突破布林上轨"})
            elif prices[-1] < lower[-1]:
                signals.append({"type": "boll", "direction": "bullish", "desc": "价格跌破布林下轨"})

        # CCI信号
        cci = indicators.get("cci", [])
        if cci:
            if cci[-1] > 100:
                signals.append({"type": "cci", "direction": "bearish", "desc": "CCI超买(>100)"})
            elif cci[-1] < -100:
                signals.append({"type": "cci", "direction": "bullish", "desc": "CCI超卖(<-100)"})

        # WR信号
        wr = indicators.get("wr", [])
        if wr:
            if wr[-1] > -20:
                signals.append({"type": "wr", "direction": "bearish", "desc": "WR超买(>-20)"})
            elif wr[-1] < -80:
                signals.append({"type": "wr", "direction": "bullish", "desc": "WR超卖(<-80)"})

        # DMI信号
        dmi = indicators.get("dmi", {})
        pdi = dmi.get("pdi", [])
        mdi = dmi.get("mdi", [])
        adx = dmi.get("adx", [])
        if pdi and mdi and adx:
            if adx[-1] > 25 and pdi[-1] > mdi[-1]:
                signals.append({"type": "dmi", "direction": "bullish", "desc": "ADX>25, +DI>-DI, 趋势上涨"})
            elif adx[-1] > 25 and mdi[-1] > pdi[-1]:
                signals.append({"type": "dmi", "direction": "bearish", "desc": "ADX>25, -DI>+DI, 趋势下跌"})

        # 综合判断
        bullish = sum(1 for s in signals if s["direction"] == "bullish")
        bearish = sum(1 for s in signals if s["direction"] == "bearish")

        if bullish > bearish + 1:
            overall = "bullish"
        elif bearish > bullish + 1:
            overall = "bearish"
        else:
            overall = "neutral"

        return {
            "overall": overall,
            "signals": signals,
            "bullish_count": bullish,
            "bearish_count": bearish
        }
