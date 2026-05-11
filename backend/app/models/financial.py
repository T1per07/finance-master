"""
财务报表数据模型
"""
from sqlalchemy import Column, String, Date, Float, DateTime, func, JSON
from app.database import Base

class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    
    id = Column(String(50), primary_key=True)  # 主键
    company_code = Column(String(20), nullable=False)  # 公司代码
    report_date = Column(Date, nullable=False)  # 报告期
    report_type = Column(String(20), nullable=False)  # 报表类型 (income/balance/cashflow)
    
    # 利润表字段
    revenue = Column(Float)  # 营业收入
    cost_of_goods = Column(Float)  # 营业成本
    gross_profit = Column(Float)  # 毛利润
    operating_expenses = Column(Float)  # 营业费用
    operating_income = Column(Float)  # 营业利润
    interest_expense = Column(Float)  # 利息费用
    income_before_tax = Column(Float)  # 税前利润
    income_tax = Column(Float)  # 所得税
    net_income = Column(Float)  # 净利润
    ebitda = Column(Float)  # EBITDA
    eps = Column(Float)  # 每股收益
    
    # 资产负债表字段
    total_assets = Column(Float)  # 总资产
    current_assets = Column(Float)  # 流动资产
    cash = Column(Float)  # 现金
    inventory = Column(Float)  # 存货
    total_liabilities = Column(Float)  # 总负债
    current_liabilities = Column(Float)  # 流动负债
    total_equity = Column(Float)  # 股东权益
    retained_earnings = Column(Float)  # 留存收益
    working_capital = Column(Float)  # 营运资本
    
    # 现金流量表字段
    operating_cashflow = Column(Float)  # 经营活动现金流
    investing_cashflow = Column(Float)  # 投资活动现金流
    financing_cashflow = Column(Float)  # 筹资活动现金流
    free_cashflow = Column(Float)  # 自由现金流
    
    # 市场数据
    market_cap = Column(Float)  # 市值
    stock_price = Column(Float)  # 股价
    shares_outstanding = Column(Float)  # 流通股数
    
    # 原始数据
    raw_data = Column(JSON)  # 原始JSON数据
    
    created_at = Column(DateTime, server_default=func.now())
