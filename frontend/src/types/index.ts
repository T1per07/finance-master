export interface Company {
  code: string
  name: string
  market: string
  industry?: string
  list_date?: string
  description?: string
  website?: string
}

export interface StockPrice {
  code: string
  name: string
  price: number
  change: number
  volume: number
  high?: number
  low?: number
  open?: number
  prev_close?: number
}

export interface FinancialData {
  code: string
  report_date?: string
  revenue?: number
  net_income?: number
  total_assets?: number
  total_liabilities?: number
  total_equity?: number
  eps?: number
  roe?: number
  gross_margin?: number
  net_margin?: number
  debt_ratio?: number
  current_ratio?: number
  operating_cashflow?: number
  free_cashflow?: number
}

export interface ValuationResult {
  pe: number | null
  pb: number | null
  ps: number | null
  roe: number | null
  roa: number | null
  gross_margin: number | null
  net_margin: number | null
  debt_ratio: number | null
  current_ratio: number | null
  risk_score: number
}

export interface AlertItem {
  type: string
  level: "info" | "warning" | "danger"
  message: string
  threshold?: number
  company_code?: string
  time?: string
}

export interface AlertRule {
  name: string
  level: string
  message: string
  threshold: number
}

export interface HistoricalPrice {
  date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface TechnicalAnalysis {
  ma5: number[]
  ma10: number[]
  ma20: number[]
  macd: { macd: number[]; signal: number[]; histogram: number[] }
  rsi: number[]
  signal: {
    overall: string
    signals: Array<{ type: string; direction: string; desc: string }>
    bullish_count: number
    bearish_count: number
  }
}

export interface ComprehensiveResult {
  valuation: ValuationResult
  profitability: Record<string, any>
  solvency: Record<string, any>
  growth: Record<string, any>
  z_score: { z_score: number | null; zone: string }
  technical: TechnicalAnalysis | null
  alerts: AlertItem[]
}

// AI分析相关类型
export interface AIStatus {
  available: boolean
  model: string
  provider: string
}

export interface AIChatResponse {
  response: string
  model: string
}

export interface AIStockAnalysis {
  stock_name?: string
  stock_code?: string
  market?: string
  summary: string
  valuation_analysis?: string
  profitability_analysis?: string
  risk_analysis?: string
  technical_analysis?: string
  strength_score: number
  recommendations: string[]
  risk_warnings: string[]
  error?: string
}

export interface AIReportResult {
  title: string
  summary: string
  portfolio_analysis?: Array<{ stock: string; analysis: string; action: string }>
  market_outlook?: string
  suggestions?: string[]
  risk_assessment?: string
  error?: string
}

// 市场行情相关类型
export interface MarketStock {
  code: string
  name: string
  price: number
  change: number
  volume: number
  amount: number
  high: number
  low: number
  open: number
  prev_close: number
  turnover?: number
  market_cap?: number
  pe?: number
}

export interface MarketIndex {
  code: string
  name: string
  price: number
  change: number
  volume: number
  high: number
  low: number
  open: number
  prev_close: number
}

export interface BoardInfo {
  key: string
  name: string
  prefix: string
}

// 持仓相关类型
export interface HoldingItem {
  id: number
  code: string
  market: string
  name: string
  quantity: number
  avg_cost: number
  price: number
  change: number
  market_value: number
  cost_basis: number
  pnl: number
  pnl_pct: number
  created_at: string
  updated_at: string
}

export interface PortfolioSummary {
  total_cost: number
  total_market_value: number
  total_pnl: number
  total_pnl_pct: number
}

export interface HoldingsResponse {
  items: HoldingItem[]
  count: number
  summary: PortfolioSummary
}

// 联网搜索相关类型
export interface NewsItem {
  date: string
  time: string
  url: string
  title: string
}

export interface WebSearchResult {
  title: string
  url: string
  description: string
  source: string
}

export interface SearchInfoResponse {
  code: string
  name: string
  news: NewsItem[]
  web_results: WebSearchResult[]
  macro_news: NewsItem[]
  total: number
}

export interface AIEnhancedAnalysis extends AIStockAnalysis {
  news_impact?: string
}

// 资金流向相关类型
export interface NorthBoundFlow {
  latest_net_flow: number
  direction: string
  history: Array<{ date: string; net_flow: number }>
  updated: boolean
}

export interface SectorFundFlow {
  sector: string
  price_change: number
  net_flow: number
  net_flow_ratio: number
  super_large_net: number
  large_net: number
  mid_net: number
  small_net: number
}

export interface StockFundFlowItem {
  date: string
  price: number
  price_change: number
  main_net_flow: number
  main_net_ratio: number
  super_large_net: number
  large_net: number
  mid_net: number
  small_net: number
}

export interface StockFundFlow {
  code: string
  market: string
  latest: StockFundFlowItem | null
  history: StockFundFlowItem[]
  summary: { main_net_30d: number; avg_price_change: number }
}

// 龙虎榜相关类型
export interface DragonTigerItem {
  code: string
  name: string
  price_change: number
  turnover_rate: number
  reason: string
  net_buy: number
  buy_amount: number
  sell_amount: number
  amount: number
  reason_detail: string
}

export interface DragonTigerDetailItem {
  trade_date: string
  reason: string
  buy_value: number
  sell_value: number
  net_value: number
  broker_name: string
  broker_type: string
  buy_rank: number
  sell_rank: number
}

// 美股/港股类型
export interface ForeignStock {
  code: string
  name: string
  price: number
  change: number
  volume: number
  high: number
  low: number
  open: number
  prev_close: number
}

// 选股器类型
export interface ScreenerFactor {
  id: string
  category: string
  label: string
  min?: number
  max?: number
  enabled: boolean
}

export interface ScreenerPreset {
  id: string
  name: string
  description: string
  factors: Record<string, { min?: number; max?: number }>
}

export interface ScreenerResult {
  code: string
  name: string
  industry: string
  price: number
  change: number
  pe: number
  pb: number
  roe: number
  gross_margin: number
  net_margin: number
  debt_ratio: number
  revenue_growth: number
  market_cap: number
}

// 回测相关类型
export interface BacktestStrategy {
  id: string
  name: string
  params: Record<string, number>
}

// 量化策略类型
export interface QuantStrategy {
  id: string
  name: string
  params: Record<string, number>
  description: string
  risk: "low" | "medium" | "high"
}

export interface BacktestMetrics {
  total_return_pct: number
  cagr_pct: number
  annual_volatility_pct: number
  sharpe_ratio: number
  sortino_ratio: number
  max_drawdown_pct: number
  max_drawdown_days: number
  win_rate_pct: number
  profit_loss_ratio: number
  total_trades: number
  winning_trades: number
  losing_trades: number
  calmar_ratio: number
  turnover: number
  avg_hold_days: number
}

export interface BacktestResult {
  code: string
  strategy: string
  params: Record<string, number>
  metrics: BacktestMetrics
  equity_curve: Array<{ date: string; value: number; return: number }>
  trades: Array<{ date: string; action: string; price: number; shares: number; amount: number; pnl: number }>
  monthly_returns: Array<{ month: string; return: number }>
}

export interface OptimizeResult {
  best_params: Record<string, number>
  best_score: number
  all_results: Array<{ params: Record<string, number>; total_return: number; sharpe: number; max_drawdown: number; trades: number }>
  total_combinations: number
}

// 模拟交易相关类型
export interface PaperAccount {
  id: number
  name: string
  cash: number
  initial_capital: number
  total_market_value: number
  total_value: number
  total_pnl: number
  total_pnl_pct: number
  holdings: HoldingDetail[]
  recent_trades: PaperTrade[]
}

export interface HoldingDetail {
  code: string
  name: string
  market: string
  qty: number
  avg_cost: number
  current_price: number
  market_value: number
  cost_basis: number
  pnl: number
  pnl_pct: number
}

export interface PaperTrade {
  id: number
  date: string
  action: string
  code: string
  name: string
  price: number
  qty: number
  amount: number
  commission: number
  pnl: number
}

// AI基金经理相关类型
export interface MarketBriefing {
  time: string
  risk_level: string
  risk_signals: string[]
  anomalies_summary: Record<string, number>
  top_sectors: Array<{ name: string; change: number; fund_flow?: number }>
  bottom_sectors: Array<{ name: string; change: number; fund_flow?: number }>
  rotation_signal: string
  macro_condition: string
  macro_summary: string
  global_impact: string
  anomalies: Record<string, any[]>
}

export interface MacroIndicator {
  name: string
  value: number | null
  unit?: string
  date?: string
  status?: string
}

export interface MacroData {
  update_time: string
  indicators: MacroIndicator[]
  condition?: string
  conditions?: string[]
  summary?: string
}

export interface NewsSentiment {
  code: string
  name: string
  sentiment: string
  score: number
  news_count: number
  summary: string
  details: Array<{ title: string; score: number; time: string; source: string }>
}

export interface StockScore {
  code: string
  name: string
  market: string
  composite_score: number
  signal: string
  scores: Record<string, { score: number; details?: any; status?: string }>
  time: string
}

export interface InvestmentRecommendation extends StockScore {
  pool_action: { action: string; target_pool: string; score: number }
  position: { capital: number; recommended: { ratio: number; amount: number } }
  risk_management: { entry_price: number; stop_loss: any; take_profit: any }
  summary: string
}

export interface StockPool {
  core: Array<{ code: string; name: string; score: number; signal: string }>
  watch: Array<{ code: string; name: string; score: number; signal: string }>
  eliminated: Array<{ code: string; name: string; score: number; signal: string }>
  summary: Record<string, number>
}

export interface WorkflowReport {
  title?: string
  time: string
  session: string
  [key: string]: any
}

export interface ExecModeConfig {
  mode: string
  max_position_ratio: number
  max_single_ratio: number
  max_drawdown_limit: number
  max_daily_loss: number
}

export interface PerformanceReport {
  time: string
  returns: { total_return: number; annual_return: number; trading_days: number }
  risk_metrics: {
    annual_volatility: number
    sharpe_ratio: number
    sortino_ratio: number
    max_drawdown: number
    calmar_ratio: number
    win_rate: number
    profit_loss_ratio: number
    var_95_daily: number
    information_ratio: number
  }
  benchmark_comparison?: {
    benchmark: string
    portfolio_total_return: number
    benchmark_total_return: number
    excess_return: number
    alpha_annual: number
    beta: number
    information_ratio: number
  }
  overall_rating: string
}

export interface BrinsonResult {
  portfolio_return: number
  benchmark_return: number
  excess_return: number
  allocation_effect: number
  selection_effect: number
  interaction_effect: number
  attribution_summary: string
  sector_details: Array<{
    sector: string
    portfolio_weight: number
    benchmark_weight: number
    portfolio_return: number
    benchmark_return: number
    allocation_effect: number
    selection_effect: number
    interaction_effect: number
  }>
}

// 扩展市场数据类型
export interface MarginTradingData {
  data?: any[]
  margin_stocks?: any[]
  total_count?: number
  time: string
}

export interface ShareholderChange {
  code: string
  trend: string
  change_pct: number
  history: Array<{
    date: string
    shareholders: number
    avg_hold: number
    change_ratio: number
  }>
  time: string
}

export interface LockupExpiryItem {
  code: string
  name: string
  unlock_date: string
  unlock_shares: number
  unlock_value: number
  unlock_ratio: number
}

export interface BlockTradeItem {
  code: string
  name: string
  price: number
  volume: number
  amount: number
  buyer: string
  seller: string
  premium: number
}

export interface DividendItem {
  code: string
  name: string
  ex_date: string
  cash_div: number
  bonus_ratio: number
  transfer_ratio: number
  yield_rate: number
  record_date: string
}

export interface ConceptBoard {
  name: string
  code: string
  change: number
  volume: number
  turnover: number
  leading_stock: string
}

export interface ConceptBoardStock {
  code: string
  name: string
  price: number
  change: number
  volume: number
}

// 风控系统类型
export interface RiskConfig {
  max_total_position: number
  max_single_stock: number
  max_industry_exposure: number
  max_daily_loss: number
  max_drawdown_limit: number
  max_consecutive_loss_days: number
  blacklist: BlacklistItem[]
  enabled: boolean
}

export interface BlacklistItem {
  code: string
  name: string
  reason: string
  added_at: string
}

export interface RiskCheckResult {
  approved: boolean
  blocked: boolean
  warnings: number
  checks: Array<{
    rule: string
    passed: boolean
    message: string
    level: string
  }>
  config_snapshot: Record<string, number>
  time: string
}

// 模拟交易排行榜
export interface LeaderboardEntry {
  id: number
  name: string
  initial_capital: number
  current_value: number
  total_return_pct: number
  total_pnl: number
  trades: number
  win_rate: number
  rank: number
  created_at: string
}
