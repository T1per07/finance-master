"""
A股数据采集模块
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


def _code_to_sina(code: str) -> str:
    """纯数字代码 → 新浪格式(sh/sz/bj前缀)"""
    code = code.strip()
    if code.startswith(("sh", "sz", "bj")):
        return code
    if code.startswith(("60", "68", "90")):
        # 60 沪主板 / 68 科创板 / 90 沪B股
        return "sh" + code
    if code.startswith(("00", "30", "20")):
        # 00 深主板 / 30 创业板 / 20 深B股
        return "sz" + code
    if code.startswith(("8", "4", "92")):
        # 8/4/92 北交所
        return "bj" + code
    if code.startswith("001"):
        return "sz" + code
    return "sh" + code


def _sina_code_to_raw(sina_code: str) -> str:
    """去掉新浪前缀"""
    for p in ("sh", "sz", "bj"):
        if sina_code.startswith(p):
            return sina_code[2:]
    return sina_code


class AShareScraper(BaseScraper):
    """A股数据采集器"""

    def __init__(self):
        super().__init__()
        self._stock_list_cache = None
        self._stock_list_ts = 0
        self._stock_list_ttl = 300  # 缓存5分钟

    async def get_company_info(self, code: str) -> Dict:
        """获取A股公司基本信息（巨潮资讯，雪球接口已失效需登录）"""
        def _fetch():
            import akshare as ak
            code_str = str(code).strip()
            # 去掉可能的前缀
            for p in ("sh", "sz", "bj", "SH", "SZ", "BJ"):
                if code_str.startswith(p):
                    code_str = code_str[len(p):]
                    break
            df = ak.stock_profile_cninfo(symbol=code_str)
            if df is None or df.empty:
                return {"error": "No company info", "code": code_str}
            row = df.iloc[0]
            def _g(col):
                v = row.get(col)
                if v is None or str(v).strip() in ("", "-", "nan"):
                    return ""
                return str(v).strip()
            return {
                "code": code_str,
                "name": _g("A股简称") or _g("公司名称") or code_str,
                "full_name": _g("公司名称"),
                "en_name": _g("英文名称"),
                "market": "A",
                "industry": _g("所属行业"),
                "list_date": _g("上市日期"),
                "found_date": _g("成立日期"),
                "exchange": _g("所属市场"),
                "website": _g("官方网站"),
                "legal_rep": _g("法人代表"),
                "reg_capital": _g("注册资金"),
                "main_business": _g("主营业务"),
                "business_scope": _g("经营范围"),
                "profile": _g("机构简介"),
                "address": _g("办公地址"),
            }
        return await self.safe_request(_fetch)

    async def get_financial_data(self, code: str) -> Dict:
        """获取A股财务数据（akshare abstract接口，周转率反推资产负债表）"""
        def _fetch():
            import akshare as ak
            import pandas as pd
            df = ak.stock_financial_abstract(symbol=code)
            if df is None or df.empty:
                return {"error": "No financial data"}
            if len(df.columns) < 3:
                return {"error": "财务数据列不足"}

            def _safe_float(v):
                """清洗 '12.5%' / '--' / 空值 等格式后转 float"""
                if v is None or pd.isna(v):
                    return 0.0
                if isinstance(v, (int, float)):
                    return float(v)
                s = str(v).strip().replace(",", "")
                if s in ("", "--", "-", "None", "nan", "不适用"):
                    return 0.0
                # 百分比形式（资产负债率/ROE 等）去掉百分号
                if s.endswith("%"):
                    try:
                        return float(s[:-1])
                    except ValueError:
                        return 0.0
                try:
                    return float(s)
                except ValueError:
                    return 0.0

            # 列结构: ['选项', '指标', 最新报告期, 上一期, ..., 最老报告期]
            # 因此第 3 列 (index 2) 是最新报告期（修复：不能用 [-1]，那是最老的）
            latest_col = df.columns[2]
            row_map = {}
            for _, row in df.iterrows():
                key = str(row["指标"])
                val = row.get(latest_col)
                row_map[key] = _safe_float(val)

            # 全量报告期映射（用于 TTM 计算）
            period_cols = [c for c in df.columns[2:] if str(c)[:4].isdigit()]

            def _series_by_period(indicator: str) -> dict:
                """按报告期提取某个指标的所有值 {报告期: 值}"""
                result = {}
                for _, row in df.iterrows():
                    if str(row["指标"]) == indicator:
                        for c in period_cols:
                            result[str(c)] = _safe_float(row.get(c))
                return result

            def _calc_ttm_metric(series: dict) -> float:
                """
                TTM (滚动12个月) 指标：最近年报 + 最新报告期 - 上年同期
                series: {报告期: 累计值}，如 {"20260331": 0.04, "20251231": 0.24, ...}
                """
                if not series:
                    return 0.0
                periods = sorted(series.keys(), reverse=True)
                latest = periods[0]
                if len(periods) < 2:
                    return series[latest]
                annuals = [p for p in periods if p.endswith("1231")]
                if not annuals:
                    return series[latest]
                annual = annuals[0]
                if annual == latest:
                    return series[latest]
                latest_mmdd = latest[4:]
                prev_year = str(int(latest[:4]) - 1) + latest_mmdd
                same_prev = series.get(prev_year)
                if same_prev is None:
                    return series[latest]
                ttm = series[annual] + series[latest] - same_prev
                return ttm if ttm > 0 else series[latest]

            # 正确 TTM EPS 算法：
            # TTM EPS = TTM归母净利润 / 最新总股本
            # 总股本由 最新期净资产 / 最新期每股净资产 反推（同一报告期股本一致）
            # （不能用各期 EPS 相加减——公司转增/增发后各期 EPS 股本基准不同，会失真）
            ni_by_period = _series_by_period("归母净利润")
            bvps_by_period = _series_by_period("每股净资产")
            equity_by_period = _series_by_period("股东权益合计(净资产)")

            ttm_net_income = _calc_ttm_metric(ni_by_period)
            total_shares = 0.0
            if bvps_by_period and equity_by_period:
                # 用最新报告期反推总股本（该期净资产/每股净资产，口径一致）
                latest_period = sorted(bvps_by_period.keys(), reverse=True)[0]
                bvps_now = bvps_by_period.get(latest_period, 0)
                equity_now = equity_by_period.get(latest_period, 0)
                if bvps_now > 0 and equity_now > 0:
                    total_shares = equity_now / bvps_now

            if ttm_net_income > 0 and total_shares > 0:
                ttm_eps = ttm_net_income / total_shares
            else:
                # 兜底：直接用最新期 EPS
                eps_now = _series_by_period("基本每股收益")
                ttm_eps = _calc_ttm_metric(eps_now) if eps_now else 0.0
            ttm_eps = round(ttm_eps, 4)

            revenue = row_map.get("营业总收入", 0)
            net_income = row_map.get("归母净利润", 0)
            total_equity = row_map.get("股东权益合计(净资产)", 0)
            debt_ratio_pct = row_map.get("资产负债率", 0)
            current_ratio = row_map.get("流动比率", 0)
            quick_ratio = row_map.get("速动比率", 0)
            total_asset_turnover = row_map.get("总资产周转率", 0)
            current_asset_turnover = row_map.get("流动资产周转率", 0)
            # 模糊匹配经营现金流字段（不同版本akshare字段名可能不同）
            operating_cf = 0
            for k, v in row_map.items():
                if "经营" in k and "现金流" in k and "净额" in k and "每股" not in k:
                    operating_cf = v
                    break
            bvps = row_map.get("每股净资产", 0)

            # 由周转率反推资产负债表
            total_assets = revenue / total_asset_turnover if total_asset_turnover > 0 else 0
            current_assets = revenue / current_asset_turnover if current_asset_turnover > 0 else 0
            total_liabilities = total_assets * debt_ratio_pct / 100 if total_assets > 0 else 0
            current_liabilities = current_assets / current_ratio if current_assets > 0 and current_ratio > 0 else 0

            return {
                "code": code,
                "report_date": str(latest_col),
                "revenue": revenue,
                "net_income": net_income,
                "total_equity": total_equity,
                "eps": row_map.get("基本每股收益", 0),
                "eps_ttm": round(ttm_eps, 4),
                "roe": row_map.get("净资产收益率(ROE)", 0),
                "gross_margin": row_map.get("毛利率", 0),
                "net_margin": row_map.get("销售净利率", 0),
                "debt_ratio": debt_ratio_pct,
                "current_ratio": current_ratio,
                "quick_ratio": quick_ratio,
                "total_assets": round(total_assets, 2),
                "total_liabilities": round(total_liabilities, 2),
                "current_assets": round(current_assets, 2),
                "current_liabilities": round(current_liabilities, 2),
                "operating_cashflow": operating_cf,
                "bvps": bvps,
            }
        return await self.safe_request(_fetch)

    async def get_stock_price(self, code: str) -> Dict:
        """获取A股实时行情（新浪API，<1秒）+ 腾讯估值字段(PE/PB)"""
        def _fetch():
            sina_code = _code_to_sina(code)
            url = f"http://hq.sinajs.cn/list={sina_code}"
            resp = requests.get(url, headers=SINA_HEADERS, timeout=8)
            if resp.status_code != 200 or '="' not in resp.text:
                return {"error": "No data"}
            data = resp.text.split('="')[1].strip('";\n')
            parts = data.split(",")
            if len(parts) < 9:
                return {"error": "Parse error"}
            price = float(parts[3]) if parts[3] else 0
            prev_close = float(parts[2]) if parts[2] else 0
            change = ((price - prev_close) / prev_close * 100) if prev_close else 0
            result = {
                "code": _sina_code_to_raw(sina_code),
                "name": parts[0],
                "price": price,
                "change": round(change, 2),
                "volume": float(parts[8]) if len(parts) > 8 and parts[8] else 0,
                "amount": float(parts[9]) if len(parts) > 9 and parts[9] else 0,
                "high": float(parts[4]) if len(parts) > 4 and parts[4] else 0,
                "low": float(parts[5]) if len(parts) > 5 and parts[5] else 0,
                "open": float(parts[1]) if len(parts) > 1 and parts[1] else 0,
                "prev_close": prev_close,
                "pe_ttm": None,
                "pb": None,
            }
            # 补充腾讯行情估值字段（PE-TTM在[39]，PB在[46]）
            try:
                tx_code = sina_code  # 腾讯也用 sh/sz 前缀
                tx_url = f"https://qt.gtimg.cn/q={tx_code}"
                tx_resp = requests.get(tx_url, headers={"Referer": "https://gu.qq.com/", "User-Agent": "Mozilla/5.0"}, timeout=5)
                if tx_resp.status_code == 200 and "~" in tx_resp.text:
                    tx_parts = tx_resp.text.split("~")
                    if len(tx_parts) > 46:
                        def _tx_float(idx):
                            try:
                                v = float(tx_parts[idx])
                                return v if v > 0 else None
                            except (ValueError, IndexError):
                                return None
                        result["pe_ttm"] = _tx_float(39)
                        result["pb"] = _tx_float(46)
            except Exception:
                pass  # 估值字段获取失败不影响主行情
            return result
        return await self.safe_request(_fetch)

    async def get_historical_prices(self, code: str, period: str = "daily", days: int = 365) -> List[Dict]:
        """获取A股历史K线（新浪API）"""
        def _fetch():
            sina_code = _code_to_sina(code)
            # 新浪K线 scale: 5/15/30/60/240(日)/1200(周)/7200(月)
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
            return result
        return await self.safe_request(_fetch)

    async def get_stock_list(self) -> List[Dict]:
        """获取A股全量股票实时行情列表（带TTL缓存）"""
        import time
        if self._stock_list_cache and (time.time() - self._stock_list_ts) < self._stock_list_ttl:
            return self._stock_list_cache

        def _fetch():
            import akshare as ak
            df = ak.stock_zh_a_spot()
            result = []
            for _, row in df.iterrows():
                raw_code = str(row["代码"])
                # 去掉sh/sz/bj前缀
                for p in ("sh", "sz", "bj"):
                    if raw_code.startswith(p):
                        raw_code = raw_code[2:]
                        break
                result.append({
                    "code": raw_code,
                    "name": str(row["名称"]),
                    "price": float(row["最新价"]) if pd.notna(row["最新价"]) else 0,
                    "change": float(row["涨跌幅"]) if pd.notna(row["涨跌幅"]) else 0,
                    "volume": float(row["成交量"]) if pd.notna(row["成交量"]) else 0,
                    "amount": float(row["成交额"]) if pd.notna(row["成交额"]) else 0,
                    "high": float(row["最高"]) if pd.notna(row["最高"]) else 0,
                    "low": float(row["最低"]) if pd.notna(row["最低"]) else 0,
                    "open": float(row["今开"]) if pd.notna(row["今开"]) else 0,
                    "prev_close": float(row["昨收"]) if pd.notna(row["昨收"]) else 0,
                })
            return result

        stocks = await self.safe_request(_fetch)
        if isinstance(stocks, list):
            self._stock_list_cache = stocks
            import time
            self._stock_list_ts = time.time()
        return stocks
