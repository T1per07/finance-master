<template>
  <div class="dashboard">
    <!-- 顶部统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <div class="stat-card" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%)">
          <div class="stat-icon"><el-icon :size="28"><TrendCharts /></el-icon></div>
          <div class="stat-info">
            <div class="stat-value">{{ watchedCount }}</div>
            <div class="stat-label">监控股票</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%)">
          <div class="stat-icon"><el-icon :size="28"><Bell /></el-icon></div>
          <div class="stat-info">
            <div class="stat-value">{{ alertCountToday }}</div>
            <div class="stat-label">今日预警</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)">
          <div class="stat-icon"><el-icon :size="28"><TrendCharts /></el-icon></div>
          <div class="stat-info">
            <div class="stat-value">{{ ruleCount }}</div>
            <div class="stat-label">预警规则</div>
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card" style="background: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)">
          <div class="stat-icon"><el-icon :size="28"><DataAnalysis /></el-icon></div>
          <div class="stat-info">
            <div class="stat-value">实时</div>
            <div class="stat-label">AI分析引擎</div>
          </div>
        </div>
      </el-col>
    </el-row>

    <!-- 中间区域：快速查询 + 市场概览 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <!-- 快速股票查询 -->
      <el-col :span="16">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Search /></el-icon>
            <span>快速股票查询</span>
          </div>
          <el-form :inline="true" class="search-form">
            <el-form-item label="市场">
              <el-select v-model="searchForm.market" style="width: 120px">
                <el-option label="A股" value="A" />
                <el-option label="美股" value="US" />
                <el-option label="港股" value="HK" />
              </el-select>
            </el-form-item>
            <el-form-item label="代码">
              <el-input
                v-model="searchForm.code"
                placeholder="如: 600519 / AAPL"
                style="width: 200px"
                @keyup.enter="searchStock"
              >
                <template #prefix><el-icon><Search /></el-icon></template>
              </el-input>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="loading" @click="searchStock" round>
                <el-icon><Search /></el-icon> 查询
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 股票信息展示 -->
          <transition name="fade">
            <div v-if="stockInfo" class="stock-info">
              <div class="stock-header">
                <div class="stock-name">
                  <span class="name">{{ stockInfo.name }}</span>
                  <el-tag size="small" effect="plain">{{ stockInfo.code }}</el-tag>
                  <el-tag size="small" type="info">{{ marketName(stockInfo.market) }}</el-tag>
                </div>
                <div v-if="stockPrice" class="stock-price-main">
                  <span :class="stockPrice.change >= 0 ? 'price-up' : 'price-down'">
                    {{ stockPrice.price?.toFixed(2) }}
                  </span>
                  <el-tag :type="stockPrice.change >= 0 ? 'danger' : 'success'" effect="dark" size="small">
                    {{ stockPrice.change >= 0 ? '+' : '' }}{{ stockPrice.change?.toFixed(2) }}%
                  </el-tag>
                </div>
              </div>
              <el-row :gutter="12" class="stock-metrics">
                <el-col :span="4" v-for="(m, i) in stockMetrics" :key="i">
                  <div class="metric-item">
                    <div class="metric-label">{{ m.label }}</div>
                    <div class="metric-value">{{ m.value }}</div>
                  </div>
                </el-col>
              </el-row>
              <div class="action-buttons">
                <el-button type="primary" @click="goToAnalysis" round>
                  <el-icon><DataAnalysis /></el-icon> 详细分析
                </el-button>
                <el-button @click="checkStockAlerts" round>
                  <el-icon><Warning /></el-icon> 风险检查
                </el-button>
                <el-button type="success" @click="goToQuant" round>
                  <el-icon><Cpu /></el-icon> 量化回测
                </el-button>
              </div>
            </div>
          </transition>

          <!-- 股票趋势迷你图 -->
          <div v-if="miniChartData.length > 0" ref="miniChartRef" style="width: 100%; height: 200px; margin-top: 16px"></div>
        </div>
      </el-col>

      <!-- 右侧：预警概览 + 市场状态 -->
      <el-col :span="8">
        <!-- 预警概览 -->
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Bell /></el-icon>
            <span>预警概览</span>
            <el-tag v-if="recentAlerts.length" type="danger" size="small" effect="dark" style="margin-left: auto">
              {{ recentAlerts.length }}
            </el-tag>
          </div>
          <div v-if="recentAlerts.length > 0" class="alert-list">
            <div v-for="(alert, idx) in recentAlerts" :key="idx" class="alert-item">
              <div class="alert-dot" :class="alert.level === 'danger' ? 'dot-danger' : 'dot-warning'"></div>
              <div class="alert-content">
                <span class="alert-msg">{{ alert.message }}</span>
                <span class="alert-time">{{ alert.time ? new Date(alert.time).toLocaleString() : '' }}</span>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无预警" :image-size="60" />
        </div>

        <!-- 预警分布图 -->
        <div class="card-glass" style="margin-top: 16px">
          <div class="card-title">
            <el-icon><PieChart /></el-icon>
            <span>预警分布</span>
          </div>
          <div ref="alertPieRef" style="width: 100%; height: 200px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 下方区域：市场趋势图 + 功能介绍 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <!-- 市场趋势图 -->
      <el-col :span="16">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><TrendCharts /></el-icon>
            <span>市场行情概览</span>
            <div class="title-actions">
              <el-radio-group v-model="marketPeriod" size="small" @change="loadMarketData">
                <el-radio-button value="daily">日K</el-radio-button>
                <el-radio-button value="weekly">周K</el-radio-button>
              </el-radio-group>
            </div>
          </div>
          <div ref="marketChartRef" style="width: 100%; height: 350px"></div>
        </div>
      </el-col>

      <!-- 功能介绍 -->
      <el-col :span="8">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Grid /></el-icon>
            <span>核心功能</span>
          </div>
          <div class="feature-grid">
            <div class="feature-card" style="background: linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)">
              <el-icon :size="24"><Money /></el-icon>
              <div class="feature-name">估值分析</div>
              <div class="feature-desc">PE/PB/PS/DCF</div>
            </div>
            <div class="feature-card" style="background: linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%)">
              <el-icon :size="24"><TrendCharts /></el-icon>
              <div class="feature-name">技术指标</div>
              <div class="feature-desc">MA/MACD/RSI/KDJ</div>
            </div>
            <div class="feature-card" style="background: linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%)">
              <el-icon :size="24"><Warning /></el-icon>
              <div class="feature-name">风险预警</div>
              <div class="feature-desc">智能检测异常</div>
            </div>
            <div class="feature-card" style="background: linear-gradient(135deg, #a1c4fd 0%, #c2e9fb 100%)">
              <el-icon :size="24"><Histogram /></el-icon>
              <div class="feature-name">专业图表</div>
              <div class="feature-desc">K线/趋势/分布</div>
            </div>
            <div class="feature-card" style="background: linear-gradient(135deg, #d4fc79 0%, #96e6a1 100%)">
              <el-icon :size="24"><DataAnalysis /></el-icon>
              <div class="feature-name">杜邦分析</div>
              <div class="feature-desc">ROE分解</div>
            </div>
            <div class="feature-card" style="background: linear-gradient(135deg, #fbc2eb 0%, #a6c1ee 100%)">
              <el-icon :size="24"><Lock /></el-icon>
              <div class="feature-name">破产预测</div>
              <div class="feature-desc">Altman Z-Score</div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, nextTick } from "vue"
