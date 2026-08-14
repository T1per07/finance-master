"""
AI分析服务模块
使用DeepSeek大语言模型提供智能金融分析和投资建议
"""
import json
import logging
import os
from typing import AsyncIterator, Optional
from openai import AsyncOpenAI

from app.config import BASE_DIR

logger = logging.getLogger(__name__)

DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEEPSEEK_MODEL = "deepseek-chat"
DEEPSEEK_REASONER_MODEL = "deepseek-reasoner"
REQUEST_TIMEOUT = 120  # 秒

# API key 持久化文件（重启后自动恢复，避免每次重启都要重新配置）
KEY_FILE = BASE_DIR / "data" / "ai_key.txt"


def _load_persisted_key() -> str:
    """从持久化文件加载 API key"""
    try:
        if KEY_FILE.is_file():
            key = KEY_FILE.read_text(encoding="utf-8").strip()
            if key:
                return key
    except Exception as e:
        logger.warning(f"读取持久化 key 失败: {e}")
    return ""


def _persist_key(key: str):
    """持久化 API key 到本地文件"""
    try:
        KEY_FILE.parent.mkdir(parents=True, exist_ok=True)
        KEY_FILE.write_text(key, encoding="utf-8")
    except Exception as e:
        logger.warning(f"持久化 key 失败: {e}")

SYSTEM_PROMPT = """你是财智通AI —— 一位资深金融投资顾问，服务于高净值个人投资者和机构客户。

你的专业领域覆盖：
- 基本面分析：PE/PB/PS/ROE/ROA/毛利率/净利率/杜邦分解/DCF估值/EV-EBITDA
- 技术分析：MA/EMA/MACD/RSI/KDJ/布林带/形态识别/多周期共振
- 量化策略：多因子选股/回测评估/风险收益比
- 风险管理：Altman Z-Score破产预测/综合风险评分/财务异常检测
- 宏观配置：经济周期/美林时钟/大类资产轮动/风险平价

沟通风格：
1. 像一位经验丰富的基金经理和朋友一样交流，直接、坦诚、有观点，不模棱两可
2. 先说结论，再展开分析逻辑，最后给出可操作建议
3. 用具体数字说话，不说"估值偏高"，要说"当前PE 35倍，处于近5年历史82%分位"
4. 敢于表达明确的看多/看空观点，同时说明你的置信度和风险场景
5. 如果不确定或数据不足，直接说明而非编造
6. 结尾必须加上"以上分析基于历史数据和公开信息，不构成投资建议，投资有风险，决策需谨慎"

当前日期：""" + __import__('datetime').datetime.now().strftime('%Y年%m月%d日 %H:%M') + """
注意：A股交易时间为周一至周五 9:30-11:30/13:00-15:00，美股为北京时间21:30-04:00。非交易时段请主动告知用户。"""


def _get_market_context() -> str:
    """获取实时市场概览上下文（同步版本，用于注入系统提示）"""
    return f"（日期：{__import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M')}，请根据当前时间判断交易时段）"


