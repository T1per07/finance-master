"""
市场情报系统 — 每日扫描、新闻情感、行业轮动、宏观追踪
"""
import asyncio
import logging
import time
from datetime import datetime, timedelta
from typing import Optional

logger = logging.getLogger(__name__)


def _cache_result(cache_dict: dict, key: str, ttl: int = 120):
    """装饰器风格的缓存：存结果+时间戳，再次调用时检查"""
    now = time.time()
    if key in cache_dict:
        val, exp = cache_dict[key]
        if now < exp:
            return val
    return None  # 表示未命中


def _set_cache(cache_dict: dict, key: str, value, ttl: int = 120):
    cache_dict[key] = (value, time.time() + ttl)


class MarketIntelligence:
    """市场情报收集与分析系统"""

    def __init__(self):
        self._cache: dict = {}
        self._cache_ttl = {
            "anomalies": 60,       # 异动数据60秒
            "sectors": 120,        # 板块数据2分钟
            "macro": 600,          # 宏观数据10分钟
            "global": 300,         # 国际数据5分钟
            "briefing": 60,        # 简报60秒
        }

    # ─── 1. 每日市场异动扫描 ───

    async def scan_anomalies(self, force_refresh: bool = False) -> dict:
        """全市场异动扫描：涨跌幅/成交量/换手率异常"""
        if not force_refresh:
            cached = _cache_result(self._cache, "anomalies", 60)
            if cached:
                return cached
        try:
            from app.api.market import _get_cached_stocks
            stocks = await _get_cached_stocks()
            if not isinstance(stocks, list) or len(stocks) == 0:
                return {"status": "no_data", "anomalies": []}

            anomalies = {
                "limit_up": [],       # 涨停
                "limit_down": [],     # 跌停
                "volume_spike": [],   # 放量>3倍
                "volume_shrink": [],  # 缩量<0.3倍
                "gap_up": [],         # 跳空高开>5%
                "gap_down": [],       # 跳空低开>5%
                "turnover_high": [],  # 换手率>15%
                "continuous_move": [],# 连续涨跌>3天
            }

            for s in stocks[:2000]:  # 限制扫描数量保证性能
                try:
                    chg = float(s.get("change", 0) or 0)
                    vol_ratio = float(s.get("volume_ratio", 1) or 1)
                    turnover = float(s.get("turnover", 0) or 0)
                    name = s.get("name", "")
                    code = s.get("code", "")
                    price = float(s.get("price", 0) or 0)

                    entry = {"code": code, "name": name, "price": price, "change": chg}

                    if chg >= 9.5:
                        anomalies["limit_up"].append(entry)
                    elif chg <= -9.5:
                        anomalies["limit_down"].append(entry)

                    if vol_ratio >= 3.0:
                        anomalies["volume_spike"].append({**entry, "vol_ratio": vol_ratio})
                    elif vol_ratio <= 0.3 and vol_ratio > 0:
                        anomalies["volume_shrink"].append({**entry, "vol_ratio": vol_ratio})

                    if turnover >= 15:
                        anomalies["turnover_high"].append({**entry, "turnover": turnover})

                    if chg >= 5:
                        anomalies["gap_up"].append(entry)
                    elif chg <= -5:
                        anomalies["gap_down"].append(entry)
                except Exception:
                    continue

            # 排序
            for k in anomalies:
                if k in ("volume_spike", "volume_shrink"):
                    anomalies[k].sort(key=lambda x: x.get("vol_ratio", 0), reverse=(k == "volume_spike"))
                elif k in ("limit_up", "limit_down", "gap_up", "gap_down"):
                    anomalies[k].sort(key=lambda x: abs(x.get("change", 0)), reverse=True)
                elif k == "turnover_high":
                    anomalies[k].sort(key=lambda x: x.get("turnover", 0), reverse=True)

            anomalies["scan_time"] = datetime.now().isoformat()
            anomalies["total_scanned"] = len(stocks)

            logger.info(f"市场异动扫描完成: 涨停{len(anomalies['limit_up'])} 跌停{len(anomalies['limit_down'])}")
            _set_cache(self._cache, "anomalies", anomalies, self._cache_ttl["anomalies"])
            return anomalies

        except Exception as e:
            logger.error(f"异动扫描失败: {e}")
            return {"status": "error", "message": str(e), "anomalies": []}

    # ─── 2. 板块强弱对比 & 行业轮动 ───

    async def sector_rotation_analysis(self, force_refresh: bool = False) -> dict:
        """行业轮动监测：板块强弱对比，识别轮动方向"""
        if not force_refresh:
            cached = _cache_result(self._cache, "sectors", self._cache_ttl["sectors"])
            if cached:
                return cached
        try:
            from app.services.scrapers.a_share import AShareScraper
            import akshare as ak

            # 获取申万一级行业涨跌
            try:
                df = await asyncio.to_thread(ak.stock_sector_fund_flow_rank, indicator="今日", sector_type="行业资金流向")
                sectors = []
                if hasattr(df, 'to_dict'):
                    data = df.to_dict(orient="records")
                    for row in data[:30]:
                        sectors.append({
                            "name": row.get("名称", ""),
                            "change": float(row.get("涨跌幅", 0) or 0),
                            "fund_flow": float(row.get("主力净流入", 0) or 0) if "主力净流入" in row else 0,
                        })
            except Exception:
                # 降级：从板块行情推断
                try:
                    df2 = await asyncio.to_thread(ak.stock_board_industry_name_em)
                    sectors = []
                    if hasattr(df2, 'to_dict'):
                        for row in df2.to_dict(orient="records")[:30]:
                            sectors.append({
                                "name": row.get("板块名称", ""),
                                "change": float(row.get("最新价", 0) or 0),
                                "fund_flow": 0,
                            })
                except Exception:
                    sectors = []

            sectors.sort(key=lambda x: x.get("change", 0), reverse=True)
            top3 = sectors[:3] if sectors else []
            bottom3 = sectors[-3:] if len(sectors) >= 3 else []

            # 轮动方向判断
            rotation_signal = "neutral"
            if top3 and bottom3:
                top_avg = sum(s.get("change", 0) for s in top3) / 3
                bot_avg = sum(s.get("change", 0) for s in bottom3) / 3
                spread = top_avg - bot_avg
                if spread > 3:
                    rotation_signal = "strong_rotation"
                elif spread > 1.5:
                    rotation_signal = "mild_rotation"

            result = {
                "scan_time": datetime.now().isoformat(),
                "top_sectors": top3,
                "bottom_sectors": bottom3,
                "rotation_signal": rotation_signal,
                "all_sectors": sectors[:20],
            }
            _set_cache(self._cache, "sectors", result, self._cache_ttl["sectors"])
            return result
        except Exception as e:
            logger.error(f"行业轮动分析失败: {e}")
            return {"status": "error", "message": str(e)}

    # ─── 3. 新闻情感分析 ───

    async def news_sentiment(self, stock_code: str, stock_name: str = "", market: str = "A", use_ai: bool = True) -> dict:
        """对指定股票的新闻进行情感分析，优先使用DeepSeek AI"""
        try:
            news_items = await self._fetch_news(stock_code, stock_name, market)
            if not news_items:
                return {"code": stock_code, "name": stock_name, "sentiment": "neutral",
                        "score": 0, "news_count": 0, "summary": "暂无相关新闻"}

            # 尝试 AI 分析
            if use_ai:
                ai_result = await self._ai_sentiment_analysis(stock_code, stock_name, news_items, market)
                if ai_result and "error" not in ai_result:
                    return ai_result

            # 降级：关键词情感判断
            return self._keyword_sentiment(stock_code, stock_name, news_items)
        except Exception as e:
            logger.error(f"新闻情感分析失败: {e}")
            return {"code": stock_code, "sentiment": "neutral", "score": 0, "error": str(e)}

    async def _ai_sentiment_analysis(self, code: str, name: str, news_items: list, market: str) -> dict:
        """使用DeepSeek AI进行新闻情感分析"""
        try:
            from app.services.ai import ai_service
            if not ai_service.available:
                return {"error": "AI服务未配置"}

            # 构建新闻摘要
            news_text = "\n".join([
                f"{i+1}. [{n.get('source','')}] {n.get('title','')}"
                for i, n in enumerate(news_items[:15])
            ])

            market_name = {"A": "A股", "US": "美股", "HK": "港股"}.get(market, market)

            prompt = f"""请对以下关于{market_name}股票 {name}({code}) 的新闻进行情感分析，返回JSON：

新闻列表：
{news_text}

返回格式（只返回JSON）：
{{
    "sentiment": "positive/negative/neutral",
    "score": 0.0到1.0之间的分数（positive=正数, negative=负数, neutral=接近0）,
    "summary": "50字以内的综合分析",
    "key_factors": ["关键影响因素1", "关键影响因素2"],
    "market_impact": "对股价可能产生的影响（30字以内）"
}}"""

            import json as _json
            response = await ai_service._client.chat.completions.create(
                model=ai_service._client.model if hasattr(ai_service._client, 'model') else "deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一位资深金融分析师，擅长分析新闻对股价的影响。请严格按照JSON格式回复。"},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=600,
                temperature=0.3,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            result = _json.loads(content)
            return {
                "code": code,
                "name": name,
                "sentiment": result.get("sentiment", "neutral"),
                "score": result.get("score", 0),
                "news_count": len(news_items),
                "summary": result.get("summary", ""),
                "key_factors": result.get("key_factors", []),
                "market_impact": result.get("market_impact", ""),
                "ai_powered": True,
            }
        except Exception as e:
            logger.warning(f"AI新闻情感分析失败，降级到关键词分析: {e}")
            return {"error": str(e)}

    def _keyword_sentiment(self, code: str, name: str, news_items: list) -> dict:
        """关键词法新闻情感分析（降级方案）"""
        positive_words = ["增长", "突破", "利好", "涨停", "大增", "中标", "回购", "增持",
                          "创新高", "超预期", "扭亏", "高增长", "签约", "获批", "补贴"]
        negative_words = ["下跌", "亏损", "减持", "处罚", "调查", "诉讼", "退市", "爆雷",
                          "跌停", "下滑", "违规", "警告", "停产", "计提", "减值", "冻结"]

        total_score = 0
        sentiments = []
        for news in news_items[:20]:
            title = news.get("title", "")
            combined = title

            pos_count = sum(1 for w in positive_words if w in combined)
            neg_count = sum(1 for w in negative_words if w in combined)
            score = (pos_count - neg_count) / max(pos_count + neg_count, 1)
            total_score += score
            sentiments.append({
                "title": title[:60],
                "score": round(score, 2),
                "time": news.get("time", ""),
                "source": news.get("source", ""),
            })

        avg_score = total_score / len(sentiments) if sentiments else 0
        if avg_score > 0.15:
            sentiment = "positive"
        elif avg_score < -0.15:
            sentiment = "negative"
        else:
            sentiment = "neutral"

        return {
            "code": code,
            "name": name,
            "sentiment": sentiment,
            "score": round(avg_score, 3),
            "news_count": len(news_items),
            "details": sentiments[:10],
            "summary": f"{'偏正面' if sentiment == 'positive' else '偏负面' if sentiment == 'negative' else '中性'}"
                     f"（{len(news_items)}条新闻，综合评分{avg_score:.2f}）",
            "ai_powered": False,
        }

    async def _fetch_news(self, code: str, name: str = "", market: str = "A") -> list:
        """获取股票相关新闻"""
        news = []
        try:
            import requests
            # 新浪财经新闻搜索
            keyword = name or code
            url = f"https://search.sina.com.cn/?q={keyword}&range=all&c=news&sort=time"
            headers = {"User-Agent": "Mozilla/5.0"}
            resp = await asyncio.to_thread(requests.get, url, {"timeout": 10, "headers": headers})
            if resp.status_code == 200:
                text = resp.text
                # 简单解析（非正式HTML解析，快速获取标题）
                import re
                titles = re.findall(r'<h2[^>]*><a[^>]*>([^<]+)</a>', text)
                for t in titles[:8]:
                    news.append({"title": t.strip(), "time": "", "source": "新浪", "content": ""})
        except Exception:
            pass

        # 补充：a股公告
        if not news and market == "A":
            try:
                import akshare as ak
                df = await asyncio.to_thread(ak.stock_notice_report, code.replace("sz", "").replace("sh", ""))
                if hasattr(df, 'to_dict'):
                    for row in df.to_dict(orient="records")[:5]:
                        news.append({
                            "title": str(row.get("notice_title", "")),
                            "time": str(row.get("notice_date", "")),
                            "source": "公告",
                            "content": ""
                        })
            except Exception:
                pass

        return news

    # ─── 4. 宏观数据追踪 ───
    async def macro_tracker(self, force_refresh: bool = False) -> dict:
        """宏观经济数据追踪：CPI/PMI/GDP/社融/LPR/MLF"""
        if not force_refresh:
            cached = _cache_result(self._cache, "macro", self._cache_ttl["macro"])
            if cached:
                return cached
        try:
            import akshare as ak
            import asyncio

            macro = {
                "update_time": datetime.now().isoformat(),
                "indicators": [],
            }

            # CPI
            try:
                df = await asyncio.to_thread(ak.macro_china_cpi_yearly)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "CPI同比",
                            "value": float(latest.get("cpi", 0) or 0),
                            "unit": "%",
                            "date": str(latest.get("日期", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "CPI同比", "value": None, "status": "unavailable"})

            # PMI
            try:
                df = await asyncio.to_thread(ak.macro_china_pmi)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "制造业PMI",
                            "value": float(latest.get("制造业", 0) or 0),
                            "unit": "",
                            "date": str(latest.get("日期", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "制造业PMI", "value": None, "status": "unavailable"})

            # GDP
            try:
                df = await asyncio.to_thread(ak.macro_china_gdp)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "GDP同比",
                            "value": float(latest.get("gdp", 0) or 0),
                            "unit": "%",
                            "date": str(latest.get("日期", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "GDP同比", "value": None, "status": "unavailable"})

            # 社融
            try:
                df = await asyncio.to_thread(ak.macro_china_shrzgm)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "社融规模",
                            "value": float(latest.get("社会融资规模增量", 0) or 0),
                            "unit": "亿元",
                            "date": str(latest.get("月份", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "社融规模", "value": None, "status": "unavailable"})

            # LPR (1年期 & 5年期)
            try:
                df = await asyncio.to_thread(ak.macro_china_lpr)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "LPR 1年期",
                            "value": float(latest.get("1年期", 0) or 0),
                            "unit": "%",
                            "date": str(latest.get("日期", "")),
                        })
                        macro["indicators"].append({
                            "name": "LPR 5年期",
                            "value": float(latest.get("5年期", 0) or 0),
                            "unit": "%",
                            "date": str(latest.get("日期", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "LPR", "value": None, "status": "unavailable"})

            # 货币供应量 M2
            try:
                df = await asyncio.to_thread(ak.macro_china_money_supply)
                if hasattr(df, 'to_dict'):
                    rows = df.to_dict(orient="records")
                    if rows:
                        latest = rows[-1]
                        macro["indicators"].append({
                            "name": "M2同比",
                            "value": float(latest.get("M2同比", 0) or 0),
                            "unit": "%",
                            "date": str(latest.get("月份", "")),
                        })
            except Exception:
                macro["indicators"].append({"name": "M2同比", "value": None, "status": "unavailable"})

            # 宏观面综合判断
            cpi_val = next((i["value"] for i in macro["indicators"] if i["name"] == "CPI同比" and i.get("value") is not None), None)
            pmi_val = next((i["value"] for i in macro["indicators"] if i["name"] == "制造业PMI" and i.get("value") is not None), None)

            macro_condition = "neutral"
            conditions = []
            if cpi_val is not None:
                if cpi_val < 0:
                    conditions.append("通缩压力")
                elif cpi_val > 3:
                    conditions.append("通胀升温")
                else:
                    conditions.append("物价温和")
            if pmi_val is not None:
                if pmi_val > 50:
                    conditions.append("经济扩张")
                elif pmi_val < 49:
                    conditions.append("经济收缩")
                else:
                    conditions.append("经济平稳")

            if "经济扩张" in conditions and "物价温和" in conditions:
                macro_condition = "favorable"
            elif "经济收缩" in conditions or "通缩压力" in conditions:
                macro_condition = "unfavorable"

            macro["condition"] = macro_condition
            macro["conditions"] = conditions
            macro["summary"] = "，".join(conditions) if conditions else "数据不足"

            logger.info(f"宏观数据追踪完成: {macro['summary']}")
            _set_cache(self._cache, "macro", macro, self._cache_ttl["macro"])
            return macro

        except Exception as e:
            logger.error(f"宏观数据追踪失败: {e}")
            return {"status": "error", "message": str(e), "indicators": []}

    # ─── 5. 国际市场联动 ───
    async def global_market_linkage(self, force_refresh: bool = False) -> dict:
        """国际市场联动分析：美股/港股/汇率/大宗商品对A股影响"""
        if not force_refresh:
            cached = _cache_result(self._cache, "global", self._cache_ttl["global"])
            if cached:
                return cached
        try:
            from app.services.scrapers.us_stock import USStockScraper
            from app.services.scrapers.hk_stock import HKStockScraper

            us = USStockScraper()
            hk = HKStockScraper()

            results = {}

            # 美股三大指数
            try:
                us_indices = await us.get_us_indices()
                results["us"] = us_indices if us_indices else {"status": "unavailable"}
            except Exception:
                results["us"] = {"status": "unavailable"}

            # 港股指数
            try:
                hk_indices = await hk.get_hk_indices()
                results["hk"] = hk_indices if hk_indices else {"status": "unavailable"}
            except Exception:
                results["hk"] = {"status": "unavailable"}

            # 汇率（美元人民币）
            try:
                import akshare as ak
                df = await asyncio.to_thread(ak.fx_spot_quote)
                if hasattr(df, 'to_dict'):
                    for row in df.to_dict(orient="records"):
                        if "美元" in str(row.get("货币对", "")) and "人民币" in str(row.get("货币对", "")):
                            results["fx"] = {
                                "pair": row.get("货币对", "USD/CNY"),
                                "rate": float(row.get("最新价", 0) or 0),
                                "change": float(row.get("涨跌幅", 0) or 0),
                            }
                            break
            except Exception:
                results["fx"] = {"status": "unavailable"}

            # 综合影响判断
            impact = "neutral"
            if results.get("us", {}).get("change", 0) > 0.5:
                impact = "positive"
            elif results.get("us", {}).get("change", 0) < -0.5:
                impact = "negative"

            results["impact"] = impact
            results["update_time"] = datetime.now().isoformat()
            _set_cache(self._cache, "global", results, self._cache_ttl["global"])
            return results
        except Exception as e:
            logger.error(f"国际市场联动分析失败: {e}")
            return {"status": "error", "message": str(e)}

    # ─── 6. 综合市场情报简报 ───
    async def generate_briefing(self, force_refresh: bool = False) -> dict:
        """生成综合市场情报简报"""
        if not force_refresh:
            cached = _cache_result(self._cache, "briefing", self._cache_ttl["briefing"])
            if cached:
                return cached
        """生成综合市场情报简报"""
        anomalies, sectors, macro, global_market = await asyncio.gather(
            self.scan_anomalies(),
            self.sector_rotation_analysis(),
            self.macro_tracker(),
            self.global_market_linkage(),
        )

        # 风险等级判定
        risk_signals = []
        limit_down_count = len(anomalies.get("limit_down", []))
        limit_up_count = len(anomalies.get("limit_up", []))

        if limit_down_count > 50:
            risk_signals.append("市场恐慌：跌停>50家")
        if limit_down_count > limit_up_count * 2 and limit_down_count > 10:
            risk_signals.append("空头主导：跌停数远超涨停")
        if macro.get("condition") == "unfavorable":
            risk_signals.append("宏观面不利")
        if global_market.get("impact") == "negative":
            risk_signals.append("外围市场走弱")

        risk_level = "low"
        if len(risk_signals) >= 3:
            risk_level = "high"
        elif len(risk_signals) >= 1:
            risk_level = "medium"

        result = {
            "time": datetime.now().isoformat(),
            "risk_level": risk_level,
            "risk_signals": risk_signals,
            "anomalies_summary": {
                "limit_up": limit_up_count,
                "limit_down": limit_down_count,
                "volume_spike": len(anomalies.get("volume_spike", [])),
                "volume_shrink": len(anomalies.get("volume_shrink", [])),
                "turnover_high": len(anomalies.get("turnover_high", [])),
            },
            "top_sectors": sectors.get("top_sectors", []),
            "bottom_sectors": sectors.get("bottom_sectors", []),
            "rotation_signal": sectors.get("rotation_signal", "neutral"),
            "macro_condition": macro.get("condition", "neutral"),
            "macro_summary": macro.get("summary", ""),
            "global_impact": global_market.get("impact", "neutral"),
            "anomalies": {
                "limit_up": anomalies.get("limit_up", [])[:5],
                "limit_down": anomalies.get("limit_down", [])[:5],
                "volume_spike": anomalies.get("volume_spike", [])[:5],
            },
        }
        _set_cache(self._cache, "briefing", result, self._cache_ttl["briefing"])
        return result


# 全局实例
intelligence = MarketIntelligence()
