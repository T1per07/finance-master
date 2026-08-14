<template>
  <div class="analysis-page">
    <!-- 查询区域 -->
    <div class="card-glass">
      <div class="card-title">
        <el-icon><DataAnalysis /></el-icon>
        <span>金融分析中心</span>
      </div>
      <el-form :inline="true">
        <el-form-item label="市场">
          <el-select v-model="searchForm.market" style="width: 120px" @change="onMarketChange">
            <el-option label="A股" value="A" />
            <el-option label="美股" value="US" />
            <el-option label="港股" value="HK" />
          </el-select>
        </el-form-item>
        <el-form-item label="代码">
          <el-input v-model="searchForm.code" placeholder="如: 600519" style="width: 180px">
            <template #prefix><el-icon><Search /></el-icon></template>
          </el-input>
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="loading" @click="runAnalysis" round>
            <el-icon><DataAnalysis /></el-icon> 综合分析
          </el-button>
          <el-button type="success" :loading="loadingNews" @click="runNewsAnalysis" round>
            <el-icon><Search /></el-icon> 联网深度分析
          </el-button>
          <el-button :loading="loadingChart" @click="loadChartData" round>
            <el-icon><TrendCharts /></el-icon> 加载K线图
          </el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 联网搜索结果 -->
    <transition name="fade">
      <div v-if="newsData && newsData.total > 0" class="card-glass" style="margin-top: 16px">
        <div class="card-title">
          <el-icon><Search /></el-icon>
          <span>联网信息采集 ({{ newsData.total }} 条)</span>
          <el-tag v-if="newsData.news.length > 0" type="success" size="small" effect="dark" style="margin-left: 8px">
            {{ newsData.news.length }} 条个股新闻
          </el-tag>
          <el-tag v-if="newsData.web_results.length > 0" type="warning" size="small" effect="dark" style="margin-left: 4px">
            {{ newsData.web_results.length }} 条全网搜索
          </el-tag>
        </div>
        <div v-if="newsData.news.length > 0" class="news-section">
          <div class="news-section-title">个股新闻（新浪财经）</div>
          <div v-for="(n, i) in newsData.news.slice(0, 8)" :key="'n'+i" class="news-item">
            <span class="news-date">{{ n.date }} {{ n.time }}</span>
            <a :href="n.url" target="_blank" class="news-link">{{ n.title }}</a>
          </div>
        </div>
        <div v-if="newsData.web_results.length > 0" class="news-section" style="margin-top: 8px">
          <div class="news-section-title">全网搜索（Bing）</div>
          <div v-for="(r, i) in newsData.web_results.slice(0, 5)" :key="'w'+i" class="news-item">
            <a :href="r.url" target="_blank" class="news-link">{{ r.title }}</a>
            <span class="news-desc">{{ r.description?.slice(0, 120) }}</span>
          </div>
        </div>
      </div>
    </transition>

    <!-- 分析结果 -->
    <transition name="fade">
      <div v-if="result" class="result-section">
        <!-- 顶部：估值雷达图 + Z-Score仪表盘 -->
        <el-row :gutter="16" style="margin-top: 16px">
          <el-col :span="10">
            <div class="card-glass">
              <div class="card-title">
                <el-icon><Trophy /></el-icon>
                <span>估值雷达图</span>
              </div>
              <div ref="radarChartRef" style="width: 100%; height: 300px"></div>
            </div>
          </el-col>
          <el-col :span="7">
            <div class="card-glass">
              <div class="card-title">
                <el-icon><Lock /></el-icon>
                <span>Z-Score 破产预测</span>
              </div>
              <div ref="zscoreGaugeRef" style="width: 100%; height: 200px"></div>
              <div class="zscore-desc">
                <div class="zscore-legend">
                  <span class="legend-safe">Z > 2.99 安全</span>
                  <span class="legend-gray">1.81~2.99 灰色</span>
                  <span class="legend-danger">Z < 1.81 危险</span>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="7">
            <div class="card-glass">
              <div class="card-title">
                <el-icon><Warning /></el-icon>
                <span>风险预警</span>
                <el-tag v-if="result.alerts?.length" type="danger" size="small" effect="dark" style="margin-left: auto">
                  {{ result.alerts.length }}
                </el-tag>
              </div>
              <div v-if="result.alerts?.length > 0" class="alert-list-an">
                <div v-for="(alert, idx) in result.alerts" :key="idx" class="alert-item-an">
                  <div class="alert-dot" :class="alert.level === 'danger' ? 'dot-danger' : 'dot-warning'"></div>
                  <div>
                    <el-tag :type="alert.level === 'danger' ? 'danger' : 'warning'" size="small" effect="dark">
                      {{ alert.level === 'danger' ? '危险' : '警告' }}
                    </el-tag>
                    <span class="alert-msg-an">{{ alert.message }}</span>
                  </div>
                </div>
              </div>
              <el-empty v-else description="无风险预警" :image-size="60" />
            </div>
          </el-col>
        </el-row>

        <!-- 估值指标详情 -->
        <el-row :gutter="16" style="margin-top: 16px">
          <el-col :span="12">
            <div class="card-glass">
              <div class="card-title">
                <el-icon><Money /></el-icon>
                <span>估值分析</span>
              </div>
              <el-row :gutter="12">
                <el-col :span="8" v-for="(gauge, idx) in gaugeCharts" :key="idx">
                  <div :ref="(el: any) => { if (el) gaugeRefs[idx] = el }" style="width: 100%; height: 140px"></div>
                </el-col>
              </el-row>
              <el-descriptions :column="2" border size="small" style="margin-top: 12px">
                <el-descriptions-item label="PE(市盈率)">
                  <span :class="getValueClass(result.valuation.pe, 'pe')">{{ formatNum(result.valuation.pe) }}</span>
                </el-descriptions-item>
                <el-descriptions-item label="PB(市净率)">{{ formatNum(result.valuation.pb) }}</el-descriptions-item>
                <el-descriptions-item label="PS(市销率)">{{ formatNum(result.valuation.ps) }}</el-descriptions-item>
                <el-descriptions-item label="ROE">{{ formatPercent(result.valuation.roe) }}</el-descriptions-item>
                <el-descriptions-item label="ROA">{{ formatPercent(result.valuation.roa) }}</el-descriptions-item>
                <el-descriptions-item label="毛利率">{{ formatPercent(result.valuation.gross_margin) }}</el-descriptions-item>
                <el-descriptions-item label="净利率">{{ formatPercent(result.valuation.net_margin) }}</el-descriptions-item>
                <el-descriptions-item label="资产负债率">{{ formatPercent(result.valuation.debt_ratio) }}</el-descriptions-item>
                <el-descriptions-item label="流动比率">{{ formatNum(result.valuation.current_ratio) }}</el-descriptions-item>
                <el-descriptions-item label="风险评分">
                  <el-tag :type="result.valuation.risk_score > 60 ? 'danger' : result.valuation.risk_score > 30 ? 'warning' : 'success'" effect="dark">
                    {{ result.valuation.risk_score?.toFixed(1) }}
                  </el-tag>
                </el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>

          <!-- 盈利/偿债/成长 -->
          <el-col :span="12">
            <el-row :gutter="16">
              <el-col :span="8">
                <div class="card-glass metric-card">
                  <div class="metric-header" style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)">
                    <el-icon :size="20"><Money /></el-icon>
                    <span>盈利能力</span>
                  </div>
                  <div class="metric-body">
                    <div class="metric-row"><span class="metric-label">ROE</span><span class="metric-value">{{ formatPercent(result?.profitability?.roe) }}</span></div>
                    <div class="metric-row"><span class="metric-label">ROA</span><span class="metric-value">{{ formatPercent(result?.profitability?.roa) }}</span></div>
                    <div class="metric-row"><span class="metric-label">毛利率</span><span class="metric-value">{{ formatPercent(result?.profitability?.gross_margin) }}</span></div>
                    <div class="metric-row"><span class="metric-label">净利率</span><span class="metric-value">{{ formatPercent(result?.profitability?.net_margin) }}</span></div>
                    <div class="metric-rating"><el-tag :type="result?.profitability?.profitability_level === 'excellent' || result?.profitability?.profitability_level === 'good' ? 'success' : result?.profitability?.profitability_level === 'average' ? 'warning' : 'danger'" effect="dark" size="small">{{ profitabilityLabel }}</el-tag></div>
                  </div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="card-glass metric-card">
                  <div class="metric-header" style="background: linear-gradient(135deg, #10b981 0%, #34d399 100%)">
                    <el-icon :size="20"><Lock /></el-icon>
                    <span>偿债能力</span>
                  </div>
                  <div class="metric-body">
                    <div class="metric-row"><span class="metric-label">资产负债率</span><span class="metric-value">{{ formatPercent(result?.solvency?.debt_ratio) }}</span></div>
                    <div class="metric-row"><span class="metric-label">流动比率</span><span class="metric-value">{{ formatNum(result?.solvency?.current_ratio) }}</span></div>
                    <div class="metric-row"><span class="metric-label">速动比率</span><span class="metric-value">{{ formatNum(result?.solvency?.quick_ratio) }}</span></div>
                    <div class="metric-row"><span class="metric-label">利息保障</span><span class="metric-value">{{ formatNum(result?.solvency?.interest_coverage) }}</span></div>
                    <div class="metric-rating"><el-tag :type="result?.solvency?.solvency_level === 'strong' || result?.solvency?.solvency_level === 'good' ? 'success' : result?.solvency?.solvency_level === 'moderate' ? 'warning' : 'danger'" effect="dark" size="small">{{ solvencyLabel }}</el-tag></div>
                  </div>
                </div>
              </el-col>
              <el-col :span="8">
                <div class="card-glass metric-card">
                  <div class="metric-header" style="background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)">
                    <el-icon :size="20"><TrendCharts /></el-icon>
                    <span>成长性</span>
                  </div>
                  <div class="metric-body">
                    <div class="metric-row"><span class="metric-label">营收增长</span><span class="metric-value">{{ formatPercent(result?.growth?.revenue_growth) }}</span></div>
                    <div class="metric-row"><span class="metric-label">利润增长</span><span class="metric-value">{{ formatPercent(result?.growth?.net_income_growth) }}</span></div>
                    <div class="metric-row"><span class="metric-label">营收CAGR</span><span class="metric-value">{{ formatPercent(result?.growth?.revenue_cagr) }}</span></div>
                    <div class="metric-row"><span class="metric-label">利润CAGR</span><span class="metric-value">{{ formatPercent(result?.growth?.net_income_cagr) }}</span></div>
                    <div class="metric-rating"><el-tag :type="result?.growth?.growth_level === 'high_growth' || result?.growth?.growth_level === 'moderate_growth' ? 'success' : result?.growth?.growth_level === 'low_growth' ? 'warning' : 'danger'" effect="dark" size="small">{{ growthLabel }}</el-tag></div>
                  </div>
                </div>
              </el-col>
            </el-row>

            <!-- 技术信号 -->
            <div class="card-glass" style="margin-top: 16px" v-if="result.technical?.signal">
              <div class="card-title">
                <el-icon><TrendCharts /></el-icon>
                <span>技术分析信号</span>
                <el-tag :type="overallSignalTag" effect="dark" style="margin-left: auto">
                  {{ overallSignalLabel }}
                </el-tag>
              </div>
              <div class="signal-bar">
                <div class="bar-bullish" :style="{ width: bullishPercent + '%' }">
                  看多 {{ result.technical.signal.bullish_count }}
                </div>
                <div class="bar-bearish" :style="{ width: bearishPercent + '%' }">
                  看空 {{ result.technical.signal.bearish_count }}
                </div>
              </div>
              <div class="signal-tags">
                <div v-for="(sig, idx) in result.technical.signal.signals" :key="idx" class="signal-tag-item">
                  <el-tag :type="sig.direction === 'bullish' ? 'success' : 'danger'" size="small" effect="plain">
                    {{ sig.direction === 'bullish' ? '看多' : '看空' }}
                  </el-tag>
                  <span>{{ sig.desc }}</span>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </transition>

    <!-- K线图区域 -->
    <transition name="fade">
      <div v-if="chartData.length > 0">
        <div class="card-glass" style="margin-top: 16px">
          <div class="card-title">
            <el-icon><TrendCharts /></el-icon>
            <span>K线图 - {{ searchForm.code }}</span>
            <div class="title-actions">
              <el-button size="small" :type="chartPeriod === 'daily' ? 'primary' : ''" @click="changePeriod('daily')" round>日K</el-button>
              <el-button size="small" :type="chartPeriod === 'weekly' ? 'primary' : ''" @click="changePeriod('weekly')" round>周K</el-button>
            </div>
          </div>
          <div ref="klineChartRef" style="width: 100%; height: 450px"></div>
        </div>

        <el-row :gutter="16" style="margin-top: 16px">
          <el-col :span="12">
            <div class="card-glass">
              <div class="card-title">成交量</div>
              <div ref="volumeChartRef" style="width: 100%; height: 200px"></div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="card-glass">
              <div class="card-title">MACD</div>
              <div ref="macdChartRef" style="width: 100%; height: 200px"></div>
            </div>
          </el-col>
          <el-col :span="6">
            <div class="card-glass">
              <div class="card-title">RSI</div>
              <div ref="rsiChartRef" style="width: 100%; height: 200px"></div>
            </div>
          </el-col>
        </el-row>
      </div>
    </transition>

    <!-- AI智能解读（集成在分析流程中） -->
    <transition name="fade">
      <div v-if="result" class="card-glass" style="margin-top: 16px">
        <div class="card-title">
          <el-icon><MagicStick /></el-icon>
          <span>AI 智能解读</span>
          <el-tag v-if="aiStreaming" type="warning" size="small" effect="dark" style="margin-left: auto">生成中...</el-tag>
          <el-button v-else type="primary" size="small" @click="runAIInterpretation" :loading="aiLoading" style="margin-left: auto" round>
            <el-icon><MagicStick /></el-icon> AI解读分析结果
          </el-button>
        </div>
        <div v-if="aiText" class="ai-interpretation">
          {{ aiText }}<span v-if="aiStreaming" class="cursor-blink">|</span>
        </div>
        <el-empty v-else-if="!aiLoading" description="点击上方按钮，让AI解读当前分析结果" :image-size="40" />
        <div v-if="aiLoading && !aiStreaming" style="text-align:center;padding:20px;color:var(--text-secondary)">
          <el-icon class="is-loading" :size="20"><Loading /></el-icon> 正在连接AI...
        </div>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, nextTick, watch } from "vue"
