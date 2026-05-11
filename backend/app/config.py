"""
配置管理模块
"""
import os
import sys
from pathlib import Path

# 项目根目录（PyInstaller 下数据存到 %APPDATA%/财智通）
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(os.environ.get('APPDATA', os.path.expanduser('~'))) / '财智通'
else:
    BASE_DIR = Path(__file__).resolve().parent.parent.parent

# 数据库配置
DATABASE_URL = f"sqlite+aiosqlite:///{BASE_DIR}/data/finance.db"

# API配置
API_HOST = "0.0.0.0"
API_PORT = 8000
DEBUG = True

# 数据采集配置
SCRAPER_TIMEOUT = 30  # 秒
SCRAPER_RETRY = 3  # 重试次数
SCRAPER_DELAY = 1  # 请求间隔(秒)

# 预警配置
ALERT_CHECK_INTERVAL = 300  # 秒(5分钟)

# 安全配置
SECRET_KEY = os.getenv("SECRET_KEY", "finance-master-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

# 日志配置
LOG_LEVEL = "INFO"
LOG_FILE = BASE_DIR / "data" / "app.log"
