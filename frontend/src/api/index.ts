import axios from "axios"
import { ElMessage } from "element-plus"

const api = axios.create({
  baseURL: "/api",
  timeout: 30000,
  headers: { "Content-Type": "application/json" }
})

// 请求拦截器
api.interceptors.request.use(
  (config) => config,
  (error) => Promise.reject(error)
)

// 响应拦截器 — 统一错误处理
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      const { status, data } = error.response
      const msg = data?.detail || data?.message || error.message
      if (status === 500) {
        ElMessage.error(`服务器错误: ${msg}`)
      } else if (status === 404) {
        ElMessage.warning(`接口不存在: ${error.config?.url}`)
      } else if (status >= 400) {
        ElMessage.error(msg)
      }
    } else if (error.code === "ECONNABORTED") {
      ElMessage.error("请求超时，请检查网络")
    } else {
      ElMessage.error("网络连接失败，请确认后端服务已启动")
    }
    return Promise.reject(error)
  }
)

// 公司信息API
export const companyApi = {
  getMarkets: () => api.get("/companies/markets"),
  getCompany: (market: string, code: string) => api.get(`/companies/${market}/${code}`),
  getPrice: (market: string, code: string) => api.get(`/companies/${market}/${code}/price`),
  getFinancial: (market: string, code: string) => api.get(`/companies/${market}/${code}/financial`),
  getHistory: (market: string, code: string, period = "daily", days = 365) =>
    api.get(`/companies/${market}/${code}/history`, { params: { period, days } }),
  getStockList: (market: string, limit = 50) =>
    api.get(`/companies/${market}/list`, { params: { limit } }),
  getIndices: () => api.get("/companies/indices/overview")
}

// 分析API
export const analysisApi = {
  valuation: (data: Record<string, number>) => api.post("/analysis/valuation", data),
  profitability: (data: Record<string, number>) => api.post("/analysis/profitability", data),
  solvency: (data: Record<string, number>) => api.post("/analysis/solvency", data),
  growth: (data: Record<string, number>) => api.post("/analysis/growth", data),
  technical: (data: { prices: number[]; highs?: number[]; lows?: number[] }) =>
    api.post("/analysis/technical", data),
  comprehensive: (data: Record<string, any>) => api.post("/analysis/comprehensive", data),
  zscore: (data: Record<string, number>) => api.post("/analysis/zscore", data),
  dupont: (data: Record<string, number>) => api.post("/analysis/dupont", data)
}

// 预警API
export const alertApi = {
  getRules: () => api.get("/alerts/rules"),
  check: (data: Record<string, number>) => api.post("/alerts/check", data),
  getHistory: (companyCode?: string, limit = 100) =>
    api.get("/alerts/history", { params: { company_code: companyCode, limit } }),
  getStats: () => api.get("/alerts/stats"),
  clearHistory: () => api.delete("/alerts/history")
}

// 定时任务API
export const schedulerApi = {
  getStatus: () => api.get("/scheduler/status"),
  start: () => api.post("/scheduler/start"),
  stop: () => api.post("/scheduler/stop"),
  getWatched: () => api.get("/scheduler/watched").then(res => {
    // 兼容两种返回格式：{stocks:[...]} 或直接数组
    const d = res.data
    res.data = Array.isArray(d) ? d : (d?.stocks || [])
    return res
  }),
  addWatch: (data: { code: string; market: string; name?: string }) =>
    api.post("/scheduler/watch", data),
  removeWatch: (code: string) => api.delete(`/scheduler/watch/${code}`),
  getLog: (limit = 50) => api.get("/scheduler/log", { params: { limit } })
}

