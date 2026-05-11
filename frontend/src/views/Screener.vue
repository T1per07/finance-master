<template>
  <div class="screener-page">
    <el-row :gutter="16">
      <!-- 左侧：因子选择 -->
      <el-col :span="7">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Filter /></el-icon>
            <span>选股因子</span>
            <el-button size="small" style="margin-left: auto" @click="clearAll">重置</el-button>
          </div>

          <!-- 预设策略 -->
          <div class="preset-section">
            <div class="section-label">预设策略</div>
            <div class="preset-grid">
              <div
                v-for="p in presets"
                :key="p.id"
                class="preset-chip"
                :class="{ active: activePreset === p.id }"
                @click="applyPreset(p)"
              >
                <div class="preset-name">{{ p.name }}</div>
                <div class="preset-desc">{{ p.description }}</div>
              </div>
            </div>
          </div>

          <el-divider />

          <!-- 因子分类 -->
          <div v-for="(cat, catKey) in categories" :key="catKey" class="factor-category">
            <div class="category-name">{{ cat.name }}</div>
            <div v-for="f in cat.factors" :key="f.id" class="factor-item">
              <el-checkbox
                v-model="factorValues[f.id].enabled"
                :label="f.label"
                size="small"
              />
              <template v-if="factorValues[f.id].enabled">
                <el-input-number
                  v-model="factorValues[f.id].value"
                  :min="0"
                  :max="f.type === 'min' ? 100 : (f.unit === '倍' ? 200 : (f.unit === '%' ? 100 : 99999))"
                  :step="f.unit === '倍' ? 0.5 : (f.unit === '%' ? 1 : 10)"
                  size="small"
                  style="width: 100px"
                />
                <span class="factor-unit">{{ f.unit }}</span>
              </template>
            </div>
          </div>

          <el-button type="primary" style="width: 100%; margin-top: 12px" @click="runScreener" :loading="screening">
            <el-icon><Search /></el-icon> 开始选股
          </el-button>
        </div>
      </el-col>

      <!-- 右侧：结果 -->
      <el-col :span="17">
        <!-- 结果统计 -->
        <div class="card-glass" style="margin-bottom: 12px">
          <div class="result-header">
            <div class="result-title">
              <el-icon><DataAnalysis /></el-icon>
              <span>选股结果</span>
              <el-tag v-if="resultTotal > 0" type="success" size="small" effect="dark">{{ resultTotal }} 只</el-tag>
            </div>
            <div class="result-toolbar">
              <el-select v-model="sortBy" size="small" style="width: 100px" @change="runScreener">
                <el-option label="市盈率" value="pe" />
                <el-option label="市净率" value="pb" />
                <el-option label="涨跌幅" value="change" />
                <el-option label="最新价" value="price" />
                <el-option label="市值" value="market_cap" />
              </el-select>
              <el-button size="small" @click="sortOrder = sortOrder === 'asc' ? 'desc' : 'asc'; runScreener()">
                {{ sortOrder === 'asc' ? '升序' : '降序' }}
              </el-button>
              <el-button size="small" @click="exportCSV" :disabled="results.length === 0">导出CSV</el-button>
            </div>
          </div>
        </div>

        <!-- 结果表格 -->
        <div class="card-glass">
          <el-table :data="results" v-loading="screening" size="small" max-height="calc(100vh - 320px)" stripe>
            <el-table-column prop="code" label="代码" width="90" fixed />
            <el-table-column prop="name" label="名称" width="110" fixed />
            <el-table-column prop="price" label="最新价" width="90">
              <template #default="{ row }">{{ (row.price || 0).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="change" label="涨跌幅" width="90">
              <template #default="{ row }">
                <span :class="row.change >= 0 ? 'text-up' : 'text-down'">
                  {{ row.change >= 0 ? '+' : '' }}{{ (row.change || 0).toFixed(2) }}%
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="pe" label="市盈率" width="90">
              <template #default="{ row }">{{ row.pe ? (row.pe).toFixed(1) : '-' }}</template>
            </el-table-column>
            <el-table-column prop="pb" label="市净率" width="90">
              <template #default="{ row }">{{ row.pb ? (row.pb).toFixed(2) : '-' }}</template>
            </el-table-column>
            <el-table-column prop="market_cap" label="市值(亿)" width="100">
              <template #default="{ row }">{{ row.market_cap ? (row.market_cap).toFixed(0) : '-' }}</template>
            </el-table-column>
            <el-table-column prop="turnover" label="换手率" width="80">
              <template #default="{ row }">{{ row.turnover ? (row.turnover).toFixed(2) + '%' : '-' }}</template>
            </el-table-column>
            <el-table-column prop="volume" label="成交量(手)" width="110">
              <template #default="{ row }">{{ fmtNum(row.volume) }}</template>
            </el-table-column>
            <el-table-column prop="high" label="最高" width="80">
              <template #default="{ row }">{{ (row.high || 0).toFixed(2) }}</template>
            </el-table-column>
            <el-table-column prop="low" label="最低" width="80">
              <template #default="{ row }">{{ (row.low || 0).toFixed(2) }}</template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!screening && results.length === 0" description="选择因子并点击「开始选股」" :image-size="80" />
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import { Filter, Search, DataAnalysis } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { screenerApi } from "../api"

