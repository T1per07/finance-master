"""
美股数据采集模块
数据源: 新浪财经 (实时行情/历史K线) + akshare (财务数据)
"""
import pandas as pd
import requests
import json
from typing import Dict, List
from .base import BaseScraper

SINA_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Referer": "https://finance.sina.com.cn/",
}

# 美股指数新浪代码
US_INDEX_MAP = {
    ".DJI": "int_dji",
    ".IXIC": "int_nasdaq",
    ".SPX": "int_sp500",
    ".NDX": "int_nasdaq100",
}


def _us_code_to_sina(code: str) -> str:
    """美股代码 → 新浪格式 (gb_<lowercase>)"""
    code = code.strip().upper()
    return "gb_" + code.lower()


class USStockScraper(BaseScraper):
    """美股数据采集器"""

    async def get_company_info(self, code: str) -> Dict:
        """获取美股公司基本信息（akshare）"""
        def _fetch():
            import akshare as ak
            try:
                # 尝试通过akshare获取美股公司信息
                df = ak.stock_us_famous_spot_em()
                for _, row in df.iterrows():
                    if str(row.get("代码", "")).upper() == code.upper():
                        return {
                            "code": code.upper(),
                            "name": str(row.get("名称", "")),
                            "market": "US",
                            "industry": str(row.get("行业", "")),
                        }
                return {
                    "code": code.upper(),
                    "name": code.upper(),
                    "market": "US",
                }
            except Exception:
                return {"code": code.upper(), "name": code.upper(), "market": "US"}
        return await self.safe_request(_fetch)

    async def get_financial_data(self, code: str) -> Dict:
        """获取美股财务数据（尝试akshare + 降级yfinance）"""
        def _fetch():
            import yfinance as yf
            ticker = yf.Ticker(code)
            financials = ticker.financials
            balance_sheet = ticker.balance_sheet
            cashflow = ticker.cashflow

            if financials is None or financials.empty:
                return {"error": "No financial data", "code": code, "market": "US"}

            latest_fin = financials.iloc[:, 0] if len(financials.columns) > 0 else pd.Series()
            latest_bal = balance_sheet.iloc[:, 0] if balance_sheet is not None and len(balance_sheet.columns) > 0 else pd.Series()
            latest_cf = cashflow.iloc[:, 0] if cashflow is not None and len(cashflow.columns) > 0 else pd.Series()

            def sf(v): return float(v) if pd.notna(v) and v is not None else 0

            return {
                "code": code,
                "market": "US",
                "report_date": str(financials.columns[0]) if len(financials.columns) > 0 else "",
                "revenue": sf(latest_fin.get("Total Revenue")),
                "cost_of_goods": sf(latest_fin.get("Cost Of Revenue")),
                "gross_profit": sf(latest_fin.get("Gross Profit")),
                "operating_income": sf(latest_fin.get("Operating Income")),
                "net_income": sf(latest_fin.get("Net Income")),
                "ebitda": sf(latest_fin.get("EBITDA")),
                "total_assets": sf(latest_bal.get("Total Assets")),
                "total_liabilities": sf(latest_bal.get("Total Liabilities Net Minority Interest")),
                "total_equity": sf(latest_bal.get("Stockholders Equity")),
                "cash": sf(latest_bal.get("Cash And Cash Equivalents")),
                "operating_cashflow": sf(latest_cf.get("Operating Cash Flow")),
                "free_cashflow": sf(latest_cf.get("Free Cash Flow")),
            }
        return await self.safe_request(_fetch)

    async def get_stock_price(self, code: str) -> Dict:
        """获取美股实时行情（新浪API，快速）"""
        def _fetch():
            sina_code = _us_code_to_sina(code)
            url = f"http://hq.sinajs.cn/list={sina_code}"
            resp = requests.get(url, headers=SINA_HEADERS, timeout=8)
            if resp.status_code != 200 or '="' not in resp.text:
                return _fallback_yfinance(code)

            data = resp.text.split('="')[1].strip('";\n')
            parts = data.split(",")
            if len(parts) < 5 or not parts[1]:
                return _fallback_yfinance(code)

            price = float(parts[1]) if parts[1] else 0
            prev_close = float(parts[2]) if parts[2] else 0  # 港股昨收, 美股是 parts[26]
            change_pct = float(parts[4]) if parts[4] else 0  # 涨跌幅

            return {
                "code": code.upper(),
                "name": parts[0],
                "price": price,
                "change": round(change_pct, 2),
                "high": float(parts[6]) if len(parts) > 6 and parts[6] else 0,
                "low": float(parts[7]) if len(parts) > 7 and parts[7] else 0,
                "open": float(parts[5]) if len(parts) > 5 and parts[5] else 0,
                "prev_close": prev_close if prev_close else (float(parts[26]) if len(parts) > 26 and parts[26] else 0),
                "volume": float(parts[10]) if len(parts) > 10 and parts[10] else 0,
                "market_cap": 0,
            }
        return await self.safe_request(_fetch)

    async def get_historical_prices(self, code: str, period: str = "daily", days: int = 365) -> List[Dict]:
        """获取美股历史K线（新浪API）"""
        def _fetch():
            sina_code = _us_code_to_sina(code)
            scale_map = {"daily": "240", "weekly": "1200", "monthly": "7200"}
            scale = scale_map.get(period, "240")
            url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
            params = {"symbol": sina_code, "scale": scale, "ma": "no", "datalen": min(days, 500)}
            resp = requests.get(url, params=params, headers=SINA_HEADERS, timeout=15)
            data = json.loads(resp.text)
            result = []
            for bar in data:
                result.append({
                    "date": bar["day"],
                    "open": float(bar["open"]),
                    "high": float(bar["high"]),
                    "low": float(bar["low"]),
                    "close": float(bar["close"]),
                    "volume": float(bar["volume"])
                })
            return result if result else _fallback_yfinance_history(code, days)
        return await self.safe_request(_fetch)

    async def get_us_indices(self) -> List[Dict]:
        """获取美股三大指数实时数据（新浪API）"""
        def _fetch():
            codes = ",".join(US_INDEX_MAP.values())
            url = f"http://hq.sinajs.cn/list={codes}"
            resp = requests.get(url, headers=SINA_HEADERS, timeout=8)
            if resp.status_code != 200:
                return []
            result = []
            for line in resp.text.strip().split("\n"):
                if "=" not in line:
                    continue
                sina_code = line.split("=")[0].replace("var hq_str_", "")
                data = line.split('="')[1].strip('";\n')
                parts = data.split(",")
                if len(parts) < 4:
                    continue
                # 反转映射找指数名
                name = sina_code
                for idx_name, sc in US_INDEX_MAP.items():
                    if sc == sina_code:
                        name = idx_name
                        break
                price = float(parts[1]) if parts[1] else 0
                change_pct = float(parts[4]) if len(parts) > 4 and parts[4] else 0
                result.append({
                    "code": name,
                    "name": parts[0],
                    "price": price,
                    "change": round(change_pct, 2),
                })
            return result
        return await self.safe_request(_fetch)


def _fallback_yfinance(code: str) -> Dict:
    """降级：yfinance获取美股实时行情"""
    import yfinance as yf
    ticker = yf.Ticker(code)
    info = ticker.info
    return {
        "code": code.upper(),
        "name": info.get("shortName", code),
        "price": info.get("currentPrice", 0) or info.get("regularMarketPrice", 0),
        "change": info.get("regularMarketChangePercent", 0),
        "market_cap": info.get("marketCap", 0),
        "volume": info.get("volume", 0),
        "high": info.get("dayHigh", 0),
        "low": info.get("dayLow", 0),
        "open": info.get("open", 0),
        "prev_close": info.get("previousClose", 0),
    }


def _fallback_yfinance_history(code: str, days: int) -> List[Dict]:
    """降级：yfinance获取历史K线"""
    import yfinance as yf
    ticker = yf.Ticker(code)
    df = ticker.history(period=f"{min(days, 365)}d")
    if df.empty:
        return []
    result = []
    for date, row in df.iterrows():
        result.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": float(row["Open"]),
            "high": float(row["High"]),
            "low": float(row["Low"]),
            "close": float(row["Close"]),
            "volume": float(row["Volume"]),
        })
    return result
