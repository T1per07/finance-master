"""
数据校验工具
"""
from typing import Dict, Optional

def validate_stock_code(code: str, market: str) -> bool:
    """验证股票代码格式"""
    if market == "A":
        # A股: 6位数字
        return code.isdigit() and len(code) == 6
    elif market == "US":
        # 美股: 1-5位字母
        return code.isalpha() and 1 <= len(code) <= 5
    elif market == "HK":
        # 港股: 5位数字
        return code.isdigit() and len(code) == 5
    return False

def validate_financial_data(data: Dict) -> Dict:
    """校验财务数据完整性"""
    errors = []
    warnings = []
    
    # 必填字段
    required = ["revenue", "net_income", "total_assets"]
    for field in required:
        if field not in data or data[field] is None:
            errors.append(f"缺少必填字段: {field}")
    
    # 数值校验
    numeric_fields = ["revenue", "net_income", "total_assets", "total_liabilities"]
    for field in numeric_fields:
        if field in data and data[field] is not None:
            if not isinstance(data[field], (int, float)):
                errors.append(f"字段类型错误: {field} 应为数值")
    
    # 逻辑校验
    if data.get("total_assets") and data.get("total_liabilities"):
        if data["total_liabilities"] > data["total_assets"] * 2:
            warnings.append("负债总额异常偏高")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings
    }

def normalize_stock_code(code: str, market: str) -> str:
    """标准化股票代码"""
    code = code.strip().upper()
    if market == "A":
        return code.zfill(6)
    elif market == "US":
        return code
    elif market == "HK":
        return code.zfill(5)
    return code