// AI分析API
export const aiApi = {
  getStatus: () => api.get("/ai/status"),
  configure: (apiKey: string) => api.post("/ai/config", { api_key: apiKey }),
  chat: (message: string, history: Array<{ role: string; content: string }> = []) =>
    api.post("/ai/chat", { message, history }, { timeout: 180000 }),
  analyze: (data: {
    stock_name: string
    stock_code: string
    market?: string
    financial_data?: Record<string, any>
    analysis_results?: Record<string, any> | null
  }) => api.post("/ai/analyze", data, { timeout: 180000 }),
  report: (portfolio: Array<Record<string, any>>, period = "weekly") =>
    api.post("/ai/report", { portfolio, period }, { timeout: 180000 }),
  searchInfo: (data: { code: string; name?: string; market?: string; web_search?: boolean }) =>
    api.post("/ai/search-info", data),
  analyzeWithNews: (data: {
    stock_name: string
    stock_code: string
    market?: string
    financial_data?: Record<string, any>
    analysis_results?: Record<string, any> | null
    include_news?: boolean
    include_web?: boolean
  }) => api.post("/ai/analyze-with-news", data)
}

// 市场行情API
export const marketApi = {
  getIndices: () => api.get("/market/indices"),
  getBoards: () => api.get("/market/boards"),
  getStocks: (params?: {
    board?: string
    keyword?: string
    sort_by?: string
    sort_order?: string
    page?: number
    page_size?: number
  }) => api.get("/market/stocks", { params }),
  getTopStocks: (sort_by = "change", limit = 20) =>
    api.get("/market/stocks/top", { params: { sort_by, limit } })
}

// 持仓管理API
export const holdingsApi = {
  list: () => api.get("/holdings"),
  add: (data: { code: string; market?: string; name?: string; quantity: number; avg_cost: number }) =>
    api.post("/holdings", data),
  update: (id: number, data: { quantity?: number; avg_cost?: number; name?: string }) =>
    api.put(`/holdings/${id}`, data),
  delete: (id: number) => api.delete(`/holdings/${id}`)
}

// 资金流向API
export const fundflowApi = {
  getOverview: () => api.get("/fundflow/overview"),
  getNorthBound: () => api.get("/fundflow/north-bound"),
  getSectorFlow: (indicator = "今日") => api.get("/fundflow/sector", { params: { indicator } }),
  getStockFlow: (code: string, market = "A") => api.get(`/fundflow/stock/${code}`, { params: { market } }),
  getIndividualOrder: (code: string) => api.get(`/fundflow/individual-order/${code}`)
}

// 龙虎榜API
export const dragontigerApi = {
  getDaily: (tradeDate?: string) => api.get("/dragontiger/daily", { params: tradeDate ? { trade_date: tradeDate } : {} }),
  getStockDetail: (code: string, days = 5) => api.get(`/dragontiger/stock/${code}`, { params: { days } }),
  getStats: () => api.get("/dragontiger/stats")
}

// 选股器API
export const screenerApi = {
  getFactors: () => api.get("/screener/factors"),
  getPresets: () => api.get("/screener/presets"),
  screen: (data: { factors: Record<string, number>; board?: string; sort_by?: string; sort_order?: string; limit?: number }) =>
    api.post("/screener/screen", data),
  quickScreen: (presetId: string, board?: string, limit?: number) =>
    api.get(`/screener/quick/${presetId}`, { params: { board, limit } })
}

// 回测API
export const backtestApi = {
  getStrategies: () => api.get("/backtest/strategies"),
  run: (data: { code: string; strategy: string; params?: Record<string, number>; initial_capital?: number; days?: number; commission_rate?: number; slippage?: number }) =>
    api.post("/backtest/run", data),
  optimize: (data: { code: string; strategy: string; param_grid: Record<string, number[]>; metric?: string; days?: number }) =>
    api.post("/backtest/optimize", data)
}

// 模拟交易API
export const papertradeApi = {
  createAccount: (data: { name?: string; initial_capital?: number }) =>
    api.post("/papertrade/accounts", data),
  listAccounts: () => api.get("/papertrade/accounts"),
  getAccount: (id: number) => api.get(`/papertrade/accounts/${id}`),
  deleteAccount: (id: number) => api.delete(`/papertrade/accounts/${id}`),
  placeOrder: (id: number, data: { code: string; market?: string; action: string; quantity: number }) =>
    api.post(`/papertrade/accounts/${id}/orders`, data),
  getTrades: (id: number) => api.get(`/papertrade/accounts/${id}/trades`),
  getStats: (id: number) => api.get(`/papertrade/accounts/${id}/stats`),
  getLeaderboard: () => api.get("/papertrade/leaderboard")
}