import { useRoute } from "vue-router"
import { ElMessage } from "element-plus"
import * as echarts from "echarts"
import {
  DataAnalysis, TrendCharts, Warning, Search, Trophy, Lock, Money,
  Histogram, MagicStick, Loading
} from "@element-plus/icons-vue"
import { companyApi, analysisApi, aiApi } from "../api"
import type { ComprehensiveResult, HistoricalPrice } from "../types"

const route = useRoute()
const loading = ref(false)
const loadingChart = ref(false)
const loadingNews = ref(false)
const result = ref<ComprehensiveResult | null>(null)
const newsData = ref<{ total: number; news: any[]; web_results: any[]; macro_news: any[] } | null>(null)
const chartData = ref<HistoricalPrice[]>([])
const chartPeriod = ref("daily")

const klineChartRef = ref<HTMLElement>()
const volumeChartRef = ref<HTMLElement>()
const macdChartRef = ref<HTMLElement>()
const rsiChartRef = ref<HTMLElement>()
const radarChartRef = ref<HTMLElement>()
const zscoreGaugeRef = ref<HTMLElement>()
const gaugeRefs = ref<HTMLElement[]>([])

const searchForm = reactive({
  market: (route.query.market as string) || "A",
  code: (route.query.code as string) || ""
})

// AI解读状态
const aiLoading = ref(false)
const aiStreaming = ref(false)
const aiText = ref("")