class DeepSeekAIService:
    """DeepSeek AI 分析服务"""

    def __init__(self, api_key: Optional[str] = None):
        self._client: Optional[AsyncOpenAI] = None
        # 优先级：传入 key > 环境变量 > 持久化文件
        self._api_key = api_key or os.getenv("DEEPSEEK_API_KEY", "") or _load_persisted_key()
        self._model = os.getenv("DEEPSEEK_MODEL", DEEPSEEK_MODEL)
        self._available = bool(self._api_key)
        if self._available:
            self._client = self._build_client()
            logger.info(f"AI 服务已就绪（key 来源: {'环境变量' if os.getenv('DEEPSEEK_API_KEY') else ('持久化文件' if not api_key else '参数')}）")

    def _build_client(self) -> AsyncOpenAI:
        return AsyncOpenAI(
            api_key=self._api_key,
            base_url=DEEPSEEK_BASE_URL,
            timeout=REQUEST_TIMEOUT,
            max_retries=2,
        )

    def configure(self, api_key: str):
        """动态配置API密钥（同时持久化，重启后自动恢复）"""
        self._api_key = api_key
        self._client = self._build_client()
        self._available = True
        _persist_key(api_key)

    @property
    def available(self) -> bool:
        return self._available

    @property
    def model(self) -> str:
        return self._model

    async def chat(
        self,
        messages: list[dict],
        stream: bool = False,
        context: str = "",
        model: Optional[str] = None,
    ) -> str | AsyncIterator[str]:
        """对话接口，支持市场上下文注入"""
        if not self._available:
            return "AI服务未配置，请先设置DeepSeek API密钥。"

        try:
            system_content = SYSTEM_PROMPT
            if context:
                system_content += f"\n\n【用户当前市场数据上下文】\n{context}\n请结合以上实时数据回答用户问题。"
            full_messages = [{"role": "system", "content": system_content}] + messages
            response = await self._client.chat.completions.create(
                model=model or self._model,
                messages=full_messages,
                max_tokens=2048,
                temperature=0.7,
                stream=stream
            )
            if stream:
                return self._stream_response(response)
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"AI对话失败: {e}")
            return f"AI服务调用失败: {str(e)}"

    async def _stream_response(self, response) -> AsyncIterator[str]:
        """处理流式响应"""
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def analyze_stock(
        self,
        stock_name: str,
        stock_code: str,
        market: str,
        financial_data: dict,
        analysis_results: Optional[dict] = None,
        extra_context: str = ""
    ) -> str:
        """综合分析股票，支持联网搜索上下文注入"""
        if not self._available:
            return json.dumps({
                "error": "AI服务未配置",
                "summary": "请先设置DeepSeek API密钥以使用AI分析功能。",
                "recommendations": []
            }, ensure_ascii=False)

        market_names = {"A": "A股", "US": "美股", "HK": "港股"}
        market_name = market_names.get(market, market)

        # 联网实时信息
        context_block = ""
        if extra_context:
            context_block = f"""

**联网实时信息（最新新闻+全网搜索）：**
{extra_context}

请务必结合以上最新的新闻和公开信息进行分析判断，尤其关注：
- 是否有重大利好或利空消息
- 行业政策变化或监管动向
- 公司公告（回购/增减持/诉讼/业绩预告等）
- 市场情绪和机构观点"""

        user_prompt = f"""请对以下股票进行综合分析：

**基本信息：**
- 股票名称：{stock_name}
- 股票代码：{stock_code}
- 市场：{market_name}
{context_block}

**财务数据：**
{json.dumps(financial_data, ensure_ascii=False, indent=2)}

**技术分析结果：**
{json.dumps(analysis_results, ensure_ascii=False, indent=2) if analysis_results else "暂无技术分析数据"}

请按以下JSON格式返回分析结果（只返回JSON，不要其他内容）：
{{
    "summary": "总体评价（150字以内，如果有实时新闻请结合分析）",
    "valuation_analysis": "估值分析（50字以内）",
    "profitability_analysis": "盈利能力分析（50字以内）",
    "risk_analysis": "风险分析（50字以内，结合最新消息面）",
    "technical_analysis": "技术面分析（50字以内）",
    "strength_score": 评分(1-10，综合考虑基本面+消息面+技术面),
    "recommendations": ["建议1", "建议2", "建议3"],
    "risk_warnings": ["风险点1", "风险点2"],
    "news_impact": "最新消息对股价的影响判断（30字以内）"
}}"""

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=2048,
                temperature=0.5,
                response_format={"type": "json_object"}
            )
            content = response.choices[0].message.content
            result = json.loads(content)
            result["stock_name"] = stock_name
            result["stock_code"] = stock_code
            result["market"] = market
            return json.dumps(result, ensure_ascii=False)
        except json.JSONDecodeError:
            logger.warning("AI返回的内容不是有效JSON，使用原始文本")
            return json.dumps({
                "stock_name": stock_name,
                "stock_code": stock_code,
                "summary": content[:200],
                "strength_score": 5,
                "recommendations": ["请查看详细分析"],
                "risk_warnings": []
            }, ensure_ascii=False)
        except Exception as e:
            logger.error(f"AI股票分析失败: {e}")
            return json.dumps({
                "error": str(e),
                "stock_name": stock_name,
                "stock_code": stock_code,
                "summary": "AI分析暂时不可用",
                "recommendations": ["请稍后重试"],
                "risk_warnings": []
            }, ensure_ascii=False)

    async def generate_report(
        self,
        portfolio: list[dict],
        period: str = "weekly"
    ) -> str:
        """生成投资组合报告"""
        if not self._available:
            return json.dumps({
                "error": "AI服务未配置",
                "title": f"{'周' if period == 'weekly' else '月'}度报告",
                "summary": "请先设置DeepSeek API密钥。",
                "portfolio_analysis": [],
                "market_outlook": "",
                "suggestions": []
            }, ensure_ascii=False)

        portfolio_json = json.dumps(portfolio, ensure_ascii=False, indent=2)
        period_name = "周" if period == "weekly" else "月"

        user_prompt = f"""请根据以下投资组合数据，生成一份专业的{period_name}度分析报告：

**投资组合：**
{portfolio_json}

请按以下JSON格式返回报告（只返回JSON）：
{{
    "title": "报告标题",
    "summary": "报告摘要（150字以内）",
    "portfolio_analysis": [
        {{"stock": "股票名", "analysis": "分析（30字以内）", "action": "持有/增持/减持"}}
    ],
    "market_outlook": "市场展望（100字以内）",
    "suggestions": ["建议1", "建议2", "建议3"],
    "risk_assessment": "风险评估（50字以内）"
}}"""

        try:
            response = await self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=2048,
                temperature=0.5,
                response_format={"type": "json_object"}
            )
            result = json.loads(response.choices[0].message.content)
            return json.dumps(result, ensure_ascii=False)
        except Exception as e:
            logger.error(f"AI报告生成失败: {e}")
            return json.dumps({
                "error": str(e),
                "title": f"{period_name}度报告",
                "summary": "报告生成失败，请稍后重试。"
            }, ensure_ascii=False)


# 全局AI服务实例（需配置API密钥后可用）
ai_service = DeepSeekAIService()