// AI基金经理API
export const fundmanagerApi = {
  // 市场情报
  getBriefing: () => api.get("/fundmanager/intelligence/briefing"),
  getAnomalies: () => api.get("/fundmanager/intelligence/anomalies"),
  getSectors: () => api.get("/fundmanager/intelligence/sectors"),
  getMacro: () => api.get("/fundmanager/intelligence/macro"),
  getGlobal: () => api.get("/fundmanager/intelligence/global"),
  getNewsSentiment: (code: string, name?: string, market?: string) =>
    api.get("/fundmanager/intelligence/news-sentiment", { params: { code, name, market } }),
  // 投资决策
  scoreStock: (data: { code: string; name?: string; market?: string }) =>
    api.post("/fundmanager/decision/score", data),
  recommendStock: (data: { code: string; name?: string; market?: string; capital?: number }) =>
    api.post("/fundmanager/decision/recommend", data),
  getPools: () => api.get("/fundmanager/decision/pools"),
  managePool: (data: { code: string; name?: string; action?: string; target_pool?: string; market?: string }) =>
    api.post("/fundmanager/decision/pools/manage", data),
  positionSize: (data: { capital?: number; score?: number; volatility?: number; win_prob?: number; method?: string }) =>
    api.post("/fundmanager/decision/position-size", data),
  getDecisionLog: (limit?: number) => api.get("/fundmanager/decision/log", { params: { limit } }),
  // 工作流
  getPreMarket: () => api.get("/fundmanager/workflow/pre-market"),
  getAuction: () => api.get("/fundmanager/workflow/auction"),
  getOpenMonitoring: () => api.get("/fundmanager/workflow/open-monitoring"),
  getMorning: () => api.get("/fundmanager/workflow/morning"),
  getMidday: () => api.get("/fundmanager/workflow/midday"),
  getClose: () => api.get("/fundmanager/workflow/close"),
  getDragonTigerReview: () => api.get("/fundmanager/workflow/dragon-tiger"),
  getAnnouncements: () => api.get("/fundmanager/workflow/announcements"),
  getEvening: () => api.get("/fundmanager/workflow/evening"),
  getWeekly: () => api.get("/fundmanager/workflow/weekly"),
  getMonthly: () => api.get("/fundmanager/workflow/monthly"),
  // 执行模式
  getExecMode: () => api.get("/fundmanager/execution/mode"),
  setExecMode: (data: { mode: string; max_position_ratio?: number; max_single_ratio?: number; max_drawdown_limit?: number }) =>
    api.post("/fundmanager/execution/mode", data),
  getWorkflowLog: (limit?: number) => api.get("/fundmanager/execution/log", { params: { limit } }),
  // 绩效评估
  getPerformance: (data: { equity_curve?: number[]; benchmark?: string; period?: string }) =>
    api.post("/fundmanager/performance/report", data),
  getBrinson: (data: { portfolio_weights: Record<string, number>; benchmark_weights: Record<string, number>; portfolio_returns: Record<string, number>; benchmark_returns: Record<string, number> }) =>
    api.post("/fundmanager/performance/brinson", data),
  getBenchmark: (data: { equity_curve?: number[]; benchmark?: string }) =>
    api.post("/fundmanager/performance/benchmark", data),
  getRiskMetrics: (data: { daily_returns?: number[]; risk_free_rate?: number }) =>
    api.post("/fundmanager/performance/risk-metrics", data),
  // AI增强
  aiAnalyze: (data: { code: string; name?: string; market?: string }) =>
    api.post("/fundmanager/ai/analyze", data),
  aiChat: (message: string) =>
    api.post("/fundmanager/ai/chat", { message })
}