import { useRouter } from "vue-router"
import { ElMessage } from "element-plus"
import * as echarts from "echarts"
import {
  DataAnalysis, TrendCharts, Warning, Histogram, Bell, Search,
  Odometer, PieChart, Grid, Money, Trophy, Lock, Cpu
} from "@element-plus/icons-vue"
import { companyApi, alertApi } from "../api"
import type { StockPrice, AlertItem } from "../types"

const router = useRouter()
const loading = ref(false)
const stockInfo = ref<any>(null)
const stockPrice = ref<StockPrice | null>(null)
const recentAlerts = ref<AlertItem[]>([])
const miniChartData = ref<any[]>([])
const marketPeriod = ref("daily")
const watchedCount = ref(0)
const alertCountToday = ref(0)

const miniChartRef = ref<HTMLElement>()
const alertPieRef = ref<HTMLElement>()
const marketChartRef = ref<HTMLElement>()

const searchForm = reactive({ market: "A", code: "" })

const statCards = computed(() => [
  { label: "支持市场", value: "3", icon: "TrendCharts", bg: "linear-gradient(135deg, #667eea 0%, #764ba2 100%)", trend: null },
  { label: "分析指标", value: "50+", icon: "DataAnalysis", bg: "linear-gradient(135deg, #f093fb 0%, #f5576c 100%)", trend: null },
  { label: "预警规则", value: String(ruleCount.value), icon: "Warning", bg: "linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)", trend: null },
  { label: "风险模型", value: "Z-Score", icon: "Lock", bg: "linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)", trend: null }
])

const ruleCount = ref(0)

