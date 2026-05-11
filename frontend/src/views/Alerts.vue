<template>
  <div class="alerts-page">
    <!-- 顶部统计卡片 -->
    <el-row :gutter="16" class="stat-row">
      <el-col :span="6">
        <div class="stat-card-alert" style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%)">
          <div class="stat-icon-alert"><el-icon :size="24"><Bell /></el-icon></div>
          <div class="stat-num-alert">{{ stats.total || 0 }}</div>
          <div class="stat-label-alert">总预警数</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card-alert" style="background: linear-gradient(135deg, #f59e0b 0%, #fbbf24 100%)">
          <div class="stat-icon-alert"><el-icon :size="24"><Warning /></el-icon></div>
          <div class="stat-num-alert">{{ stats.by_level?.warning || 0 }}</div>
          <div class="stat-label-alert">警告</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card-alert" style="background: linear-gradient(135deg, #ef4444 0%, #f87171 100%)">
          <div class="stat-icon-alert"><el-icon :size="24"><CircleCloseFilled /></el-icon></div>
          <div class="stat-num-alert">{{ stats.by_level?.danger || 0 }}</div>
          <div class="stat-label-alert">危险</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-card-alert" style="background: linear-gradient(135deg, #10b981 0%, #34d399 100%)">
          <div class="stat-icon-alert"><el-icon :size="24"><CircleCheckFilled /></el-icon></div>
          <div class="stat-num-alert">{{ rules.length }}</div>
          <div class="stat-label-alert">预警规则</div>
        </div>
      </el-col>
    </el-row>

    <!-- 预警检查 + 预警分布图 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="14">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Search /></el-icon>
            <span>风险预警检查</span>
          </div>
          <el-form :inline="true">
            <el-form-item label="PE">
              <el-input-number v-model="checkForm.pe" :step="1" style="width: 140px" />
            </el-form-item>
            <el-form-item label="资产负债率">
              <el-input-number v-model="checkForm.debt_ratio" :min="0" :max="1" :step="0.05" :precision="2" style="width: 140px" />
            </el-form-item>
            <el-form-item label="流动比率">
              <el-input-number v-model="checkForm.current_ratio" :min="0" :step="0.1" :precision="2" style="width: 140px" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="checking" @click="runCheck" round>
                <el-icon><Search /></el-icon> 检查预警
              </el-button>
            </el-form-item>
          </el-form>

          <!-- 检查结果 -->
          <transition name="fade">
            <div v-if="checkResult" class="check-result">
              <el-alert
                v-if="checkResult.count === 0"
                title="未发现风险预警，指标正常"
                type="success"
                show-icon
                :closable="false"
                effect="dark"
              />
              <div v-else>
                <el-alert
                  :title="`发现 ${checkResult.count} 条风险预警`"
                  type="warning"
                  show-icon
                  :closable="false"
                  effect="dark"
                  style="margin-bottom: 12px"
                />
                <el-table :data="checkResult.alerts" border size="small" stripe>
                  <el-table-column prop="type" label="类型" width="160">
                    <template #default="scope">
                      <el-tag size="small" effect="plain">{{ alertTypeMap[scope.row.type] || scope.row.type }}</el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="level" label="级别" width="100">
                    <template #default="scope">
                      <el-tag :type="scope.row.level === 'danger' ? 'danger' : 'warning'" effect="dark" size="small">
                        {{ scope.row.level === 'danger' ? '危险' : '警告' }}
                      </el-tag>
                    </template>
                  </el-table-column>
                  <el-table-column prop="message" label="预警信息" />
                  <el-table-column prop="threshold" label="阈值" width="100" />
                </el-table>
              </div>
            </div>
          </transition>
        </div>
      </el-col>

      <el-col :span="10">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><PieChart /></el-icon>
            <span>预警类型分布</span>
          </div>
          <div ref="alertDistRef" style="width: 100%; height: 300px"></div>
        </div>
      </el-col>
    </el-row>

    <!-- 预警规则 + 预警历史 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="10">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><List /></el-icon>
            <span>预警规则库</span>
            <el-tag type="info" size="small" effect="plain" style="margin-left: auto">{{ rules.length }} 条</el-tag>
          </div>
          <el-table :data="rules" border size="small" stripe max-height="400">
            <el-table-column prop="name" label="规则ID" width="150">
              <template #default="scope">
                <span class="rule-name">{{ alertTypeMap[scope.row.name] || scope.row.name }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="level" label="级别" width="80">
              <template #default="scope">
                <el-tag :type="scope.row.level === 'danger' ? 'danger' : scope.row.level === 'warning' ? 'warning' : 'info'" size="small" effect="dark">
                  {{ levelMap[scope.row.level] || scope.row.level }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="message" label="描述" />
            <el-table-column prop="threshold" label="阈值" width="80" />
          </el-table>
        </div>
      </el-col>

      <el-col :span="14">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Clock /></el-icon>
            <span>预警历史</span>
            <div style="margin-left: auto; display: flex; gap: 8px; align-items: center">
              <el-tag type="info" size="small" effect="plain">共 {{ history.length }} 条</el-tag>
              <el-button size="small" type="danger" plain @click="clearHistory" :disabled="history.length === 0" round>
                清空
              </el-button>
            </div>
          </div>
          <div v-if="history.length > 0" class="history-list">
            <div v-for="(item, idx) in history" :key="idx" class="history-item">
              <div class="history-dot" :class="item.level === 'danger' ? 'dot-danger' : 'dot-warning'"></div>
              <div class="history-content">
                <div class="history-header">
                  <el-tag :type="item.level === 'danger' ? 'danger' : 'warning'" size="small" effect="dark">
                    {{ item.level === 'danger' ? '危险' : '警告' }}
                  </el-tag>
                  <span class="history-code">{{ item.company_code }}</span>
                  <span class="history-time">{{ item.time ? new Date(item.time).toLocaleString() : '' }}</span>
                </div>
                <div class="history-msg">{{ item.message }}</div>
              </div>
            </div>
          </div>
          <el-empty v-else description="暂无预警历史" :image-size="80" />
        </div>
      </el-col>
    </el-row>

    <!-- 预警趋势图 -->
    <div class="card-glass" style="margin-top: 16px">
      <div class="card-title">
        <el-icon><TrendCharts /></el-icon>
        <span>预警趋势分析</span>
      </div>
      <div ref="trendChartRef" style="width: 100%; height: 300px"></div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, nextTick } from "vue"
import { ElMessage, ElMessageBox } from "element-plus"
import * as echarts from "echarts"
import {
  Warning, Bell, CircleCloseFilled, CircleCheckFilled,
  Search, PieChart, List, Clock, TrendCharts
} from "@element-plus/icons-vue"
import { alertApi } from "../api"
import type { AlertItem, AlertRule } from "../types"

const checking = ref(false)
const checkResult = ref<{ alerts: AlertItem[]; count: number } | null>(null)
const rules = ref<AlertRule[]>([])
const history = ref<AlertItem[]>([])
const stats = ref<{ total: number; by_level: Record<string, number> }>({ total: 0, by_level: {} })

const alertDistRef = ref<HTMLElement>()
const trendChartRef = ref<HTMLElement>()

const checkForm = reactive({
  pe: 25,
  debt_ratio: 0.5,
  current_ratio: 1.5
})

const alertTypeMap: Record<string, string> = {
  pe_too_high: "市盈率过高",
  pe_negative: "公司亏损",
  pb_too_high: "市净率过高",
  high_debt_ratio: "负债率过高",
  low_current_ratio: "流动比率不足",
  declining_revenue: "营收下滑",
  rsi_overbought: "RSI超买",
  rsi_oversold: "RSI超卖",
  high_debt: "负债率过高",
  low_current: "流动比率不足"
}

const levelMap: Record<string, string> = {
  info: "信息",
  warning: "警告",
  danger: "危险"
}

const runCheck = async () => {
  checking.value = true
  try {
    const res = await alertApi.check(checkForm)
    checkResult.value = res.data
    await loadHistory()
    await loadStats()
    await nextTick()
    drawAlertDist()
    drawTrendChart()
  } catch {
    ElMessage.error("预警检查失败")
  } finally {
    checking.value = false
  }
}

const loadRules = async () => {
  try {
    const res = await alertApi.getRules()
    rules.value = res.data.rules || []
  } catch {}
}

const loadHistory = async () => {
  try {
    const res = await alertApi.getHistory()
    history.value = res.data.history || []
  } catch {}
}

const loadStats = async () => {
  try {
    const res = await alertApi.getStats()
    stats.value = res.data
  } catch {}
}

const clearHistory = async () => {
  try {
    await ElMessageBox.confirm("确定清空所有预警历史？", "确认", { type: "warning" })
    await alertApi.clearHistory()
    history.value = []
    stats.value = { total: 0, by_level: {} }
    ElMessage.success("已清空")
  } catch {}
}

// 预警分布图
const drawAlertDist = () => {
  if (!alertDistRef.value) return
  echarts.dispose(alertDistRef.value)
  const chart = echarts.init(alertDistRef.value)

  // 统计历史中的预警类型
  const typeCount: Record<string, number> = {}
  history.value.forEach(h => {
    const t = h.type || "unknown"
    typeCount[t] = (typeCount[t] || 0) + 1
  })

  const data = Object.entries(typeCount).map(([name, value]) => ({
    name: alertTypeMap[name] || name,
    value
  }))

  // 如果没有数据，显示占位提示
  if (data.length === 0) {
    data.push({ name: "暂无预警数据", value: 1 })
  }

  const colors = ["#6366f1", "#f59e0b", "#ef4444", "#10b981", "#8b5cf6", "#ec4899"]

  chart.setOption({
    tooltip: {
      trigger: "item",
      backgroundColor: "rgba(30,41,59,0.95)",
      borderColor: "transparent",
      textStyle: { color: "#fff" }
    },
    legend: { bottom: 0, textStyle: { fontSize: 11, color: "#64748b" } },
    color: colors,
    series: [{
      type: "pie",
      radius: ["40%", "65%"],
      center: ["50%", "45%"],
      avoidLabelOverlap: false,
      itemStyle: { borderRadius: 10, borderColor: "#fff", borderWidth: 3 },
      label: { show: false },
      emphasis: {
        label: { show: true, fontSize: 14, fontWeight: "bold" },
        itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: "rgba(0,0,0,0.2)" }
      },
      data
    }]
  })
  window.addEventListener("resize", () => chart.resize())
}

// 趋势图
const drawTrendChart = () => {
  if (!trendChartRef.value) return
  echarts.dispose(trendChartRef.value)
  const chart = echarts.init(trendChartRef.value)

  // 从历史数据中统计趋势
  const trendMap = new Map<string, { warnings: number; dangers: number }>()
  const baseDate = new Date()
  for (let i = 29; i >= 0; i--) {
    const d = new Date(baseDate)
    d.setDate(d.getDate() - i)
    const key = `${d.getMonth() + 1}/${d.getDate()}`
    trendMap.set(key, { warnings: 0, dangers: 0 })
  }
  history.value.forEach(h => {
    if (h.time) {
      const d = new Date(h.time)
      const key = `${d.getMonth() + 1}/${d.getDate()}`
      const entry = trendMap.get(key)
      if (entry) {
        if (h.level === 'danger') entry.dangers++
        else entry.warnings++
      }
    }
  })
  const dates: string[] = []
  const warnings: number[] = []
  const dangers: number[] = []
  trendMap.forEach((v, k) => { dates.push(k); warnings.push(v.warnings); dangers.push(v.dangers) })

  chart.setOption({
    tooltip: {
      trigger: "axis",
      backgroundColor: "rgba(30,41,59,0.95)",
      borderColor: "transparent",
      textStyle: { color: "#fff" }
    },
    legend: { data: ["警告", "危险"], top: 5, textStyle: { fontSize: 12 } },
    grid: { top: 40, right: 20, bottom: 30, left: 50 },
    xAxis: {
      type: "category", data: dates,
      axisLabel: { fontSize: 10, color: "#94a3b8" },
      axisLine: { lineStyle: { color: "#e2e8f0" } }
    },
    yAxis: {
      type: "value",
      axisLabel: { fontSize: 10, color: "#94a3b8" },
      splitLine: { lineStyle: { color: "#f1f5f9" } }
    },
    series: [
      {
        name: "警告", type: "line", data: warnings, smooth: true,
        lineStyle: { width: 2, color: "#f59e0b" },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(245,158,11,0.3)" },
            { offset: 1, color: "rgba(245,158,11,0)" }
          ])
        },
        itemStyle: { color: "#f59e0b" }
      },
      {
        name: "危险", type: "line", data: dangers, smooth: true,
        lineStyle: { width: 2, color: "#ef4444" },
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: "rgba(239,68,68,0.3)" },
            { offset: 1, color: "rgba(239,68,68,0)" }
          ])
        },
        itemStyle: { color: "#ef4444" }
      }
    ]
  })
  window.addEventListener("resize", () => chart.resize())
}