// 扩展市场数据API
export const marketdataApi = {
  getMarginTrading: (tradeDate?: string) =>
    api.get("/marketdata/margin-trading", { params: tradeDate ? { trade_date: tradeDate } : {} }),
  getStockMargin: (code: string, startDate?: string, endDate?: string) =>
    api.get("/marketdata/margin-trading/stock", { params: { code, start_date: startDate, end_date: endDate } }),
  getShareholders: (code: string) =>
    api.get("/marketdata/shareholders", { params: { code } }),
  getLockupExpiry: (days = 30) =>
    api.get("/marketdata/lockup-expiry", { params: { days } }),
  getBlockTrades: (date?: string) =>
    api.get("/marketdata/block-trades", { params: date ? { date } : {} }),
  getDividends: (code?: string, year?: string) =>
    api.get("/marketdata/dividends", { params: { code, year } }),
  getConceptBoards: () =>
    api.get("/marketdata/concept-boards"),
  getConceptBoardStocks: (boardCode: string) =>
    api.get(`/marketdata/concept-boards/${boardCode}/stocks`),
}

// 风控系统API
export const riskcontrolApi = {
  getConfig: () => api.get("/riskcontrol/config"),
  updateConfig: (data: Record<string, any>) => api.post("/riskcontrol/config", data),
  getBlacklist: () => api.get("/riskcontrol/blacklist"),
  addToBlacklist: (data: { code: string; name?: string; reason?: string }) =>
    api.post("/riskcontrol/blacklist", data),
  removeFromBlacklist: (code: string) => api.delete(`/riskcontrol/blacklist/${code}`),
  checkRisk: (data: {
    code: string; action?: string; amount?: number; capital?: number;
    positions?: any[]; daily_pnl?: number; industry?: string
  }) => api.post("/riskcontrol/check", data),
}

// 量化交易API
export const quantApi = {
  getStrategies: () => api.get("/quant/strategies"),
  backtest: (data: {
    code: string; strategy: string; params?: Record<string, number>;
    initial_capital?: number; days?: number;
    stop_loss_pct?: number; take_profit_pct?: number;
    trailing_stop_pct?: number; max_position_pct?: number; max_drawdown_pct?: number;
  }) => api.post("/quant/backtest", data),
  simulate: (data: { code: string; strategy: string; params?: Record<string, number>; days?: number; initial_capital?: number }) =>
    api.post("/quant/simulate", data),
  getSimAccounts: () => api.get("/quant/simulate/accounts")
}

// 高级分析API
export const advancedApi = {
  dcfValuation: (data: {
    free_cash_flow: number; growth_rate?: number; terminal_growth?: number;
    wacc?: number; high_growth_years?: number; shares_outstanding?: number; net_debt?: number;
  }) => api.post("/advanced/dcf", data),
  ddmValuation: (data: {
    dividend_per_share: number; growth_rate?: number; terminal_growth?: number;
    required_return?: number; high_growth_years?: number; payout_ratio?: number; eps?: number;
  }) => api.post("/advanced/ddm", data),
  chipDistribution: (code: string, market?: string) =>
    api.get("/advanced/chip-distribution", { params: { code, market } }),
  convertibleBonds: (keyword?: string, sortBy?: string, limit?: number) =>
    api.get("/advanced/convertible-bonds", { params: { keyword, sort_by: sortBy, limit } }),
  etfData: (keyword?: string, etfType?: string, sortBy?: string, limit?: number) =>
    api.get("/advanced/etf", { params: { keyword, etf_type: etfType, sort_by: sortBy, limit } }),
  comprehensiveValuation: (data: {
    code?: string; market?: string; free_cash_flow?: number; dividend_per_share?: number;
    eps?: number; shares_outstanding?: number; net_debt?: number;
    growth_rate?: number; wacc?: number; terminal_growth?: number;
  }) => api.post("/advanced/comprehensive-valuation", data),
}

export default api