const stockMetrics = computed(() => {
  if (!stockPrice.value) return []
  return [
    { label: "开盘", value: stockPrice.value.open?.toFixed(2) || "-" },
    { label: "最高", value: stockPrice.value.high?.toFixed(2) || "-" },
    { label: "最低", value: stockPrice.value.low?.toFixed(2) || "-" },
    { label: "昨收", value: stockPrice.value.prev_close?.toFixed(2) || "-" },
    { label: "成交量", value: formatVolume(stockPrice.value.volume) },
    { label: "行业", value: stockInfo.value?.industry || "-" }
  ]
})

const features = [
  { name: "估值分析", desc: "PE/PB/PS/DCF", icon: "Money", bg: "linear-gradient(135deg, #a18cd1 0%, #fbc2eb 100%)" },
  { name: "技术指标", desc: "MA/MACD/RSI/KDJ", icon: "TrendCharts", bg: "linear-gradient(135deg, #ffecd2 0%, #fcb69f 100%)" },
  { name: "风险预警", desc: "智能检测异常", icon: "Warning", bg: "linear-gradient(135deg, #ff9a9e 0%, #fecfef 100%)" },
  { name: "专业图表", desc: "K线/趋势/分布", icon: "Histogram", bg: "linear-gradient(135deg, #a1c4fd 0%, #c2e9fb 100%)" },
  { name: "杜邦分析", desc: "ROE分解", icon: "DataAnalysis", bg: "linear-gradient(135deg, #d4fc79 0%, #96e6a1 100%)" },
  { name: "破产预测", desc: "Altman Z-Score", icon: "Lock", bg: "linear-gradient(135deg, #fbc2eb 0%, #a6c1ee 100%)" }
]

const marketName = (m: string) => {
  const map: Record<string, string> = { A: "A股", US: "美股", HK: "港股" }
  return map[m] || m
}

const formatVolume = (v: number) => {
  if (!v) return "-"
  if (v >= 1e8) return (v / 1e8).toFixed(2) + "亿"
  if (v >= 1e4) return (v / 1e4).toFixed(2) + "万"
  return v.toString()
}

const searchStock = async () => {
  if (!searchForm.code.trim()) {
    ElMessage.warning("请输入股票代码")
    return
  }
  loading.value = true
  try {
    const [infoRes, priceRes] = await Promise.all([
      companyApi.getCompany(searchForm.market, searchForm.code),
      companyApi.getPrice(searchForm.market, searchForm.code)
    ])
    stockInfo.value = infoRes.data
    stockPrice.value = priceRes.data
    ElMessage.success("查询成功")
    // 加载迷你趋势图
    await loadMiniChart()
  } catch (err: any) {
    ElMessage.error(err.response?.data?.detail || "查询失败")
    stockInfo.value = null
    stockPrice.value = null
  } finally {
    loading.value = false
  }
}

const loadMiniChart = async () => {
  try {
    const res = await companyApi.getHistory(searchForm.market, searchForm.code, "daily", 60)
    miniChartData.value = res.data.data || []
    await nextTick()
    drawMiniChart()
  } catch { /* 静默 */ }
}

const drawMiniChart = () => {
  if (!miniChartRef.value || miniChartData.value.length === 0) return
  echarts.dispose(miniChartRef.value)
  const chart = echarts.init(miniChartRef.value)
  const dates = miniChartData.value.map((d: any) => d.date)
  const closes = miniChartData.value.map((d: any) => d.close)
  const volumes = miniChartData.value.map((d: any) => d.volume)

  chart.setOption({
    tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff", fontSize: 12 } },
    grid: { top: 20, right: 20, bottom: 30, left: 50 },
    xAxis: { type: "category", data: dates, axisLabel: { fontSize: 10, color: "#94a3b8" }, axisLine: { lineStyle: { color: "#e2e8f0" } } },
    yAxis: [
      { type: "value", scale: true, axisLabel: { fontSize: 10, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      { type: "value", scale: true, axisLabel: { show: false }, splitLine: { show: false } }
    ],
    series: [
      {
        type: "line", data: closes, smooth: true, showSymbol: false,
        lineStyle: { width: 2, color: new echarts.graphic.LinearGradient(0, 0, 1, 0, [
          { offset: 0, color: "#6366f1" }, { offset: 1, color: "#8b5cf6" }
        ])},
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(99,102,241,0.3)" }, { offset: 1, color: "rgba(99,102,241,0)" }
          ])
        }
      },
      {
        type: "bar", data: volumes, yAxisIndex: 1,
        itemStyle: { color: "rgba(99,102,241,0.15)", borderRadius: [2, 2, 0, 0] }
      }
    ]
  })
  window.addEventListener("resize", () => chart.resize())
}

