"""
量化交易服务 — 策略回测 + 风控模拟

安全声明：本模块仅提供回测与模拟交易功能，绝不连接真实券商、
绝不自动下实盘单。所有交易都在虚拟环境中执行。
"""
from .strategies import STRATEGY_REGISTRY
from .engine import QuantBacktestEngine, QuantConfig
from .risk import RiskConfig, RiskManager

__all__ = ["STRATEGY_REGISTRY", "QuantBacktestEngine", "QuantConfig", "RiskConfig", "RiskManager"]