const formatNum = (v: number | null | undefined) => {
  if (v === null || v === undefined) return "-"
  return typeof v === "number" ? v.toFixed(2) : v
}
const formatPercent = (v: number | null | undefined) => {
  if (v === null || v === undefined) return "-"
  return (v * 100).toFixed(2) + "%"
}

const getValueClass = (v: number | null, type: string) => {
  if (v === null) return ""
  if (type === "pe") return v < 0 ? "text-danger" : v > 50 ? "text-warning" : ""
  return ""
}

// 评级
const profitabilityLabel = computed(() => {
  const map: Record<string, string> = { excellent: "优秀", good: "良好", average: "一般", poor: "较差", loss: "亏损" }
  return map[result.value?.profitability?.profitability_level] || "-"
})
const solvencyLabel = computed(() => {
  const map: Record<string, string> = { strong: "强劲", good: "良好", moderate: "一般", weak: "较弱" }
  return map[result.value?.solvency?.solvency_level] || "-"
})
const growthLabel = computed(() => {
  const map: Record<string, string> = { high_growth: "高增长", moderate_growth: "中增长", low_growth: "低增长", stagnant: "停滞", declining: "下滑" }
  return map[result.value?.growth?.growth_level] || "-"
})

const analysisSections = computed(() => [
  {
    title: "盈利能力", icon: "Money",
    bg: "linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)",
    tagType: result.value?.profitability?.profitability_level === "excellent" || result.value?.profitability?.profitability_level === "good" ? "success" : result.value?.profitability?.profitability_level === "average" ? "warning" : "danger",
    rating: profitabilityLabel.value,
    metrics: [
      { label: "ROE", value: formatPercent(result.value?.profitability?.roe) },
      { label: "ROA", value: formatPercent(result.value?.profitability?.roa) },
      { label: "毛利率", value: formatPercent(result.value?.profitability?.gross_margin) },
      { label: "净利率", value: formatPercent(result.value?.profitability?.net_margin) }
    ]
  },
  {
    title: "偿债能力", icon: "Lock",
    bg: "linear-gradient(135deg, #10b981 0%, #34d399 100%)",
    tagType: result.value?.solvency?.solvency_level === "strong" || result.value?.solvency?.solvency_level === "good" ? "success" : result.value?.solvency?.solvency_level === "moderate" ? "warning" : "danger",
    rating: solvencyLabel.value,
    metrics: [
      { label: "资产负债率", value: formatPercent(result.value?.solvency?.debt_ratio) },
      { label: "流动比率", value: formatNum(result.value?.solvency?.current_ratio) },
      { label: "速动比率", value: formatNum(result.value?.solvency?.quick_ratio) },
      { label: "利息保障", value: formatNum(result.value?.solvency?.interest_coverage) }
    ]
  },
  {
    title: "成长性", icon: "TrendCharts",
    bg: "linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)",
    tagType: result.value?.growth?.growth_level === "high_growth" || result.value?.growth?.growth_level === "moderate_growth" ? "success" : result.value?.growth?.growth_level === "low_growth" ? "warning" : "danger",
    rating: growthLabel.value,
    metrics: [
      { label: "营收增长", value: formatPercent(result.value?.growth?.revenue_growth) },
      { label: "利润增长", value: formatPercent(result.value?.growth?.net_income_growth) },
      { label: "营收CAGR", value: formatPercent(result.value?.growth?.revenue_cagr) },
      { label: "利润CAGR", value: formatPercent(result.value?.growth?.net_income_cagr) }
    ]
  }
])