const drawAlertPie = async () => {
  if (!alertPieRef.value) return
  echarts.dispose(alertPieRef.value)
  const chart = echarts.init(alertPieRef.value)

  // 尝试从真实预警历史统计
  let pieData: { value: number; name: string; itemStyle: { color: string } }[] = []
  try {
    const statsRes = await alertApi.getStats()
    const byLevel = statsRes.data.by_level || {}
    const total = statsRes.data.total || 0
    if (total > 0) {
      pieData = [
        { value: byLevel.danger || 0, name: "危险", itemStyle: { color: "#ef4444" } },
        { value: byLevel.warning || 0, name: "警告", itemStyle: { color: "#f59e0b" } },
        { value: byLevel.info || 0, name: "提示", itemStyle: { color: "#6366f1" } },
        { value: Math.max(0, 10 - total), name: "正常", itemStyle: { color: "#10b981" } }
      ]
    }
  } catch {}

  if (pieData.length === 0) {
    pieData = [
      { value: 0, name: "暂无数据", itemStyle: { color: "#94a3b8" } }
    ]
  }

  chart.setOption({
    tooltip: { trigger: "item", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
    legend: { bottom: 0, textStyle: { fontSize: 11, color: "#64748b" } },
    series: [{
      type: "pie", radius: ["45%", "70%"], center: ["50%", "45%"],
      avoidLabelOverlap: false, itemStyle: { borderRadius: 8, borderColor: "#fff", borderWidth: 2 },
      label: { show: false }, emphasis: { label: { show: true, fontSize: 14, fontWeight: "bold" } },
      data: pieData
    }]
  })
  window.addEventListener("resize", () => chart.resize())
}

const loadMarketData = async () => {
  if (!marketChartRef.value) return
  echarts.dispose(marketChartRef.value)
  const chart = echarts.init(marketChartRef.value)

  // 尝试获取真实指数数据
  let indices: any[] = []
  try {
    const res = await companyApi.getIndices()
    indices = res.data.indices || []
  } catch {}

  if (indices.length > 0) {
    // 使用真实数据展示当前指数
    const names = indices.map((i: any) => i.name)
    const prices = indices.map((i: any) => i.price || 0)
    const changes = indices.map((i: any) => i.change || 0)

    chart.setOption({
      tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.95)", borderColor: "transparent", textStyle: { color: "#fff", fontSize: 12 } },
      grid: { top: 30, right: 20, bottom: 30, left: 20 },
      xAxis: { type: "category", data: names, axisLabel: { fontSize: 12, color: "#64748b" }, axisLine: { lineStyle: { color: "#e2e8f0" } } },
      yAxis: { type: "value", axisLabel: { fontSize: 10, color: "#94a3b8" }, splitLine: { lineStyle: { color: "#f1f5f9" } } },
      series: [{
        type: "bar", data: prices.map((p: number, i: number) => ({
          value: p,
          itemStyle: { color: changes[i] >= 0 ? "#ef4444" : "#10b981", borderRadius: [6, 6, 0, 0] }
        })),
        label: { show: true, position: "top", fontSize: 12, fontWeight: "bold", color: "#1e293b" }
      }]
    })
  } else {
    // 无真实数据时显示提示信息
    chart.setOption({
      title: { text: "暂无市场数据", subtext: "请检查网络连接和后端服务", left: "center", top: "center", textStyle: { color: "#94a3b8", fontSize: 14 }, subtextStyle: { color: "#c0c4cc", fontSize: 12 } }
    })
  }
  window.addEventListener("resize", () => chart.resize())
}

const goToAnalysis = () => {
  if (stockInfo.value) {
    router.push({ path: "/analysis", query: { market: searchForm.market, code: searchForm.code } })
  }
}

const goToQuant = () => {
  router.push({ path: "/quant", query: { code: searchForm.code } })
}

const checkStockAlerts = async () => {
  if (!stockPrice.value) return
  try {
    const pe = stockPrice.value.pe ?? stockInfo.value?.pe ?? 0
    const debtRatio = stockInfo.value?.debt_ratio ?? stockInfo.value?.liabilities_ratio ?? 0
    const currentRatio = stockInfo.value?.current_ratio ?? 2
    const res = await alertApi.check({ pe, debt_ratio: debtRatio, current_ratio: currentRatio })
    if (res.data.count > 0) {
      recentAlerts.value = res.data.alerts
      ElMessage.warning(`发现 ${res.data.count} 条预警`)
    } else {
      ElMessage.success("未发现风险预警")
    }
  } catch { ElMessage.error("预警检查失败") }
}

