"""
信息采集与联网搜索服务
数据源: 新浪财经(个股新闻) + 财新网(财经要闻) + Bing(全网搜索)
"""
import re
import logging
import requests
from bs4 import BeautifulSoup
from typing import Optional

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://finance.sina.com.cn/",
}


class InformationService:
    """信息采集服务，聚合新闻+搜索"""

    @staticmethod
    def _code_to_sina(code: str) -> str:
        code = str(code).strip()
        if code.startswith(("sh", "sz", "bj")):
            return code
        if code.startswith(("60", "68")):
            return "sh" + code
        if code.startswith(("00", "30")):
            return "sz" + code
        if code.startswith(("8", "4", "9")):
            return "bj" + code
        return "sh" + code

    async def search_stock_news(self, code: str, name: str = "", limit: int = 15) -> list[dict]:
        """获取个股相关新闻（新浪财经）"""
        import asyncio
        def _fetch():
            sina_code = self._code_to_sina(code)
            url = f"https://vip.stock.finance.sina.com.cn/corp/go.php/vCB_AllNewsStock/symbol/{sina_code}.phtml"
            try:
                resp = requests.get(url, headers=HEADERS, timeout=10)
                if resp.status_code != 200:
                    return []
                soup = BeautifulSoup(resp.text, "lxml")
                datelist = soup.find(class_="datelist")
                if not datelist:
                    return []
                news = []
                text = str(datelist)
                # 格式: 空格+日期 时间 空格<a href="url">标题</a>
                pattern = re.compile(
                    r'(\d{4}-\d{2}-\d{2})\s*(\d{2}:\d{2})\s*<a\s+href="([^"]+)"[^>]*>([^<]+)</a>'
                )
                for m in pattern.finditer(text):
                    news.append({
                        "date": m.group(1),
                        "time": m.group(2),
                        "url": m.group(3),
                        "title": m.group(4).strip(),
                    })
                    if len(news) >= limit:
                        break
                return news
            except Exception as e:
                logger.warning(f"新浪新闻抓取失败 [{code}]: {e}")
                return []
        return await asyncio.to_thread(_fetch)

    async def search_financial_news(self, keyword: str = "", limit: int = 20) -> list[dict]:
        """获取财经要闻（财新网）"""
        import asyncio
        def _fetch():
            try:
                import akshare as ak
                df = ak.stock_news_main_cx()
                if df.empty:
                    return []
                result = []
                for _, row in df.iterrows():
                    title = str(row.get("title", row.get("content", "")))
                    url = str(row.get("url", ""))
                    tag = str(row.get("tag", ""))
                    if keyword and keyword not in title and keyword not in tag:
                        continue
                    result.append({
                        "title": title[:120],
                        "url": url,
                        "tag": tag,
                        "source": "财新网",
                    })
                    if len(result) >= limit:
                        break
                return result
            except Exception as e:
                logger.warning(f"财新网新闻抓取失败: {e}")
                return []
        return await asyncio.to_thread(_fetch)

    async def web_search(self, query: str, limit: int = 8) -> list[dict]:
        """Bing全网搜索"""
        import asyncio
        def _fetch():
            try:
                url = f"https://www.bing.com/search?q={requests.utils.quote(query)}"
                resp = requests.get(url, headers=HEADERS, timeout=12)
                if resp.status_code != 200:
                    return []
                soup = BeautifulSoup(resp.text, "lxml")
                results = []
                for item in soup.select("li.b_algo")[:limit]:
                    title_el = item.select_one("h2 a")
                    if not title_el:
                        continue
                    title = title_el.get_text(strip=True)
                    href = title_el.get("href", "")
                    desc_el = item.select_one(".b_caption p, .b_lineclamp2")
                    desc = desc_el.get_text(strip=True) if desc_el else ""
                    results.append({
                        "title": title[:150],
                        "url": href,
                        "description": desc[:300],
                        "source": "Bing",
                    })
                return results
            except Exception as e:
                logger.warning(f"Bing搜索失败: {e}")
                return []
        return await asyncio.to_thread(_fetch)

    async def gather_stock_context(self, code: str, name: str = "") -> str:
        """聚合个股所有公开信息，生成AI分析的上下文文本"""
        parts = []

        # 1. 个股新闻
        news = await self.search_stock_news(code, name, limit=10)
        if news:
            lines = ["【最新个股新闻】"]
            for n in news:
                lines.append(f"- [{n['date']} {n['time']}] {n['title']}")
            parts.append("\n".join(lines))

        # 2. 全网搜索
        search_term = f"{name or ''} {code} 股票 最新消息 分析"
        web_results = await self.web_search(search_term.strip(), limit=5)
        if web_results:
            lines = ["【全网搜索相关】"]
            for r in web_results:
                lines.append(f"- {r['title']}: {r['description'][:150]}")
            parts.append("\n".join(lines))

        # 3. 财经要闻
        if name:
            macro_news = await self.search_financial_news(keyword=name[:2], limit=5)
            if macro_news:
                lines = ["【相关财经要闻】"]
                for n in macro_news:
                    lines.append(f"- [{n['tag']}] {n['title']}")
                parts.append("\n".join(lines))

        return "\n\n".join(parts) if parts else "暂无相关新闻信息"


# 单例
info_service = InformationService()
