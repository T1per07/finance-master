"""
预警信息数据模型
"""
from sqlalchemy import Column, String, Date, Float, DateTime, func, Boolean
from app.database import Base

class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(String(50), primary_key=True)  # 主键
    company_code = Column(String(20), nullable=False)  # 公司代码
    alert_type = Column(String(50), nullable=False)  # 预警类型
    level = Column(String(20), nullable=False)  # 预警级别 (info/warning/danger)
    message = Column(String(500), nullable=False)  # 预警信息
    value = Column(Float)  # 触发值
    threshold = Column(Float)  # 阈值
    is_read = Column(Boolean, default=False)  # 是否已读
    created_at = Column(DateTime, server_default=func.now())
