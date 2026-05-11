"""
公司信息数据模型
"""
from sqlalchemy import Column, String, Date, DateTime, func
from app.database import Base

class Company(Base):
    __tablename__ = "companies"
    
    code = Column(String(20), primary_key=True)  # 股票代码
    name = Column(String(100), nullable=False)    # 公司名称
    market = Column(String(10), nullable=False)   # 市场 (A/US/HK)
    industry = Column(String(100))                # 行业分类
    list_date = Column(Date)                      # 上市日期
    description = Column(String(500))             # 公司简介
    website = Column(String(200))                 # 官网
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
