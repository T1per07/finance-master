"""
数据库配置和连接管理
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import os
import sys

# PyInstaller 打包后数据存到 %APPDATA%/财智通，保证持久化
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~')), '财智通')
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

DATABASE_URL = f"sqlite+aiosqlite:///{os.path.join(BASE_DIR, 'data', 'finance.db')}"

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

async def init_db():
    """初始化数据库表"""
    # 确保data目录存在
    os.makedirs(os.path.join(BASE_DIR, 'data'), exist_ok=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    """获取数据库会话"""
    async with async_session() as session:
        yield session
