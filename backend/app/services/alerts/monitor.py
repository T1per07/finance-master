"""
预警监控服务
"""
from typing import Dict, List
from datetime import datetime
from .rules import AlertRules

class AlertMonitor:
    """预警监控服务"""
    
    def __init__(self):
        self.rules = AlertRules()
        self.history = []
    
    def check(self, company_code: str, data: Dict) -> List[Dict]:
        """检查公司预警"""
        alerts = self.rules.check(data)
        
        for alert in alerts:
            alert["company_code"] = company_code
            alert["time"] = datetime.now().isoformat()
            self.history.append(alert)
        
        return alerts
    
    def get_history(self, company_code: str = None, limit: int = 100) -> List[Dict]:
        """获取预警历史"""
        if company_code:
            filtered = [a for a in self.history if a["company_code"] == company_code]
        else:
            filtered = self.history
        
        return filtered[-limit:]
    
    def get_stats(self) -> Dict:
        """获取预警统计"""
        total = len(self.history)
        by_level = {}
        for alert in self.history:
            level = alert["level"]
            by_level[level] = by_level.get(level, 0) + 1
        
        return {"total": total, "by_level": by_level}
    
    def clear_history(self):
        """清空预警历史"""
        self.history = []

# 全局监控实例
monitor = AlertMonitor()