const overallSignalTag = computed(() => {
  const o = result.value?.technical?.signal?.overall
  if (o === "bullish") return "success"
  if (o === "bearish") return "danger"
  return "info"
})
const overallSignalLabel = computed(() => {
  const o = result.value?.technical?.signal?.overall
  if (o === "bullish") return "看多"
  if (o === "bearish") return "看空"
  return "中性"
})

const bullishPercent = computed(() => {
  const s = result.value?.technical?.signal
  if (!s) return 50
  const total = s.bullish_count + s.bearish_count
  return total > 0 ? (s.bullish_count / total * 100) : 50
})
const bearishPercent = computed(() => 100 - bullishPercent.value)

const gaugeCharts = computed(() => {
  if (!result.value) return []
  const v = result.value.valuation
  return [
    { label: "PE", value: v.pe ?? 0, max: 100, color: (v.pe ?? 0) > 50 ? "#ef4444" : (v.pe ?? 0) > 20 ? "#f59e0b" : "#10b981" },
    { label: "PB", value: v.pb ?? 0, max: 20, color: (v.pb ?? 0) > 5 ? "#ef4444" : (v.pb ?? 0) > 2 ? "#f59e0b" : "#10b981" },
    { label: "ROE", value: ((v.roe ?? 0) * 100), max: 50, color: ((v.roe ?? 0) * 100) > 15 ? "#10b981" : ((v.roe ?? 0) * 100) > 5 ? "#f59e0b" : "#ef4444" }
  ]
})

const onMarketChange = () => {
  result.value = null
  chartData.value = []
}

