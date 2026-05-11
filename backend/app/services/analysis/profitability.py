"""
盈利能力分析服务
"""
from typing import Dict, Optional
from app.utils.financial_math import (
    calculate_roe, calculate_roa, calculate_gross_margin,
    calculate_net_margin, dupont_analysis
)

class ProfitabilityService:
    """盈利能力分析服务"""
    
    def analyze(self, data: Dict) -> Dict:
        """综合盈利能力分析"""
        result = {
            "roe": self._calculate_roe(data),
            "roa": self._calculate_roa(data),
            "gross_margin": self._calculate_gross_margin(data),
            "net_margin": self._calculate_net_margin(data),
            "dupont": self._dupont_analysis(data)
        }
        result["profitability_level"] = self._get_profitability_level(result)
        return result
    
    def _calculate_roe(self, data: Dict) -> Optional[float]:
        net_income = data.get("net_income", 0)
        avg_equity = data.get("avg_equity", 0)
        return calculate_roe(net_income, avg_equity)
    
    def _calculate_roa(self, data: Dict) -> Optional[float]:
        net_income = data.get("net_income", 0)
        avg_total_assets = data.get("avg_total_assets", 0)
        return calculate_roa(net_income, avg_total_assets)
    
    def _calculate_gross_margin(self, data: Dict) -> Optional[float]:
        revenue = data.get("revenue", 0)
        cost_of_goods = data.get("cost_of_goods", 0)
        return calculate_gross_margin(revenue, cost_of_goods)
    
    def _calculate_net_margin(self, data: Dict) -> Optional[float]:
        net_income = data.get("net_income", 0)
        revenue = data.get("revenue", 0)
        return calculate_net_margin(net_income, revenue)
    
    def _dupont_analysis(self, data: Dict) -> Dict:
        net_income = data.get("net_income", 0)
        revenue = data.get("revenue", 0)
        avg_assets = data.get("avg_total_assets", 0)
        avg_equity = data.get("avg_equity", 0)
        return dupont_analysis(net_income, revenue, avg_assets, avg_equity)
    
    def _get_profitability_level(self, result: Dict) -> str:
        roe = result.get("roe")
        if roe is None:
            return "unknown"
        if roe > 0.20:
            return "excellent"
        if roe > 0.15:
            return "good"
        if roe > 0.05:
            return "average"
        if roe > 0:
            return "poor"
        return "loss"
