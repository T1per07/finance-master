"""
偿债能力分析服务
"""
from typing import Dict, Optional
from app.utils.financial_math import (
    calculate_debt_ratio, calculate_current_ratio,
    calculate_quick_ratio, calculate_interest_coverage
)

class SolvencyService:
    """偿债能力分析服务"""
    
    def analyze(self, data: Dict) -> Dict:
        """综合偿债能力分析"""
        result = {
            "debt_ratio": self._calculate_debt_ratio(data),
            "current_ratio": self._calculate_current_ratio(data),
            "quick_ratio": self._calculate_quick_ratio(data),
            "interest_coverage": self._calculate_interest_coverage(data)
        }
        result["solvency_level"] = self._get_solvency_level(result)
        return result
    
    def _calculate_debt_ratio(self, data: Dict) -> Optional[float]:
        total_liabilities = data.get("total_liabilities", 0)
        total_assets = data.get("total_assets", 0)
        return calculate_debt_ratio(total_liabilities, total_assets)
    
    def _calculate_current_ratio(self, data: Dict) -> Optional[float]:
        current_assets = data.get("current_assets", 0)
        current_liabilities = data.get("current_liabilities", 0)
        return calculate_current_ratio(current_assets, current_liabilities)
    
    def _calculate_quick_ratio(self, data: Dict) -> Optional[float]:
        current_assets = data.get("current_assets", 0)
        inventory = data.get("inventory", 0)
        current_liabilities = data.get("current_liabilities", 0)
        return calculate_quick_ratio(current_assets, inventory, current_liabilities)
    
    def _calculate_interest_coverage(self, data: Dict) -> Optional[float]:
        ebit = data.get("ebit", 0)
        interest_expense = data.get("interest_expense", 0)
        return calculate_interest_coverage(ebit, interest_expense)
    
    def _get_solvency_level(self, result: Dict) -> str:
        debt_ratio = result.get("debt_ratio")
        current_ratio = result.get("current_ratio")
        
        if debt_ratio is None:
            return "unknown"
        
        # 综合评分
        score = 0
        if debt_ratio < 0.5:
            score += 2
        elif debt_ratio < 0.7:
            score += 1
        
        if current_ratio and current_ratio > 2:
            score += 2
        elif current_ratio and current_ratio > 1:
            score += 1
        
        if score >= 3:
            return "strong"
        if score >= 2:
            return "good"
        if score >= 1:
            return "moderate"
        return "weak"
