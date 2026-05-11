"""
AI基金经理自动驾驶 - API路由
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional

router = APIRouter()


# ─── 市场情报 ───

@router.get("/intelligence/briefing")
async def get_market_briefing():
    """综合市场情报简报"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.generate_briefing()


@router.get("/intelligence/anomalies")
async def get_market_anomalies():
    """全市场异动扫描"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.scan_anomalies()


@router.get("/intelligence/sectors")
async def get_sector_rotation():
    """行业轮动分析"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.sector_rotation_analysis()


@router.get("/intelligence/macro")
async def get_macro_tracker():
    """宏观数据追踪"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.macro_tracker()


@router.get("/intelligence/global")
async def get_global_linkage():
    """国际市场联动"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.global_market_linkage()


@router.get("/intelligence/news-sentiment")
async def get_news_sentiment(
    code: str = Query(..., description="股票代码"),
    name: str = Query("", description="股票名称"),
    market: str = Query("A", description="市场 A/US/HK"),
):
    """新闻情感分析"""
    from app.services.fund_manager.intelligence import intelligence
    return await intelligence.news_sentiment(code, name, market)


# ─── 投资决策 ───

@router.post("/decision/score")
async def score_stock(data: dict):
    """多维度综合评分"""
    from app.services.fund_manager.decision import engine
    code = data.get("code", "")
    if not code:
        raise HTTPException(400, "请提供股票代码")
    return await engine.score_stock(
        code,
        data.get("name", ""),
        data.get("market", "A"),
    )


@router.post("/decision/recommend")
async def recommend_stock(data: dict):
    """完整投资建议（评分+仓位+止损止盈）"""
    from app.services.fund_manager.decision import engine
    code = data.get("code", "")
    if not code:
        raise HTTPException(400, "请提供股票代码")
    return await engine.generate_recommendation(
        code,
        data.get("name", ""),
        data.get("market", "A"),
        data.get("capital", 100000),
    )


@router.get("/decision/pools")
async def get_stock_pools():
    """股票池管理"""
    from app.services.fund_manager.decision import engine
    return engine.get_pools()


@router.post("/decision/pools/manage")
async def manage_stock_pool(data: dict):
    """手动管理股票池"""
    from app.services.fund_manager.decision import engine
    code = data.get("code", "")
    name = data.get("name", "")
    action = data.get("action", "")  # move_to_core / move_to_watch / remove
    target = data.get("target_pool", "watch")

    # 先评分
    scoring = await engine.score_stock(code, name, data.get("market", "A"))
    if action == "remove":
        for pool_name in ["core", "watch", "eliminated"]:
            engine.stock_pool[pool_name] = [
                s for s in engine.stock_pool[pool_name] if s["code"] != code
            ]
        return {"status": "removed", "code": code, "pools": engine.get_pools()}

    engine.manage_pool(code, name, scoring)
    if target and target in engine.stock_pool:
        # 强制移动到目标池
        for pool_name in ["core", "watch", "eliminated"]:
            engine.stock_pool[pool_name] = [
                s for s in engine.stock_pool[pool_name] if s["code"] != code
            ]
        engine.stock_pool[target].append({
            "code": code, "name": name,
            "score": scoring.get("composite_score", 50),
            "signal": scoring.get("signal", "hold"),
            "updated": __import__('datetime').datetime.now().isoformat()
        })
    return {"status": "ok", "pools": engine.get_pools()}


@router.post("/decision/position-size")
async def calculate_position(data: dict):
    """仓位计算"""
    from app.services.fund_manager.decision import engine
    return engine.calculate_position_size(
        capital=data.get("capital", 100000),
        score=data.get("score", 50),
        volatility=data.get("volatility", 0.02),
        win_prob=data.get("win_prob", 0.55),
        risk_per_trade=data.get("risk_per_trade", 0.02),
        method=data.get("method", "all"),
    )


@router.get("/decision/log")
async def get_decision_log(limit: int = Query(30, ge=1, le=200)):
    """决策日志"""
    from app.services.fund_manager.decision import engine
    return {"log": engine.get_decision_log(limit)}