interface FactorDef {
  id: string; label: string; type: string; unit: string; default?: number
}
interface FactorCat {
  name: string; factors: FactorDef[]
}
interface Preset {
  id: string; name: string; description: string; factors: Record<string, number>
}

const categories = ref<Record<string, FactorCat>>({})
const presets = ref<Preset[]>([])
const factorValues = reactive<Record<string, { enabled: boolean; value: number }>>({})
const activePreset = ref("")
const results = ref<any[]>([])
const resultTotal = ref(0)
const screening = ref(false)
const sortBy = ref("pe")
const sortOrder = ref("asc")

const clearAll = () => {
  for (const key of Object.keys(factorValues)) {
    factorValues[key].enabled = false
  }
  activePreset.value = ""
}

const applyPreset = (preset: Preset) => {
  clearAll()
  activePreset.value = preset.id
  for (const [fid, val] of Object.entries(preset.factors)) {
    if (factorValues[fid]) {
      factorValues[fid].enabled = true
      factorValues[fid].value = val
    }
  }
  runScreener()
}

const runScreener = async () => {
  screening.value = true
  const factors: Record<string, number> = {}
  for (const [key, fv] of Object.entries(factorValues)) {
    if (fv.enabled) factors[key] = fv.value
  }
  try {
    const res = await screenerApi.screen({
      factors,
      sort_by: sortBy.value,
      sort_order: sortOrder.value,
      limit: 100
    })
    results.value = res.data.data || []
    resultTotal.value = res.data.total || 0
    if (resultTotal.value === 0) {
      ElMessage.info("没有符合条件的股票，请调整筛选条件")
    }
  } catch {
    ElMessage.error("选股失败")
  } finally {
    screening.value = false
  }
}

const fmtNum = (v: number) => (v != null ? (v / 10000).toFixed(0) + "万" : "-")

const exportCSV = () => {
  const headers = ["代码", "名称", "最新价", "涨跌幅", "市盈率", "市净率", "市值(亿)", "换手率", "成交量"]
  const rows = results.value.map(r => [
    r.code, r.name, r.price?.toFixed(2), r.change?.toFixed(2),
    r.pe?.toFixed(1) || "", r.pb?.toFixed(2) || "", r.market_cap?.toFixed(0) || "",
    r.turnover?.toFixed(2) || "", r.volume || ""
  ])
  const csv = [headers.join(","), ...rows.map(r => r.join(","))].join("\n")
  const blob = new Blob(["﻿" + csv], { type: "text/csv;charset=utf-8" })
  const url = URL.createObjectURL(blob)
  const a = document.createElement("a")
  a.href = url
  a.download = `screener_results_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
  ElMessage.success("导出成功")
}

onMounted(async () => {
  try {
    const res = await screenerApi.getFactors()
    categories.value = res.data.categories || {}
    presets.value = res.data.presets || []

    // 初始化因子值
    for (const cat of Object.values(categories.value)) {
      for (const f of cat.factors) {
        factorValues[f.id] = { enabled: false, value: f.default || 0 }
      }
    }
  } catch { ElMessage.error("加载选股因子失败，请刷新重试") }
})
</script>

<style scoped>
.screener-page { height: calc(100vh - 120px); }

.card-glass {
  background: var(--card-bg);
  border-radius: var(--radius);
  padding: 16px;
  box-shadow: var(--shadow-sm);
}
.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
  margin-bottom: 12px;
}
.card-title .el-icon { color: var(--primary); }

.preset-section { margin-bottom: 8px; }
.section-label { font-size: 12px; color: var(--text-secondary); margin-bottom: 8px; }
.preset-grid { display: flex; flex-direction: column; gap: 6px; }
.preset-chip {
  padding: 8px 12px;
  border-radius: 8px;
  border: 1px solid var(--border-color);
  cursor: pointer;
  transition: all 0.2s;
}
.preset-chip:hover { border-color: var(--primary); background: rgba(30,58,95,0.04); }
.preset-chip.active { border-color: var(--primary); background: rgba(30,58,95,0.08); }
.preset-name { font-size: 13px; font-weight: 600; color: var(--text-primary); }
.preset-desc { font-size: 11px; color: var(--text-secondary); margin-top: 2px; }

.factor-category { margin-bottom: 12px; }
.category-name { font-size: 12px; font-weight: 600; color: var(--primary); margin-bottom: 6px; border-bottom: 1px solid rgba(30,58,95,0.1); padding-bottom: 4px; }
.factor-item { display: flex; align-items: center; gap: 8px; padding: 4px 0; }
.factor-unit { font-size: 11px; color: var(--text-muted); width: 24px; }

.result-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.result-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text-primary);
}
.result-toolbar { display: flex; gap: 8px; }

.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
</style>
