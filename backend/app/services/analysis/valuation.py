"""
估值分析服务
"""
from typing import Dict, Optional
from app.utils.financial_math import (
    calculate_pe, calculate_pb, calculate_ps,
    calculate_ev_ebitda, calculate_dcf
)

class ValuationService:
    """估值分析服务"""
    
    def analyze(self, data: Dict) -> Dict:
        """综合估值分析"""
        result = {
            "pe": self._calculate_pe(data),
            "pb": self._calculate_pb(data),
            "ps": self._calculate_ps(data),
            "ev_ebitda": self._calculate_ev_ebitda(data),
            "dcf_value": self._calculate_dcf(data)
        }
        result["valuation_level"] = self._get_valuation_level(result)
        return result
    
    def _calculate_pe(self, data: Dict) -> Optional[float]:
        price = data.get("price", 0)
        eps = data.get("eps", 0)
        return calculate_pe(price, eps)
    
    def _calculate_pb(self, data: Dict) -> Optional[float]:
        price = data.get("price", 0)
        bvps = data.get("bvps", 0)
        return calculate_pb(price, bvps)
    
    def _calculate_ps(self, data: Dict) -> Optional[float]:
        market_cap = data.get("market_cap", 0)
        revenue = data.get("revenue", 0)
        return calculate_ps(market_cap, revenue)
    
    def _calculate_ev_ebitda(self, data: Dict) -> Optional[float]:
        market_cap = data.get("market_cap", 0)
        total_debt = data.get("total_debt", 0)
        cash = data.get("cash", 0)
        ebitda = data.get("ebitda", 0)
        return calculate_ev_ebitda(market_cap, total_debt, cash, ebitda)
    
    def _calculate_dcf(self, data: Dict) -> Optional[float]:
        fcf_list = data.get("fcf_list", [])
        wacc = data.get("wacc", 0.1)
        terminal_growth = data.get("terminal_growth", 0.03)
        years = data.get("years", 5)
        if not fcf_list:
            return None
        return calculate_dcf(fcf_list, wacc, terminal_growth, years)
    
    def _get_valuation_level(self, result: Dict) -> str:
        pe = result.get("pe")
        if pe is None:
            return "unknown"
        if pe < 0:
            return "loss"
        if pe < 15:
            return "undervalued"
        if pe < 25:
            return "fair"
        if pe < 50:
            return "overvalued"
        return "highly_overvalued"