# ─── 工作流 ───

@router.get("/workflow/pre-market")
async def pre_market_briefing():
    """盘前简报"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.pre_market_briefing()


@router.get("/workflow/auction")
async def auction_analysis():
    """集合竞价分析"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.auction_analysis()


@router.get("/workflow/open-monitoring")
async def open_monitoring():
    """开盘监控"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.open_monitoring()


@router.get("/workflow/morning")
async def morning_summary():
    """早盘小结"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.morning_summary()


@router.get("/workflow/midday")
async def midday_analysis():
    """午盘分析"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.midday_analysis()


@router.get("/workflow/close")
async def close_analysis():
    """收盘分析"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.close_analysis()


@router.get("/workflow/dragon-tiger")
async def dragon_tiger_review():
    """龙虎榜+资金流向"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.dragon_tiger_analysis()


@router.get("/workflow/announcements")
async def announcement_review():
    """公告解读"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.announcement_review()


@router.get("/workflow/evening")
async def evening_report():
    """晚间报告"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.evening_report()


@router.get("/workflow/weekly")
async def weekly_report():
    """周度报告"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.weekly_report()


@router.get("/workflow/monthly")
async def monthly_report():
    """月度报告"""
    from app.services.fund_manager.workflow import workflow
    return await workflow.monthly_report()


# ─── 执行模式 ───

@router.get("/execution/mode")
async def get_exec_mode():
    """获取执行模式配置"""
    from app.services.fund_manager.workflow import workflow
    return workflow.get_mode_config()


@router.post("/execution/mode")
async def set_exec_mode(data: dict):
    """设置执行模式"""
    from app.services.fund_manager.workflow import workflow
    mode = data.get("mode", "suggestion")
    if mode not in ("suggestion", "semi_auto", "full_auto"):
        raise HTTPException(400, "无效的执行模式，可选: suggestion / semi_auto / full_auto")
    workflow.set_exec_mode(mode, **{k: v for k, v in data.items() if k != "mode"})
    return {"status": "ok", "config": workflow.get_mode_config()}


@router.get("/execution/log")
async def get_workflow_log(limit: int = Query(30, ge=1, le=200)):
    """工作流日志"""
    from app.services.fund_manager.workflow import workflow
    return {"log": workflow.get_log(limit)}


# ─── 绩效评估 ───

@router.post("/performance/report")
async def performance_report(data: dict):
    """绩效评估报告"""
    from app.services.fund_manager.performance import evaluator
    equity = data.get("equity_curve", [])
    benchmark = data.get("benchmark", "CSI300")
    period = data.get("period", "daily")

    if period == "daily":
        return await evaluator.daily_performance_report(equity)
    elif period == "monthly":
        return await evaluator.monthly_performance_report(equity)
    return await evaluator.full_performance_report(equity, benchmark)


@router.post("/performance/brinson")
async def brinson_analysis(data: dict):
    """Brinson归因分析"""
    from app.services.fund_manager.performance import evaluator
    return evaluator.brinson_attribution(
        portfolio_weights=data.get("portfolio_weights", {}),
        benchmark_weights=data.get("benchmark_weights", {}),
        portfolio_returns=data.get("portfolio_returns", {}),
        benchmark_returns=data.get("benchmark_returns", {}),
    )


@router.post("/performance/benchmark")
async def benchmark_comparison(data: dict):
    """基准对比"""
    from app.services.fund_manager.performance import evaluator
    equity = data.get("equity_curve", [])
    benchmark = data.get("benchmark", "CSI300")
    return await evaluator.benchmark_comparison(equity, benchmark)


@router.post("/performance/risk-metrics")
async def risk_metrics(data: dict):
    """风险指标计算"""
    from app.services.fund_manager.performance import evaluator
    returns = data.get("daily_returns", [])
    rf_rate = data.get("risk_free_rate", 0.025)
    return evaluator.calculate_risk_metrics(returns, rf_rate)


# ─── AI增强分析 ───