onMounted(async () => {
  try { await loadRules() } catch {}
  try { await loadHistory() } catch {}
  try { await loadStats() } catch {}
  await nextTick()
  drawAlertDist()
  drawTrendChart()
})
</script>

<style scoped>
.alerts-page { padding: 0; }

/* 统计卡片 */
.stat-card-alert {
  border-radius: 16px;
  padding: 20px;
  color: #fff;
  text-align: center;
  position: relative;
  overflow: hidden;
  transition: transform 0.3s ease, box-shadow 0.3s ease;
}
.stat-card-alert:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0,0,0,0.15);
}
.stat-card-alert::after {
  content: "";
  position: absolute;
  top: -30%;
  right: -20%;
  width: 100px;
  height: 100px;
  background: rgba(255,255,255,0.1);
  border-radius: 50%;
}
.stat-icon-alert {
  margin-bottom: 8px;
  opacity: 0.85;
}
.stat-num-alert {
  font-size: 32px;
  font-weight: 700;
  line-height: 1.2;
}
.stat-label-alert {
  font-size: 13px;
  opacity: 0.85;
  margin-top: 4px;
}

/* 卡片 */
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

/* 检查结果 */
.check-result { margin-top: 16px; }

/* 规则名 */
.rule-name { font-size: 13px; }

/* 历史列表 */
.history-list { max-height: 400px; overflow-y: auto; }
.history-item {
  display: flex;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--border-color);
}
.history-item:last-child { border-bottom: none; }
.history-dot {
  width: 8px; height: 8px; border-radius: 50%; margin-top: 6px; flex-shrink: 0;
}
.dot-danger { background: #ef4444; box-shadow: 0 0 8px rgba(239,68,68,0.4); }
.dot-warning { background: #f59e0b; box-shadow: 0 0 8px rgba(245,158,11,0.4); }
.history-content { flex: 1; }
.history-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.history-code { font-weight: 600; color: var(--text-primary); }
.history-time { font-size: 11px; color: var(--text-secondary); margin-left: auto; }
.history-msg { font-size: 13px; color: var(--text-secondary); }

.fade-enter-active, .fade-leave-active { transition: opacity 0.3s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
</style>
