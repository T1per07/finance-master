"""
数据采集基类 - 增强版
"""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import asyncio
from datetime import datetime
import logging
import traceback

logger = logging.getLogger(__name__)


class ScraperError(Exception):
    """采集器自定义异常"""
    def __init__(self, message: str, code: str = "SCRAPER_ERROR", source: str = ""):
        self.message = message
        self.code = code
        self.source = source
        super().__init__(self.message)


class BaseScraper(ABC):
    """数据采集基类"""

    def __init__(self):
        self.timeout = 30
        self.retry = 3
        self.delay = 1
        self.max_delay = 10
        self._last_request_time = {}
        self._min_interval = 0.5  # 最小请求间隔(秒)

    async def safe_request(self, func, *args, **kwargs):
        """安全请求封装 - 增强版错误处理"""
        last_error = None
        for attempt in range(self.retry):
            try:
                # 请求频率控制
                await self._rate_limit()

                result = await asyncio.to_thread(func, *args, **kwargs)

                # 验证结果
                if result is None:
                    raise ScraperError("返回数据为空", source=self.__class__.__name__)
                if isinstance(result, dict) and "error" in result:
                    raise ScraperError(result["error"], source=self.__class__.__name__)

                return result

            except ScraperError as e:
                last_error = e
                logger.warning(f"[{self.__class__.__name__}] 第{attempt + 1}次尝试失败: {e.message}")
            except (ConnectionError, TimeoutError) as e:
                # requests 的超时/连接异常不是内置 ConnectionError/TimeoutError 子类，
                # 这里用 OSError 兜底网络类异常，避免误判为 UNKNOWN_ERROR
                last_error = ScraperError(f"网络连接失败: {e}", code="NETWORK_ERROR", source=self.__class__.__name__)
                logger.warning(f"[{self.__class__.__name__}] 网络错误, 重试 {attempt + 1}/{self.retry}")
            except OSError as e:
                last_error = ScraperError(f"网络连接失败: {e}", code="NETWORK_ERROR", source=self.__class__.__name__)
                logger.warning(f"[{self.__class__.__name__}] 网络错误, 重试 {attempt + 1}/{self.retry}")
            except Exception as e:
                last_error = ScraperError(f"未知错误: {e}", code="UNKNOWN_ERROR", source=self.__class__.__name__)
                logger.error(f"[{self.__class__.__name__}] 异常: {traceback.format_exc()}")

            # 指数退避
            if attempt < self.retry - 1:
                wait_time = min(self.delay * (2 ** attempt), self.max_delay)
                await asyncio.sleep(wait_time)

        # 所有重试都失败
        error_msg = last_error.message if last_error else "未知错误"
        logger.error(f"[{self.__class__.__name__}] 请求最终失败: {error_msg}")
        return {
            "error": error_msg,
            "error_code": last_error.code if last_error else "UNKNOWN",
            "source": self.__class__.__name__,
            "timestamp": datetime.now().isoformat()
        }

    async def _rate_limit(self):
        """请求频率控制"""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        now = loop.time()
        source = self.__class__.__name__
        if source in self._last_request_time:
            elapsed = now - self._last_request_time[source]
            if elapsed < self._min_interval:
                await asyncio.sleep(self._min_interval - elapsed)
        self._last_request_time[source] = loop.time()

    def validate_data(self, data: Dict, required_fields: List[str]) -> bool:
        """验证数据完整性"""
        if not isinstance(data, dict):
            return False
        return all(field in data for field in required_fields)

    def safe_float(self, value, default: float = 0.0) -> float:
        """安全浮点数转换"""
        if value is None:
            return default
        try:
            return float(value)
        except (ValueError, TypeError):
            return default

    @abstractmethod
    async def get_company_info(self, code: str) -> Dict:
        pass

    @abstractmethod
    async def get_financial_data(self, code: str) -> Dict:
        pass

    @abstractmethod
    async def get_stock_price(self, code: str) -> Dict:
        pass

    @abstractmethod
    async def get_historical_prices(self, code: str, period: str = "1y") -> List[Dict]:
        pass

    def normalize_company_data(self, raw_data: Dict, market: str) -> Dict:
        return {
            "code": raw_data.get("code", ""),
            "name": raw_data.get("name", ""),
            "market": market,
            "industry": raw_data.get("industry", ""),
            "list_date": raw_data.get("list_date", ""),
            "description": raw_data.get("description", ""),
            "website": raw_data.get("website", ""),
            "updated_at": datetime.now().isoformat()
        }

    def normalize_financial_data(self, raw_data: Dict, market: str) -> Dict:
        return {
            "company_code": raw_data.get("code", ""),
            "report_date": raw_data.get("report_date", ""),
            "market": market,
            "revenue": raw_data.get("revenue"),
            "cost_of_goods": raw_data.get("cost_of_goods"),
            "net_income": raw_data.get("net_income"),
            "total_assets": raw_data.get("total_assets"),
            "total_liabilities": raw_data.get("total_liabilities"),
            "total_equity": raw_data.get("total_equity"),
            "operating_cashflow": raw_data.get("operating_cashflow"),
            "free_cashflow": raw_data.get("free_cashflow"),
            "updated_at": datetime.now().isoformat()
        }
