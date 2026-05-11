<template>
  <div class="backtest-page">
    <!-- 策略配置 -->
    <div class="card-glass">
      <div class="card-title">
        <el-icon><TrendCharts /></el-icon>
        <span>策略回测</span>
      </div>
      <el-form :inline="true" size="small">
        <el-form-item label="股票代码">
          <el-input v-model="code" placeholder="000001" style="width: 120px" />
        </el-form-item>
        <el-form-item label="策略">
          <el-select v-model="strategy" style="width: 160px">
            <el-option v-for="s in strategies" :key="s.id" :label="s.name" :value="s.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="初始资金">
          <el-input-number v-model="initialCapital" :min="10000" :step="10000" style="width: 120px" />
        </el-form-item>
        <el-form-item label="回测天数">
          <el-input-number v-model="days" :min="60" :max="3650" :step="30" style="width: 100px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="runBacktest" :loading="running">
            <el-icon><VideoPlay /></el-icon> 运行回测
          </el-button>
          <el-button @click="runOptimize" :loading="optimizing">
            <el-icon><Loading /></el-icon> 参数优化
          </el-button>
        </el-form-item>
      </el-form>

      <!-- 策略参数 -->
      <div v-if="currentStrategy" class="strategy-params">
        <el-divider />
        <span class="param-label">策略参数:</span>
        <span v-for="(v, k) in currentStrategy.params" :key="k" class="param-item">
          <el-input-number v-model="strategyParams[k]" :min="2" :max="200" size="small" style="width: 90px" />
          <span class="param-name">{{ k }}</span>
        </span>
      </div>
    </div>

    <!-- 绩效指标 -->
    <el-row :gutter="16" style="margin-top: 12px" v-if="metrics">
      <el-col :span="4">
        <div class="metric-card" :class="(metrics.total_return_pct || 0) >= 0 ? 'up' : 'down'">
          <div class="metric-label">总收益率</div>
          <div class="metric-value">{{ metrics.total_return_pct >= 0 ? '+' : '' }}{{ metrics.total_return_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="metric-card">
          <div class="metric-label">年化收益</div>
          <div class="metric-value">{{ metrics.cagr_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="metric-card">
          <div class="metric-label">夏普比率</div>
          <div class="metric-value">{{ metrics.sharpe_ratio }}</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="metric-card down">
          <div class="metric-label">最大回撤</div>
          <div class="metric-value">-{{ metrics.max_drawdown_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="metric-card">
          <div class="metric-label">胜率</div>
          <div class="metric-value">{{ metrics.win_rate_pct }}%</div>
        </div>
      </el-col>
      <el-col :span="4">
        <div class="metric-card">
          <div class="metric-label">交易次数</div>
          <div class="metric-value">{{ metrics.total_trades }}</div>
        </div>
      </el-col>
    </el-row>

    <!-- 更多指标 -->
    <el-row :gutter="12" style="margin-top: 8px" v-if="metrics">
      <el-tag size="small">Calmar: {{ metrics.calmar_ratio }}</el-tag>
      <el-tag size="small">Sortino: {{ metrics.sortino_ratio }}</el-tag>
      <el-tag size="small">盈亏比: {{ metrics.profit_loss_ratio }}</el-tag>
      <el-tag size="small">年化波动: {{ metrics.annual_volatility_pct }}%</el-tag>
      <el-tag size="small">最大回撤天数: {{ metrics.max_drawdown_days }}天</el-tag>
      <el-tag size="small">平均持有: {{ metrics.avg_hold_days }}天</el-tag>
    </el-row>

    <!-- 权益曲线 -->
    <div class="card-glass" style="margin-top: 12px" v-if="equityCurve.length > 0">
      <div class="card-title">
        <el-icon><Histogram /></el-icon>
        <span>权益曲线</span>
      </div>
      <div ref="equityChartRef" style="width: 100%; height: 350px"></div>
    </div>

    <!-- 月度收益热力图区域 + 成交记录 -->
    <el-row :gutter="16" style="margin-top: 12px" v-if="trades.length > 0">
      <el-col :span="12">
        <div class="card-glass">
          <div class="card-title"><el-icon><List /></el-icon><span>交易记录</span></div>
          <el-table :data="trades" size="small" max-height="300" stripe>
            <el-table-column prop="date" label="日期" width="100" />
            <el-table-column prop="action" label="方向" width="60">
              <template #default="{ row }">
                <el-tag :type="row.action === 'buy' ? 'danger' : 'success'" size="small">{{ row.action === 'buy' ? '买入' : '卖出' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="price" label="价格" width="80" />
            <el-table-column prop="shares" label="数量" width="70" />
            <el-table-column prop="amount" label="金额" width="100" />
            <el-table-column prop="pnl" label="盈亏" width="90">
              <template #default="{ row }">
                <span :class="(row.pnl || 0) >= 0 ? 'text-up' : 'text-down'">{{ row.pnl ? row.pnl.toFixed(2) : '-' }}</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card-glass">
          <div class="card-title"><el-icon><Calendar /></el-icon><span>月度收益</span></div>
          <div ref="monthlyChartRef" style="width: 100%; height: 300px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 优化结果 -->
    <div class="card-glass" style="margin-top: 12px" v-if="optimizeResults.length > 0">
      <div class="card-title">
        <el-icon><Trophy /></el-icon>
        <span>参数优化结果 — 最优组合: {{ JSON.stringify(bestParams) }}</span>
      </div>
      <el-table :data="optimizeResults" size="small" max-height="300" stripe>
        <el-table-column label="参数">
          <template #default="{ row }">{{ JSON.stringify(row.params) }}</template>
        </el-table-column>
        <el-table-column prop="total_return" label="总收益%" width="90" />
        <el-table-column prop="sharpe" label="夏普" width="80" />
        <el-table-column prop="max_drawdown" label="最大回撤%" width="100" />
        <el-table-column prop="trades" label="交易数" width="70" />
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from "vue"
import { TrendCharts, VideoPlay, Loading, Histogram, List, Calendar, Trophy } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import * as echarts from "echarts"
import { backtestApi } from "../api"
import { useECharts } from "../composables/useECharts"
import type { BacktestStrategy, BacktestMetrics } from "../types"

const code = ref("000001")
const strategy = ref("ma_cross")
const strategies = ref<BacktestStrategy[]>([])
const strategyParams = ref<Record<string, number>>({})
const initialCapital = ref(100000)
const days = ref(365)
const running = ref(false)
const optimizing = ref(false)

const metrics = ref<BacktestMetrics | null>(null)
const equityCurve = ref<any[]>([])
const trades = ref<any[]>([])
const monthlyReturns = ref<any[]>([])
const optimizeResults = ref<any[]>([])
const bestParams = ref<Record<string, number>>({})

const equityChartRef = ref<HTMLElement>()
const monthlyChartRef = ref<HTMLElement>()

const currentStrategy = computed(() => strategies.value.find(s => s.id === strategy.value))

const runBacktest = async () => {
  running.value = true
  metrics.value = null
  try {
    const res = await backtestApi.run({
      code: code.value, strategy: strategy.value, params: strategyParams.value,
      initial_capital: initialCapital.value, days: days.value
    })
    const d = res.data
    metrics.value = d.metrics
    equityCurve.value = d.equity_curve || []
    trades.value = d.trades || []
    monthlyReturns.value = d.monthly_returns || []
    optimizeResults.value = []
    await nextTick()
    drawEquityChart()
    drawMonthlyChart()
  } catch { ElMessage.error("回测失败") }
  finally { running.value = false }
}

const runOptimize = async () => {
  optimizing.value = true
  try {
    const grid: Record<string, number[]> = {}
    for (const [k, v] of Object.entries(strategyParams.value)) {
      const step = typeof v === 'number' && v > 10 ? Math.round(v * 0.2) : 2
      grid[k] = [Math.max(2, v - step * 2), Math.max(3, v - step), v, v + step, v + step * 2].filter(x => x > 0)
    }
    const res = await backtestApi.optimize({
      code: code.value, strategy: strategy.value, param_grid: grid, days: Math.min(days.value, 252)
    })
    optimizeResults.value = res.data.all_results || []
    bestParams.value = res.data.best_params || {}
    ElMessage.success(`优化完成: ${res.data.total_combinations}组参数`)
  } catch { ElMessage.error("优化失败") }
  finally { optimizing.value = false }
}

const drawEquityChart = () => {
  if (!equityChartRef.value || !equityCurve.value.length) return
  echarts.dispose(equityChartRef.value)
  const chart = echarts.init(equityChartRef.value)
  chart.setOption({
    tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.95)", borderColor: "transparent", textStyle: { color: "#fff" } },
    grid: { top: 20, right: 30, bottom: 30, left: 60 },
    xAxis: { type: "category", data: equityCurve.value.map((d: any) => d.date), axisLabel: { fontSize: 10 } },
    yAxis: { type: "value", axisLabel: { fontSize: 10, formatter: (v: number) => (v / 10000).toFixed(1) + "万" } },
    series: [{
      type: "line", data: equityCurve.value.map((d: any) => d.value), smooth: true, showSymbol: false,
      lineStyle: { width: 2, color: "#6366f1" },
      areaStyle: { color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [{ offset: 0, color: "rgba(99,102,241,0.3)" }, { offset: 1, color: "rgba(99,102,241,0)" }]) }
    }]
  })
}

const drawMonthlyChart = () => {
  if (!monthlyChartRef.value || !monthlyReturns.value.length) return
  echarts.dispose(monthlyChartRef.value)
  const chart = echarts.init(monthlyChartRef.value)
  chart.setOption({
    tooltip: { trigger: "axis", backgroundColor: "rgba(30,41,59,0.9)", borderColor: "transparent", textStyle: { color: "#fff" } },
    grid: { top: 20, right: 20, bottom: 30, left: 40 },
    xAxis: { type: "category", data: monthlyReturns.value.map((d: any) => d.month), axisLabel: { fontSize: 10 } },
    yAxis: { type: "value", axisLabel: { fontSize: 10, formatter: "{value}%" } },
    series: [{
      type: "bar", data: monthlyReturns.value.map((d: any) => ({
        value: d.return, itemStyle: { color: d.return >= 0 ? "#ef4444" : "#22c55e", borderRadius: [4, 4, 0, 0] }
      }))
    }]
  })
}

onMounted(async () => {
  try {
    const res = await backtestApi.getStrategies()
    strategies.value = res.data.strategies || []
  } catch {
    ElMessage.error("加载策略列表失败")
  }
})
</script>

<style scoped>
.backtest-page { display: flex; flex-direction: column; gap: 0; }
.card-glass {
  background: var(--card-bg); border-radius: var(--radius); padding: 16px; box-shadow: var(--shadow-sm);
}
.card-title {
  display: flex; align-items: center; gap: 8px; font-size: 14px; font-weight: 600;
  color: var(--text-primary); margin-bottom: 12px;
}
.card-title .el-icon { color: var(--primary); }
.strategy-params { display: flex; align-items: center; gap: 12px; }
.param-label { font-size: 12px; color: var(--text-secondary); }
.param-item { display: flex; align-items: center; gap: 4px; }
.param-name { font-size: 11px; color: var(--text-muted); }

.metric-card {
  background: var(--card-bg); border-radius: 10px; padding: 14px; text-align: center;
  box-shadow: var(--shadow-sm); border-left: 4px solid var(--primary);
}
.metric-card.up { border-left-color: #ef4444; }
.metric-card.down { border-left-color: #22c55e; }
.metric-label { font-size: 11px; color: var(--text-secondary); margin-bottom: 4px; }
.metric-value { font-size: 18px; font-weight: 700; color: var(--text-primary); }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
</style>