@router.post("/ai/analyze")
async def ai_comprehensive_analysis(data: dict):
    """使用DeepSeek AI进行综合分析（整合情报+决策+绩效）"""
    from app.services.fund_manager.intelligence import intelligence
    from app.services.fund_manager.decision import engine
    from app.services.ai import ai_service

    if not ai_service.available:
        raise HTTPException(503, "AI服务未配置，请先设置DeepSeek API密钥")

    code = data.get("code", "")
    name = data.get("name", "")
    market = data.get("market", "A")

    # 获取所有分析数据
    scoring = await engine.score_stock(code, name, market)
    sentiment = await intelligence.news_sentiment(code, name, market)
    briefing = await intelligence.generate_briefing()

    import json as _json
    context = _json.dumps({
        "stock_scoring": scoring,
        "news_sentiment": sentiment,
        "market_briefing": {
            "risk_level": briefing.get("risk_level"),
            "rotation": briefing.get("rotation_signal"),
            "macro": briefing.get("macro_condition"),
            "top_sectors": briefing.get("top_sectors", []),
        }
    }, ensure_ascii=False)

    prompt = f"""请作为AI基金经理，基于以下数据对股票 {name}({code}) 进行综合分析，给出投资决策建议。

分析数据：
{context}

请返回JSON（只返回JSON）：
{{
    "investment_thesis": "核心投资逻辑（80字以内）",
    "quality_assessment": "公司质量评估（60字以内）",
    "timing_judgment": "当前时机判断（60字以内，现在是不是买入/卖出的好时机）",
    "confidence_level": "置信度（high/medium/low）",
    "position_recommendation": "仓位建议（轻仓5-15%/中仓15-30%/重仓30-50%）",
    "upside_catalysts": ["上行催化剂1", "催化剂2"],
    "downside_risks": ["下行风险1", "风险2"],
    "action": "具体操作建议（买入/持有/减仓/卖出）",
    "target_price_rationale": "目标价逻辑（30字以内）",
    "monitoring_points": ["需要持续关注的要点1", "要点2"]
}}"""

    try:
        response = await ai_service._client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": "你是财智通AI基金经理，负责对股票进行深度分析和投资决策。请给出明确、有依据、可操作的建议。"},
                {"role": "user", "content": prompt}
            ],
            max_tokens=800,
            temperature=0.5,
            response_format={"type": "json_object"}
        )
        result = _json.loads(response.choices[0].message.content)
        result["code"] = code
        result["name"] = name
        result["composite_score"] = scoring.get("composite_score")
        result["signal"] = scoring.get("signal")
        result["ai_powered"] = True
        return result
    except Exception as e:
        raise HTTPException(500, f"AI分析失败: {str(e)}")


@router.post("/ai/chat")
async def ai_fund_manager_chat(data: dict):
    """与AI基金经理对话"""
    from app.services.ai import ai_service
    from app.services.fund_manager.intelligence import intelligence

    if not ai_service.available:
        raise HTTPException(503, "AI服务未配置")

    message = data.get("message", "")
    if not message:
        raise HTTPException(400, "请输入问题")

    # 获取实时市场上下文
    briefing = await intelligence.generate_briefing()
    market_context = f"""当前市场环境：风险等级{briefing.get('risk_level', '未知')}，
行业轮动{briefing.get('rotation_signal', '未知')}，
宏观面{briefing.get('macro_condition', '未知')}，
涨停{ briefing.get('anomalies_summary',{}).get('limit_up',0)}家，
跌停{briefing.get('anomalies_summary',{}).get('limit_down',0)}家"""

    try:
        response = await ai_service._client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": f"""你是财智通AI基金经理，一位经验丰富的投资经理。
你可以：推荐股票、分析持仓、制定策略、评估风险、解读市场。
风格：直接、有观点、用数据说话、敢于明确看多或看空。

{market_context}"""},
                {"role": "user", "content": message}
            ],
            max_tokens=1024,
            temperature=0.7,
        )
        return {
            "reply": response.choices[0].message.content,
            "market_context": market_context,
            "ai_powered": True,
        }
    except Exception as e:
        raise HTTPException(500, f"对话失败: {str(e)}")