// 获取分析所需的完整数据
const fetchStockData = async () => {
  let financialData: Record<string, any> = {}
  let priceData: Record<string, any> = {}
  let prices: number[] = []

  try { const r = await companyApi.getFinancial(searchForm.market, searchForm.code); financialData = r.data } catch {}
  try { const r = await companyApi.getPrice(searchForm.market, searchForm.code); priceData = r.data } catch {}
  try {
    const r = await companyApi.getHistory(searchForm.market, searchForm.code, "daily", 120)
    prices = (r.data.data || []).map((d: HistoricalPrice) => d.close)
  } catch {}

  const estTotalShares = financialData.bvps > 0 ? financialData.total_equity / financialData.bvps : 0
  return {
    financialData,
    priceData,
    prices,
    analysisData: {
      code: searchForm.code,
      price: priceData.price || 0,
      pe_ttm: priceData.pe_ttm || null,
      pb: priceData.pb || null,
      eps: financialData.eps || 0,
      bvps: financialData.bvps || 0,
      market_cap: estTotalShares > 0 ? priceData.price * estTotalShares : 0,
      revenue: financialData.revenue || 0,
      cost_of_goods: financialData.revenue && financialData.gross_margin ? financialData.revenue * (1 - financialData.gross_margin / 100) : 0,
      net_income: financialData.net_income || 0,
      avg_equity: financialData.total_equity || 0,
      avg_total_assets: financialData.total_assets || 0,
      total_liabilities: financialData.total_liabilities || 0,
      total_assets: financialData.total_assets || 0,
      current_assets: financialData.current_assets || 0,
      current_liabilities: financialData.current_liabilities || 0,
      working_capital: (financialData.current_assets || 0) - (financialData.current_liabilities || 0),
      retained_earnings: 0,
      ebit: financialData.net_income || 0,
      operating_cashflow: financialData.operating_cashflow || 0,
      prices
    }
  }
}

// 综合分析
const runAnalysis = async () => {
  if (!searchForm.code.trim()) { ElMessage.warning("请输入股票代码"); return }
  loading.value = true
  try {
    const { analysisData, prices } = await fetchStockData()
    const res = await analysisApi.comprehensive(analysisData)
    result.value = res.data
    ElMessage.success("分析完成")
    if (prices.length > 0) {
      chartData.value = (await companyApi.getHistory(searchForm.market, searchForm.code, "daily", 120)).data.data || []
      await nextTick()
      drawCharts()
    }
    await nextTick()
    drawRadarChart()
    drawZscoreGauge()
    drawValuationGauges()
  } catch (err: any) {
    const msg = err.response?.data?.detail
    if (msg) ElMessage.error(msg)
    else ElMessage.error("分析失败，请确认后端服务已启动")
  } finally { loading.value = false }
}

// 联网深度分析
const runNewsAnalysis = async () => {
  if (!searchForm.code.trim()) { ElMessage.warning("请输入股票代码"); return }
  loadingNews.value = true
  newsData.value = null
  try {
    const infoRes = await aiApi.searchInfo({ code: searchForm.code, name: "", market: searchForm.market, web_search: true })
    newsData.value = infoRes.data

    const { financialData, priceData, prices, analysisData } = await fetchStockData()
    const compRes = await analysisApi.comprehensive(analysisData)
    result.value = compRes.data

    try {
      const aiRes = await aiApi.analyzeWithNews({
        stock_name: priceData.name || searchForm.code,
        stock_code: searchForm.code,
        market: searchForm.market,
        financial_data: financialData,
        analysis_results: compRes.data,
        include_news: true,
        include_web: true
      })
      result.value = { ...result.value!, ai_enhanced: aiRes.data }
      ElMessage.success("联网深度分析完成")
    } catch {
      ElMessage.warning("AI分析暂不可用（需配置API Key），已展示技术分析结果")
    }

    try {
      const histRes = await companyApi.getHistory(searchForm.market, searchForm.code, "daily", 120)
      chartData.value = histRes.data.data || []
    } catch {}
    if (chartData.value.length > 0) { await nextTick(); drawCharts() }
    await nextTick()
    drawRadarChart()
    drawZscoreGauge()
    drawValuationGauges()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || "联网分析失败")
  } finally { loadingNews.value = false }
}

const loadChartData = async () => {
  if (!searchForm.code.trim()) {
    ElMessage.warning("请输入股票代码")
    return
  }
  loadingChart.value = true
  try {
    const res = await companyApi.getHistory(searchForm.market, searchForm.code, chartPeriod.value, 120)
    chartData.value = res.data.data || []
    if (chartData.value.length === 0) {
      ElMessage.warning("未获取到历史数据")
      return
    }
    await nextTick()
    drawCharts()
    ElMessage.success("K线图加载完成")
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || "加载失败")
  } finally {
    loadingChart.value = false
  }
}

const changePeriod = async (p: string) => {
  chartPeriod.value = p
  await loadChartData()
}

