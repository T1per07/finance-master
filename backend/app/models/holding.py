"""
持仓数据模型
"""
from sqlalchemy import Column, Integer, String, Float, DateTime
from app.database import Base
from datetime import datetime


class Holding(Base):
    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(20), nullable=False, index=True)
    market = Column(String(10), nullable=False, default="A")
    name = Column(String(50), default="")
    quantity = Column(Integer, nullable=False, default=0)
    avg_cost = Column(Float, nullable=False, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
