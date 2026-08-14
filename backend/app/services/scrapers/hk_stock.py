"""
港股数据采集模块
数据源: 新浪财经 (实时行情/历史K线) + akshare (股票列表/财务数据)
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

# 港股指数新浪代码
HK_INDEX_MAP = {
    "HSI": "int_hangseng",
    "HSCEI": "int_hscei",
    "HSTECH": "rt_hkHSTECH",
}


def _hk_code_to_sina(code: str) -> str:
    """港股代码 → 新浪格式 (rt_hk + 5位数字)"""
    code = code.strip().zfill(5)
    return "rt_hk" + code


class HKStockScraper(BaseScraper):
    """港股数据采集器"""

    async def get_company_info(self, code: str) -> Dict:
        """获取港股公司基本信息（akshare）"""
        def _fetch():
            import akshare as ak
            try:
                df = ak.stock_hk_spot_em()
                stock = df[df["代码"] == code]
                if stock.empty:
                    return {"code": code, "name": code, "market": "HK"}
                row = stock.iloc[0]
                return {
                    "code": code,
                    "name": str(row["名称"]),
                    "market": "HK",
                }
            except Exception:
                return {"code": code, "name": code, "market": "HK"}
        return await self.safe_request(_fetch)

    async def get_financial_data(self, code: str) -> Dict:
        """获取港股财务数据（akshare financial indicator）"""
        def _fetch():
            import akshare as ak
            try:
                df = ak.stock_hk_financial_indicator_em(symbol=code)
                if df.empty:
                    return {"error": "No financial data", "code": code, "market": "HK"}
                latest = df.iloc[0]
                def sf(v): return float(v) if pd.notna(v) and v is not None else 0
                return {
                    "code": code,
                    "market": "HK",
                    "report_date": str(latest.get("日期", "")),
                    "revenue": sf(latest.get("营业收入")),
                    "net_income": sf(latest.get("归母净利润")),
                    "total_assets": sf(latest.get("资产总计")),
                    "total_liabilities": sf(latest.get("负债合计")),
                    "total_equity": sf(latest.get("归属母公司股东权益")),
                    "eps": sf(latest.get("基本每股收益")),
                    "roe": sf(latest.get("净资产收益率")),
                    "gross_margin": sf(latest.get("毛利率") or latest.get("销售毛利率")),
                    "net_margin": sf(latest.get("净利率") or latest.get("销售净利率")),
                    "debt_ratio": sf(latest.get("资产负债率")),
                }
            except Exception as e:
                return {"error": str(e), "code": code, "market": "HK"}
        return await self.safe_request(_fetch)

    async def get_stock_price(self, code: str) -> Dict:
        """获取港股实时行情（新浪API，快速）"""
        def _fetch():
            sina_code = _hk_code_to_sina(code)
            url = f"http://hq.sinajs.cn/list={sina_code}"
            resp = requests.get(url, headers=SINA_HEADERS, timeout=8)
            if resp.status_code != 200 or '="' not in resp.text:
                return _fallback_akshare(code)

            data = resp.text.split('="')[1].strip('";\n')
            parts = data.split(",")
            if len(parts) < 9 or not parts[1]:
                return _fallback_akshare(code)

            # 新浪港股格式: 英文名,中文名,今开,昨收,最高,最低,最新价,涨跌额,涨跌幅,买价,卖价,成交额,成交量, ...
            open_price = float(parts[2]) if parts[2] else 0
            prev_close = float(parts[3]) if parts[3] else 0
            high = float(parts[4]) if parts[4] else 0
            low = float(parts[5]) if parts[5] else 0
            price = float(parts[6]) if parts[6] else 0
            change_pct = float(parts[8]) if len(parts) > 8 and parts[8] else 0
            volume = float(parts[12]) if len(parts) > 12 and parts[12] else 0
            amount = float(parts[11]) if len(parts) > 11 and parts[11] else 0

            return {
                "code": code,
                "name": parts[1] or parts[0],
                "price": price,
                "change": round(change_pct, 2),
                "volume": volume,
                "amount": amount,
                "high": high,
                "low": low,
                "open": open_price,
                "prev_close": prev_close,
            }
        return await self.safe_request(_fetch)

    async def get_historical_prices(self, code: str, period: str = "daily", days: int = 365) -> List[Dict]:
        """获取港股历史K线（新浪API）"""
        def _fetch():
            sina_code = _hk_code_to_sina(code)
            scale_map = {"daily": "240", "weekly": "1200", "monthly": "7200"}
            scale = scale_map.get(period, "240")
            url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
            params = {"symbol": sina_code, "scale": scale, "ma": "no", "datalen": min(days, 500)}
            resp = requests.get(url, params=params, headers=SINA_HEADERS, timeout=15)
            data = json.loads(resp.text)
            if not data:
                return _fallback_akshare_history(code, period, days)
            result = []
            for bar in data:
                result.append({
                    "date": bar["day"],
                    "open": float(bar["open"]),
                    "high": float(bar["high"]),
                    "low": float(bar["low"]),
                    "close": float(bar["close"]),
                    "volume": float(bar["volume"]),
                })
            return result
        return await self.safe_request(_fetch)

    async def get_stock_list(self) -> List[Dict]:
        """获取港股股票列表（akshare）"""
        def _fetch():
            import akshare as ak
            df = ak.stock_hk_spot_em()
            result = []
            for _, row in df.iterrows():
                result.append({
                    "code": str(row["代码"]),
                    "name": str(row["名称"]),
                    "price": float(row["最新价"]) if pd.notna(row["最新价"]) else 0,
                    "change": float(row["涨跌幅"]) if pd.notna(row["涨跌幅"]) else 0,
                    "volume": float(row["成交量"]) if pd.notna(row["成交量"]) else 0,
                    "amount": float(row["成交额"]) if pd.notna(row["成交额"]) else 0,
                })
            return result
        return await self.safe_request(_fetch)

    async def get_hk_indices(self) -> List[Dict]:
        """获取港股指数实时数据（新浪API）"""
        def _fetch():
            codes = ",".join(HK_INDEX_MAP.values())
            url = f"http://hq.sinajs.cn/list={codes}"
            resp = requests.get(url, headers=SINA_HEADERS, timeout=8)
            if resp.status_code != 200:
                return []
            result = []
            for line in resp.text.strip().split("\n"):
                if '="' not in line:
                    continue
                sina_code = line.split("=")[0].replace("var hq_str_", "")
                data = line.split('="')[1].strip('";\n')
                if not data:
                    continue
                parts = data.split(",")
                if len(parts) < 3:
                    continue
                # 确定指数名称和代码
                idx_code = sina_code
                for cn, sc in HK_INDEX_MAP.items():
                    if sc == sina_code:
                        idx_code = cn
                        break
                # int_ 前缀使用短格式: 名称,价格,涨跌额,涨跌幅
                if sina_code.startswith("int_"):
                    price = float(parts[1]) if parts[1] else 0
                    change_pct = float(parts[3]) if len(parts) > 3 and parts[3] else 0
                    name = parts[0]
                # rt_ 前缀使用长格式: 英文名,中文名,今开,昨收,最高,最低,最新价,涨跌额,涨跌幅,...
                else:
                    name = parts[1] or parts[0]
                    price = float(parts[6]) if len(parts) > 6 and parts[6] else 0
                    change_pct = float(parts[8]) if len(parts) > 8 and parts[8] else 0
                result.append({
                    "code": idx_code,
                    "name": name,
                    "price": price,
                    "change": round(change_pct, 2),
                })
            return result
        return await self.safe_request(_fetch)


def _fallback_akshare(code: str) -> Dict:
    """降级：akshare获取港股实时行情"""
    import akshare as ak
    try:
        df = ak.stock_hk_spot_em()
        # 港股代码统一转为 5 位（"700" → "00700"）
        code5 = str(code).zfill(5)
        stock = df[df["代码"].astype(str).str.zfill(5) == code5]
        if stock.empty:
            return {"error": "Stock not found", "code": code}
        row = stock.iloc[0]
        return {
            "code": code,
            "name": str(row["名称"]),
            "price": float(row["最新价"]) if pd.notna(row["最新价"]) else 0,
            "change": float(row["涨跌幅"]) if pd.notna(row["涨跌幅"]) else 0,
            "volume": float(row["成交量"]) if pd.notna(row["成交量"]) else 0,
            "amount": float(row["成交额"]) if pd.notna(row["成交额"]) else 0,
            "high": float(row["最高"]) if pd.notna(row["最高"]) else 0,
            "low": float(row["最低"]) if pd.notna(row["最低"]) else 0,
            "open": float(row["今开"]) if pd.notna(row["今开"]) else 0,
        }
    except Exception:
        return {"error": "Stock not found", "code": code}


def _fallback_akshare_history(code: str, period: str, days: int) -> List[Dict]:
    """降级：akshare获取港股历史K线"""
    import akshare as ak
    try:
        df = ak.stock_hk_hist(symbol=code, period=period, adjust="qfq")
        if df.empty:
            return []
        df = df.tail(days)
        result = []
        for _, row in df.iterrows():
            result.append({
                "date": str(row["日期"]),
                "open": float(row["开盘"]),
                "high": float(row["最高"]),
                "low": float(row["最低"]),
                "close": float(row["收盘"]),
                "volume": float(row["成交量"]),
            })
        return result
    except Exception:
        return []