// 雷达图
const drawRadarChart = () => {
  if (!radarChartRef.value || !result.value) return
  echarts.dispose(radarChartRef.value)
  const chart = echarts.init(radarChartRef.value)
  const v = result.value.valuation

  const peScore = Math.max(0, 100 - (v.pe ?? 0))
  const pbScore = Math.max(0, 100 - (v.pb ?? 0) * 10)
  const roeScore = Math.min(100, ((v.roe ?? 0) * 100) * 5)
  const marginScore = Math.min(100, ((v.gross_margin ?? 0) * 100) * 2)
  const debtScore = Math.max(0, 100 - ((v.debt_ratio ?? 0) * 100))
  const riskScore = 100 - (v.risk_score ?? 0)

  chart.setOption({
    tooltip: { backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
    radar: {
      indicator: [
        { name: "估值\n(PE)", max: 100 },
        { name: "估值\n(PB)", max: 100 },
        { name: "盈利\n(ROE)", max: 100 },
        { name: "毛利", max: 100 },
        { name: "偿债", max: 100 },
        { name: "安全", max: 100 }
      ],
      shape: "polygon",
      splitNumber: 4,
      axisName: { color: "#64748b", fontSize: 11 },
      splitLine: { lineStyle: { color: "#e2e8f0" } },
      splitArea: { areaStyle: { color: ["rgba(99,102,241,0.02)", "rgba(99,102,241,0.05)"] } },
      axisLine: { lineStyle: { color: "#e2e8f0" } }
    },
    series: [{
      type: "radar",
      data: [{
        value: [peScore, pbScore, roeScore, marginScore, debtScore, riskScore],
        name: "综合评分",
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(99,102,241,0.4)" },
            { offset: 1, color: "rgba(99,102,241,0.1)" }
          ])
        },
        lineStyle: { color: "#6366f1", width: 2 },
        itemStyle: { color: "#6366f1" }
      }]
    }]
  })
  window.addEventListener("resize", () => chart.resize())
}

// Z-Score仪表盘
const drawZscoreGauge = () => {
  if (!zscoreGaugeRef.value || !result.value?.z_score) return
  echarts.dispose(zscoreGaugeRef.value)
  const chart = echarts.init(zscoreGaugeRef.value)
  const z = result.value.z_score.z_score ?? 0
  const zone = result.value.z_score.zone

  chart.setOption({
    series: [{
      type: "gauge",
      min: 0, max: 5,
      splitNumber: 5,
      radius: "90%",
      axisLine: {
        lineStyle: {
          width: 20,
          color: [
            [0.36, "#ef4444"],
            [0.598, "#f59e0b"],
            [1, "#10b981"]
          ]
        }
      },
      pointer: { itemStyle: { color: "auto" }, width: 4, length: "60%" },
      axisTick: { distance: -20, length: 6, lineStyle: { color: "#fff", width: 1 } },
      splitLine: { distance: -24, length: 16, lineStyle: { color: "#fff", width: 2 } },
      axisLabel: { color: "#64748b", distance: 28, fontSize: 10 },
      detail: {
        valueAnimation: true,
        formatter: "{value}",
        color: zone === "safe" ? "#10b981" : zone === "danger" ? "#ef4444" : "#f59e0b",
        fontSize: 28,
        fontWeight: "bold",
        offsetCenter: [0, "70%"]
      },
      title: {
        offsetCenter: [0, "90%"],
        fontSize: 13,
        color: "#64748b"
      },
      data: [{ value: z, name: "Altman Z-Score" }]
    }]
  })
  window.addEventListener("resize", () => chart.resize())
}

// 估值仪表盘
const drawValuationGauges = () => {
  if (!result.value) return
  gaugeRefs.value.forEach((el, idx) => {
    if (!el) return
    const gauge = gaugeCharts.value[idx]
    if (!gauge) return
    echarts.dispose(el)
    const chart = echarts.init(el)
    chart.setOption({
      series: [{
        type: "gauge",
        min: 0, max: gauge.max,
        radius: "85%",
        progress: { show: true, width: 10, itemStyle: { color: gauge.color } },
        axisLine: { lineStyle: { width: 10, color: [[1, "#e5e7eb"]] } },
        axisTick: { show: false },
        splitLine: { show: false },
        axisLabel: { show: false },
        pointer: { show: false },
        detail: {
          valueAnimation: true,
          formatter: gauge.label === "ROE" ? "{value}%" : "{value}",
          fontSize: 18,
          fontWeight: "bold",
          color: gauge.color,
          offsetCenter: [0, "30%"]
        },
        title: {
          offsetCenter: [0, "65%"],
          fontSize: 12,
          color: "#64748b"
        },
        data: [{ value: Number(gauge.value.toFixed(2)), name: gauge.label }]
      }]
    })
    window.addEventListener("resize", () => chart.resize())
  })
}

