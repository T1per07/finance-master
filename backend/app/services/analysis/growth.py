"""
成长性分析服务
"""
from typing import Dict, Optional, List
from app.utils.financial_math import (
    calculate_revenue_growth, calculate_net_income_growth, calculate_cagr
)

class GrowthService:
    """成长性分析服务"""
    
    def analyze(self, data: Dict) -> Dict:
        """综合成长性分析"""
        result = {
            "revenue_growth": self._calculate_revenue_growth(data),
            "net_income_growth": self._calculate_net_income_growth(data),
            "revenue_cagr": self._calculate_revenue_cagr(data),
            "net_income_cagr": self._calculate_net_income_cagr(data)
        }
        result["growth_level"] = self._get_growth_level(result)
        return result
    
    def _calculate_revenue_growth(self, data: Dict) -> Optional[float]:
        current = data.get("current_revenue", 0)
        previous = data.get("previous_revenue", 0)
        return calculate_revenue_growth(current, previous)
    
    def _calculate_net_income_growth(self, data: Dict) -> Optional[float]:
        current = data.get("current_net_income", 0)
        previous = data.get("previous_net_income", 0)
        return calculate_net_income_growth(current, previous)
    
    def _calculate_revenue_cagr(self, data: Dict) -> Optional[float]:
        revenue_list = data.get("revenue_list", [])
        if len(revenue_list) < 2:
            return None
        return calculate_cagr(revenue_list[0], revenue_list[-1], len(revenue_list) - 1)
    
    def _calculate_net_income_cagr(self, data: Dict) -> Optional[float]:
        income_list = data.get("net_income_list", [])
        if len(income_list) < 2:
            return None
        return calculate_cagr(income_list[0], income_list[-1], len(income_list) - 1)
    
    def _get_growth_level(self, result: Dict) -> str:
        revenue_growth = result.get("revenue_growth")
        if revenue_growth is None:
            return "unknown"
        if revenue_growth > 0.30:
            return "high_growth"
        if revenue_growth > 0.15:
            return "moderate_growth"
        if revenue_growth > 0:
            return "low_growth"
        if revenue_growth > -0.10:
            return "stagnant"
        return "declining"