onMounted(async () => {
  try {
    const rulesRes = await alertApi.getRules()
    ruleCount.value = rulesRes.data.rules?.length || 0
  } catch { ElMessage.error("加载预警规则失败") }
  try {
    const histRes = await alertApi.getHistory()
    recentAlerts.value = (histRes.data.history || []).slice(0, 5)
  } catch { ElMessage.error("加载预警历史失败") }
  try {
    const statsRes = await alertApi.getStats()
    alertCountToday.value = statsRes.data.total || 0
  } catch { /* 统计加载失败 */ }
  try {
    const { schedulerApi } = await import("../api")
    const wRes = await schedulerApi.getWatched()
    watchedCount.value = (wRes.data || []).length
  } catch { /* 监控列表加载失败 */ }

  await nextTick()
  drawAlertPie()
  loadMarketData()
})
</script>

<style scoped>
.dashboard { padding: 0; }

/* 统计卡片 */
.stat-card {
  border-radius: 16px;
  padding: 20px;
  display: flex;
  align-items: center;
  gap: 16px;
  color: #fff;
  position: relative;
  overflow: hidden;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}
.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0,0,0,0.15);
}
.stat-card::after {
  content: "";
  position: absolute;
  top: -50%;
  right: -30%;
  width: 120px;
  height: 120px;
  background: rgba(255,255,255,0.1);
  border-radius: 50%;
}
.stat-icon {
  width: 48px;
  height: 48px;
  background: rgba(255,255,255,0.2);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.stat-value {
  font-size: 28px;
  font-weight: 700;
  line-height: 1.2;
}
.stat-label {
  font-size: 13px;
  opacity: 0.85;
  margin-top: 2px;
}
.stat-trend {
  margin-left: auto;
  font-size: 14px;
  font-weight: 600;
}
.trend-up { color: #86efac; }
.trend-down { color: #fca5a5; }

/* 玻璃卡片 */
.card-glass {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 20px;
  box-shadow: var(--shadow-sm);
  transition: box-shadow 0.3s ease;
}
.card-glass:hover {
  box-shadow: var(--shadow-md);
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 16px;
}
.card-title .el-icon {
  color: var(--primary);
}
.title-actions {
  margin-left: auto;
}

/* 搜索 */
.search-form { margin-bottom: 0; }

/* 股票信息 */
.stock-info {
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-color);
}
.stock-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
}
.stock-name {
  display: flex;
  align-items: center;
  gap: 8px;
}
.stock-name .name {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}
.stock-price-main {
  display: flex;
  align-items: center;
  gap: 12px;
}
.price-up {
  font-size: 28px;
  font-weight: 700;
  color: #ef4444;
}
.price-down {
  font-size: 28px;
  font-weight: 700;
  color: #10b981;
}
.stock-metrics {
  background: var(--main-bg);
  border-radius: 8px;
  padding: 12px;
}
.metric-item { text-align: center; }
.metric-label { font-size: 11px; color: var(--text-secondary); margin-bottom: 4px; }
.metric-value { font-size: 14px; font-weight: 600; color: var(--text-primary); }
.action-buttons {
  margin-top: 16px;
  display: flex;
  gap: 12px;
}

/* 预警列表 */
.alert-list { max-height: 240px; overflow-y: auto; }
.alert-item {
  display: flex;
  gap: 12px;
  padding: 10px 0;
  border-bottom: 1px solid var(--border-color);
}
.alert-item:last-child { border-bottom: none; }
.alert-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-top: 6px;
  flex-shrink: 0;
}
.dot-danger { background: #ef4444; box-shadow: 0 0 8px rgba(239,68,68,0.4); }
.dot-warning { background: #f59e0b; box-shadow: 0 0 8px rgba(245,158,11,0.4); }
.alert-content { flex: 1; }
.alert-msg { font-size: 13px; color: var(--text-primary); display: block; }
.alert-time { font-size: 11px; color: var(--text-secondary); }

/* 功能卡片 */
.feature-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}
.feature-card {
  border-radius: 12px;
  padding: 16px;
  text-align: center;
  color: #fff;
  cursor: pointer;
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}
.feature-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 8px 16px rgba(0,0,0,0.1);
}
.feature-card .el-icon { margin-bottom: 8px; }
.feature-name { font-size: 13px; font-weight: 600; }
.feature-desc { font-size: 11px; opacity: 0.8; margin-top: 4px; }

/* 动画 */
.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