// K线图等
const drawCharts = () => {
  if (chartData.value.length === 0) return
  const dates = chartData.value.map(d => d.date)
  const ohlc = chartData.value.map(d => [d.open, d.close, d.low, d.high])
  const volumes = chartData.value.map(d => d.volume)
  const closes = chartData.value.map(d => d.close)

  // 计算MA
  const calcMA = (data: number[], n: number) => {
    const result: (number | null)[] = []
    for (let i = 0; i < data.length; i++) {
      if (i < n - 1) { result.push(null); continue }
      let sum = 0
      for (let j = 0; j < n; j++) sum += data[i - j]
      result.push(sum / n)
    }
    return result
  }
  const ma5 = calcMA(closes, 5)
  const ma10 = calcMA(closes, 10)
  const ma20 = calcMA(closes, 20)

  // K线图
  if (klineChartRef.value) {
    echarts.dispose(klineChartRef.value)
    const chart = echarts.init(klineChartRef.value)
    chart.setOption({
      tooltip: {
        trigger: "axis", axisPointer: { type: "cross" },
        backgroundColor: "rgba(30,41,59,0.95)", borderColor: "transparent",
        textStyle: { color: "#fff", fontSize: 12 },
        formatter: (params: any) => {
          const d = params[0]
          if (!d) return ""
          const data = d.data
          return `<strong>${d.axisValue}</strong><br/>开: ${data[1]}<br/>收: ${data[2]}<br/>低: ${data[3]}<br/>高: ${data[4]}`
        }
      },
      legend: { data: ["K线", "MA5", "MA10", "MA20"], top: 5, textStyle: { fontSize: 11 } },
      grid: { top: 40, right: 20, bottom: 40, left: 60 },
      xAxis: { type: "category", data: dates, axisLabel: { fontSize: 10, color: "#94a3b8" }, axisLine: { lineStyle: { color: "#e2e8f0" } } },
      yAxis: { type: "value", scale: true, axisLabel: { fontSize: 10, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      dataZoom: [
        { type: "inside", start: 50, end: 100 },
        { type: "slider", start: 50, end: 100, height: 20, bottom: 5, borderColor: "#e2e8f0", fillerColor: "rgba(99,102,241,0.15)" }
      ],
      series: [
        {
          name: "K线", type: "candlestick", data: ohlc,
          itemStyle: { color: "#ef5350", color0: "#26a69a", borderColor: "#ef5350", borderColor0: "#26a69a" }
        },
        { name: "MA5", type: "line", data: ma5, smooth: true, showSymbol: false, lineStyle: { width: 1, color: "#f59e0b" } },
        { name: "MA10", type: "line", data: ma10, smooth: true, showSymbol: false, lineStyle: { width: 1, color: "#6366f1" } },
        { name: "MA20", type: "line", data: ma20, smooth: true, showSymbol: false, lineStyle: { width: 1, color: "#10b981" } }
      ]
    })
    window.addEventListener("resize", () => chart.resize())
  }

  // 成交量
  if (volumeChartRef.value) {
    echarts.dispose(volumeChartRef.value)
    const chart = echarts.init(volumeChartRef.value)
    chart.setOption({
      tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
      grid: { top: 10, right: 20, bottom: 30, left: 60 },
      xAxis: { type: "category", data: dates, axisLabel: { fontSize: 10, color: "#94a3b8" } },
      yAxis: { type: "value", axisLabel: { fontSize: 10, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      dataZoom: [{ type: "inside", start: 50, end: 100 }],
      series: [{
        type: "bar", data: volumes,
        itemStyle: {
          color: (params: any) => {
            const idx = params.dataIndex
            return ohlc[idx] && ohlc[idx][1] >= ohlc[idx][0] ? "rgba(239,83,80,0.7)" : "rgba(38,166,154,0.7)"
          },
          borderRadius: [2, 2, 0, 0]
        }
      }]
    })
    window.addEventListener("resize", () => chart.resize())
  }

  // MACD
  if (macdChartRef.value && result.value?.technical?.macd) {
    const macd = result.value.technical.macd
    echarts.dispose(macdChartRef.value)
    const chart = echarts.init(macdChartRef.value)
    const macdDates = dates.slice(-macd.macd.length)
    chart.setOption({
      tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
      grid: { top: 10, right: 10, bottom: 30, left: 40 },
      xAxis: { type: "category", data: macdDates, axisLabel: { fontSize: 9, color: "#94a3b8" } },
      yAxis: { type: "value", scale: true, axisLabel: { fontSize: 9, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      series: [
        { name: "MACD", type: "line", data: macd.macd, lineStyle: { width: 1, color: "#6366f1" }, showSymbol: false },
        { name: "Signal", type: "line", data: macd.signal, lineStyle: { width: 1, color: "#f59e0b" }, showSymbol: false },
        { name: "Histogram", type: "bar", data: macd.histogram, itemStyle: { color: (p: any) => p.data >= 0 ? "rgba(239,83,80,0.7)" : "rgba(38,166,154,0.7)", borderRadius: [1, 1, 0, 0] } }
      ]
    })
    window.addEventListener("resize", () => chart.resize())
  }

  // RSI
  if (rsiChartRef.value && result.value?.technical?.rsi) {
    const rsi = result.value.technical.rsi
    echarts.dispose(rsiChartRef.value)
    const chart = echarts.init(rsiChartRef.value)
    const rsiDates = dates.slice(-rsi.length)
    chart.setOption({
      tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
      grid: { top: 10, right: 10, bottom: 30, left: 40 },
      xAxis: { type: "category", data: rsiDates, axisLabel: { fontSize: 9, color: "#94a3b8" } },
      yAxis: { type: "value", min: 0, max: 100, axisLabel: { fontSize: 9, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      visualMap: {
        show: false, pieces: [
          { lte: 30, color: "#10b981" },
          { gt: 30, lte: 70, color: "#94a3b8" },
          { gt: 70, color: "#ef4444" }
        ]
      },
      series: [{
        type: "line", data: rsi, lineStyle: { width: 2 }, showSymbol: false,
        markLine: {
          silent: true,
          data: [
            { yAxis: 70, lineStyle: { color: "#ef4444", type: "dashed" } },
            { yAxis: 30, lineStyle: { color: "#10b981", type: "dashed" } }
          ]
        }
      }]
    })
    window.addEventListener("resize", () => chart.resize())
  }
}

// AI智能解读 - 流式
const runAIInterpretation = async () => {
  if (!result.value) return
  aiLoading.value = true
  aiText.value = ""

  const prompt = `请用中文简要解读以下股票分析结果，给出投资建议和风险提示（200字以内，直接说结论不要JSON格式）：

股票代码：${searchForm.code}，市场：${searchForm.market}
估值：PE=${result.value.valuation?.pe?.toFixed(1)}，PB=${result.value.valuation?.pb?.toFixed(1)}，风险评分=${result.value.valuation?.risk_score?.toFixed(0)}
盈利：ROE=${(result.value.profitability?.roe * 100)?.toFixed(1)}%，评级=${result.value.profitability?.profitability_level}
偿债：资产负债率=${(result.value.solvency?.debt_ratio * 100)?.toFixed(1)}%，评级=${result.value.solvency?.solvency_level}
成长：营收增长=${(result.value.growth?.revenue_growth * 100)?.toFixed(1)}%，评级=${result.value.growth?.growth_level}
Z-Score：${result.value.z_score?.z_score?.toFixed(2)}（${result.value.z_score?.zone}）
技术信号：${result.value.technical?.signal?.overall || '无'}`

  try {
    const res = await fetch("/api/ai/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: prompt, history: [] })
    })

    const reader = res.body?.getReader()
    if (!reader) throw new Error("No stream")

    aiLoading.value = false
    aiStreaming.value = true

    const decoder = new TextDecoder()
    let buffer = ""
    const chunks: string[] = []

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split("\n")
      buffer = lines.pop() || ""
      for (const line of lines) {
        if (line.startsWith("data:")) {
          const chunk = line.slice(5).trim()
          if (chunk && chunk !== "[DONE]") {
            chunks.push(chunk)
            aiText.value = chunks.join("")
          }
        }
      }
    }
  } catch {
    aiText.value = "AI解读暂时不可用，请确认已配置API密钥。"
  } finally {
    aiStreaming.value = false
    aiLoading.value = false
  }
}

onMounted(() => {
  if (searchForm.code) runAnalysis()
})
</script>

<style scoped>
.analysis-page { padding: 0; }

.card-glass {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.3s ease;
}
.card-glass:hover { box-shadow: var(--shadow-md); }
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}
.card-title .el-icon { color: var(--primary); }
.title-actions { margin-left: auto; }

.result-section {}

/* 预警列表 */
.alert-list-an { max-height: 200px; overflow-y: auto; }
.alert-item-an {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-color);
}
.alert-item-an:last-child { border-bottom: none; }
.alert-dot {
  width: 8px; height: 8px; border-radius: 50%; margin-top: 6px; flex-shrink: 0;
}
.dot-danger { background: #ef4444; box-shadow: 0 0 8px rgba(239,68,68,0.4); }
.dot-warning { background: #f59e0b; box-shadow: 0 0 8px rgba(245,158,11,0.4); }
.alert-msg-an { font-size: 13px; color: var(--text-secondary); margin-left: 8px; }

/* Z-Score */
.zscore-desc { text-align: center; margin-top: 8px; }
.zscore-legend {
  display: flex;
  justify-content: center;
  gap: 16px;
  font-size: 11px;
}
.legend-safe { color: #10b981; }
.legend-gray { color: #f59e0b; }
.legend-danger { color: #ef4444; }

/* 指标卡片 */
.metric-card { padding: 0; overflow: hidden; }
.metric-header {
  padding: 12px 16px;
  color: #fff;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
}
.metric-body { padding: 12px 16px; }
.metric-row {
  display: flex;
  justify-content: space-between;
  padding: 6px 0;
  border-bottom: 1px solid var(--border-color);
}
.metric-row:last-child { border-bottom: none; }
.metric-label { font-size: 12px; color: var(--text-secondary); }
.metric-value { font-size: 13px; font-weight: 600; color: var(--text-primary); }
.metric-rating { text-align: center; margin-top: 10px; }

/* 信号条 */
.signal-bar {
  display: flex;
  height: 32px;
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 12px;
}
.bar-bullish {
  background: linear-gradient(90deg, #10b981, #34d399);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  transition: width 0.5s ease;
}
.bar-bearish {
  background: linear-gradient(90deg, #ef4444, #f87171);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  transition: width 0.5s ease;
}
.signal-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.signal-tag-item {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: var(--text-secondary);
}

/* 联网新闻 */
.news-section { margin-top: 8px; }
.news-section-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 8px;
  padding-bottom: 4px;
  border-bottom: 1px solid var(--border-color);
}
.news-item {
  padding: 5px 0;
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 13px;
  line-height: 1.5;
}
.news-date {
  font-size: 11px;
  color: var(--text-muted);
  white-space: nowrap;
  font-family: "SF Mono", "Consolas", monospace;
  flex-shrink: 0;
}
.news-link {
  color: var(--primary);
  text-decoration: none;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.news-link:hover { color: var(--accent); text-decoration: underline; }
.news-desc {
  font-size: 11px;
  color: var(--text-muted);
  display: block;
  margin-top: 2px;
}

.text-danger { color: #ef4444; }
.text-warning { color: #f59e0b; }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }

/* AI解读 */
.ai-interpretation {
  padding: 16px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 12px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--text-primary);
  border-left: 3px solid var(--primary);
  min-height: 60px;
}
.cursor-blink {
  animation: blink 1s infinite;
  color: var(--primary);
  font-weight: bold;
}
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
</style>
