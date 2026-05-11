<template>
  <div class="aa-page">
    <el-tabs v-model="activeTab" type="border-card">
      <!-- DCF 估值 -->
      <el-tab-pane label="DCF估值" name="dcf">
        <el-row :gutter="16">
          <el-col :span="10">
            <div class="card-glass">
              <div class="card-title"><el-icon><TrendCharts /></el-icon> DCF两阶段估值模型</div>
              <el-form :model="dcfForm" label-width="130px" size="small">
                <el-form-item label="自由现金流(亿)">
                  <el-input-number v-model="dcfForm.free_cash_flow" :min="0.01" :step="1" :precision="2" />
                </el-form-item>
                <el-form-item label="高增长期增长率">
                  <el-slider v-model="dcfForm.growth_rate" :min="0.01" :max="0.30" :step="0.01" show-input />
                </el-form-item>
                <el-form-item label="永续增长率">
                  <el-slider v-model="dcfForm.terminal_growth" :min="0.01" :max="0.06" :step="0.005" show-input />
                </el-form-item>
                <el-form-item label="WACC折现率">
                  <el-slider v-model="dcfForm.wacc" :min="0.05" :max="0.20" :step="0.01" show-input />
                </el-form-item>
                <el-form-item label="高增长年数">
                  <el-input-number v-model="dcfForm.high_growth_years" :min="3" :max="15" />
                </el-form-item>
                <el-form-item label="总股本(亿)">
                  <el-input-number v-model="dcfForm.shares_outstanding" :min="0.1" :step="0.1" :precision="2" />
                </el-form-item>
                <el-form-item label="净负债(亿)">
                  <el-input-number v-model="dcfForm.net_debt" :min="0" :step="0.1" :precision="2" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="runDCF" :loading="dcfLoading">计算估值</el-button>
                </el-form-item>
              </el-form>
            </div>
          </el-col>
          <el-col :span="14">
            <div v-if="dcfResult" class="card-glass">
              <div class="card-title">估值结果</div>
              <div class="valuation-big">
                <span class="val-label">每股公允价值</span>
                <b class="val-number">{{ dcfResult.fair_value_per_share }}</b>
              </div>
              <el-descriptions :column="2" border size="small" style="margin-top:10px">
                <el-descriptions-item label="第一阶段现值">{{ dcfResult.pv_stage1 }} 亿</el-descriptions-item>
                <el-descriptions-item label="终值现值">{{ dcfResult.pv_terminal }} 亿</el-descriptions-item>
                <el-descriptions-item label="企业价值">{{ dcfResult.enterprise_value }} 亿</el-descriptions-item>
                <el-descriptions-item label="股权价值">{{ dcfResult.equity_value }} 亿</el-descriptions-item>
              </el-descriptions>
              <!-- 敏感性表格 -->
              <div v-if="dcfResult.sensitivity" style="margin-top:12px">
                <div class="sub-title">敏感性分析 (WACC vs 永续增长率)</div>
                <el-table :data="dcfResult.sensitivity" size="small" stripe>
                  <el-table-column prop="wacc" label="WACC %" width="80" />
                  <el-table-column v-for="(v, i) in (dcfResult.sensitivity[0]?.values || [])" :key="i"
                    :label="'t=' + ((dcfForm.terminal_growth - 0.01 + i * 0.005) * 100).toFixed(1) + '%'" width="100">
                    <template #default="{ row }">
                      <span v-if="row.values[i] != null" :class="row.values[i] >= dcfForm.free_cash_flow ? 'text-up' : ''">{{ row.values[i] }}</span>
                      <span v-else>-</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- DDM 估值 -->
      <el-tab-pane label="DDM估值" name="ddm">
        <el-row :gutter="16">
          <el-col :span="10">
            <div class="card-glass">
              <div class="card-title">股利贴现模型</div>
              <el-form :model="ddmForm" label-width="130px" size="small">
                <el-form-item label="每股股利">
                  <el-input-number v-model="ddmForm.dividend_per_share" :min="0.01" :step="0.1" :precision="2" />
                </el-form-item>
                <el-form-item label="高增长期增长率">
                  <el-slider v-model="ddmForm.growth_rate" :min="0.01" :max="0.25" :step="0.01" show-input />
                </el-form-item>
                <el-form-item label="永续增长率">
                  <el-slider v-model="ddmForm.terminal_growth" :min="0.01" :max="0.06" :step="0.005" show-input />
                </el-form-item>
                <el-form-item label="要求回报率">
                  <el-slider v-model="ddmForm.required_return" :min="0.06" :max="0.20" :step="0.01" show-input />
                </el-form-item>
                <el-form-item label="EPS(每股收益)">
                  <el-input-number v-model="ddmForm.eps" :min="0" :step="0.1" :precision="2" />
                </el-form-item>
                <el-form-item>
                  <el-button type="primary" @click="runDDM" :loading="ddmLoading">计算估值</el-button>
                </el-form-item>
              </el-form>
            </div>
          </el-col>
          <el-col :span="14">
            <div v-if="ddmResult" class="card-glass">
              <div class="card-title">DDM估值结果</div>
              <div class="valuation-big">
                <span class="val-label">每股公允价值</span>
                <b class="val-number">{{ ddmResult.fair_value }}</b>
              </div>
              <el-descriptions :column="2" border size="small" style="margin-top:10px">
                <el-descriptions-item label="第一阶段现值">{{ ddmResult.pv_stage1 }}</el-descriptions-item>
                <el-descriptions-item label="终值现值">{{ ddmResult.pv_terminal }}</el-descriptions-item>
                <el-descriptions-item label="隐含PE">{{ ddmResult.implied_pe }}x</el-descriptions-item>
                <el-descriptions-item label="股息率">{{ ddmResult.dividend_yield_pct }}%</el-descriptions-item>
              </el-descriptions>
            </div>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- 筹码分布 -->
      <el-tab-pane label="筹码分布" name="chip">
        <div class="tab-toolbar">
          <el-input v-model="chipCode" placeholder="股票代码如 000001" size="small" style="width:150px" @keyup.enter="runChip" />
          <el-button type="primary" size="small" @click="runChip" :loading="chipLoading">分析</el-button>
        </div>
        <el-row :gutter="16" v-if="chipResult">
          <el-col :span="8">
            <div class="card-glass">
              <div class="card-title">{{ chipResult.code }} 筹码概况</div>
              <div class="chip-stats">
                <div class="chip-stat-row"><span>当前价</span><b>{{ chipResult.current_price }}</b></div>
                <div class="chip-stat-row"><span>平均成本</span><b>{{ chipResult.avg_cost }}</b></div>
                <div class="chip-stat-row"><span>成本位</span><b :class="chipResult.cost_position_pct >= 0 ? 'text-up' : 'text-down'">{{ chipResult.cost_position_pct >= 0 ? '+' : '' }}{{ chipResult.cost_position_pct }}%</b></div>
                <div class="chip-stat-row"><span>获利盘</span><b class="text-up">{{ chipResult.profit_ratio_pct }}%</b></div>
              </div>
              <div style="margin-top:12px">
                <div class="sub-title">压力位</div>
                <div v-for="r in chipResult.resistance_levels" :key="r.price" class="level-item text-down">{{ r.price }} ({{ r.volume_pct }}%)</div>
                <div class="sub-title" style="margin-top:8px">支撑位</div>
                <div v-for="s in chipResult.support_levels" :key="s.price" class="level-item text-up">{{ s.price }} ({{ s.volume_pct }}%)</div>
              </div>
            </div>
          </el-col>
          <el-col :span="16">
            <div class="card-glass">
              <div class="card-title">筹码分布区间</div>
              <el-table :data="chipResult.distribution" size="small" max-height="400" stripe>
                <el-table-column prop="price_low" label="低价" width="90" />
                <el-table-column prop="price_high" label="高价" width="90" />
                <el-table-column prop="volume_pct" label="成交量占比 %" sortable>
                  <template #default="{ row }">
                    <el-progress :percentage="row.volume_pct" :stroke-width="14" :color="row.volume_pct > 10 ? '#1e3a5f' : '#94a3b8'" striped striped-flow />
                  </template>
                </el-table-column>
              </el-table>
            </div>
          </el-col>
        </el-row>
      </el-tab-pane>

      <!-- 可转债 -->
      <el-tab-pane label="可转债" name="cb">
        <div class="tab-toolbar">
          <el-input v-model="cbKeyword" placeholder="搜索代码/名称" size="small" style="width:150px" @keyup.enter="loadCB" />
          <el-select v-model="cbSort" size="small" style="width:110px">
            <el-option label="溢价率" value="溢价率" />
            <el-option label="价格" value="价格" />
            <el-option label="成交量" value="成交量" />
          </el-select>
          <el-button type="primary" size="small" @click="loadCB" :loading="cbLoading">查询</el-button>
        </div>
        <el-table :data="cbonds" size="small" max-height="450" stripe v-loading="cbLoading">
          <el-table-column prop="code" label="代码" width="90" />
          <el-table-column prop="name" label="名称" width="140" />
          <el-table-column prop="price" label="现价" width="80" sortable />
          <el-table-column prop="premium_rt" label="溢价率%" width="90" sortable>
            <template #default="{ row }">
              <span :class="row.premium_rt < 0 ? 'text-down' : 'text-up'">{{ row.premium_rt > 0 ? '+' : '' }}{{ row.premium_rt }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="stock_name" label="正股" width="100" />
          <el-table-column prop="convert_price" label="转股价" width="80" />
          <el-table-column prop="convert_value" label="转股价值" width="90" />
          <el-table-column prop="rating" label="评级" width="70" />
          <el-table-column prop="ytm_rt" label="YTM%" width="80" />
        </el-table>
      </el-tab-pane>

      <!-- ETF -->
      <el-tab-pane label="ETF基金" name="etf">
        <div class="tab-toolbar">
          <el-input v-model="etfKeyword" placeholder="搜索ETF" size="small" style="width:150px" @keyup.enter="loadETF" />
          <el-select v-model="etfType" size="small" style="width:110px">
            <el-option label="全部" value="all" />
            <el-option label="指数ETF" value="index" />
            <el-option label="行业ETF" value="sector" />
            <el-option label="债券ETF" value="bond" />
            <el-option label="商品ETF" value="commodity" />
            <el-option label="海外ETF" value="overseas" />
          </el-select>
          <el-select v-model="etfSort" size="small" style="width:110px">
            <el-option label="按成交额" value="成交额" />
            <el-option label="按涨跌幅" value="涨跌幅" />
          </el-select>
          <el-button type="primary" size="small" @click="loadETF" :loading="etfLoading">查询</el-button>
        </div>
        <el-table :data="etfs" size="small" max-height="450" stripe v-loading="etfLoading">
          <el-table-column prop="code" label="代码" width="100" />
          <el-table-column prop="name" label="名称" min-width="180" />
          <el-table-column prop="price" label="最新价" width="90" />
          <el-table-column prop="change_pct" label="涨跌幅%" width="90" sortable>
            <template #default="{ row }">
              <span :class="row.change_pct >= 0 ? 'text-up' : 'text-down'">{{ row.change_pct >= 0 ? '+' : '' }}{{ row.change_pct }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="volume" label="成交量(万)" width="110" sortable />
          <el-table-column prop="amount" label="成交额(万)" width="120" sortable />
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import { ElMessage } from "element-plus"
import { advancedApi } from "../api"

const activeTab = ref("dcf")

// DCF
const dcfLoading = ref(false)
const dcfResult = ref<any>(null)
const dcfForm = reactive({
  free_cash_flow: 10.0,
  growth_rate: 0.10,
  terminal_growth: 0.03,
  wacc: 0.09,
  high_growth_years: 5,
  shares_outstanding: 10.0,
  net_debt: 5.0,
})
const runDCF = async () => {
  if (dcfForm.free_cash_flow <= 0) { ElMessage.warning("请输入自由现金流"); return }
  dcfLoading.value = true
  try {
    const { data } = await advancedApi.dcfValuation({ ...dcfForm })
    dcfResult.value = data
  } catch (e: any) { ElMessage.error(e.response?.data?.detail || "计算失败") }
  dcfLoading.value = false
}

// DDM
const ddmLoading = ref(false)
const ddmResult = ref<any>(null)
const ddmForm = reactive({
  dividend_per_share: 0.50,
  growth_rate: 0.08,
  terminal_growth: 0.03,
  required_return: 0.10,
  high_growth_years: 5,
  payout_ratio: 0.40,
  eps: 1.25,
})
const runDDM = async () => {
  if (ddmForm.dividend_per_share <= 0) { ElMessage.warning("请输入每股股利"); return }
  ddmLoading.value = true
  try {
    const { data } = await advancedApi.ddmValuation({ ...ddmForm })
    ddmResult.value = data
  } catch (e: any) { ElMessage.error(e.response?.data?.detail || "计算失败") }
  ddmLoading.value = false
}

// 筹码分布
const chipLoading = ref(false)
const chipCode = ref("")
const chipResult = ref<any>(null)
const runChip = async () => {
  if (!chipCode.value.trim()) { ElMessage.warning("请输入股票代码"); return }
  chipLoading.value = true
  try {
    const { data } = await advancedApi.chipDistribution(chipCode.value.trim())
    chipResult.value = data
  } catch (e: any) { ElMessage.error(e.response?.data?.detail || "分析失败") }
  chipLoading.value = false
}

// 可转债
const cbLoading = ref(false)
const cbKeyword = ref("")
const cbSort = ref("溢价率")
const cbonds = ref<any[]>([])
const loadCB = async () => {
  cbLoading.value = true
  try {
    const { data } = await advancedApi.convertibleBonds(cbKeyword.value || undefined, cbSort.value)
    cbonds.value = data.bonds || []
  } catch { ElMessage.error("加载可转债数据失败"); cbonds.value = [] }
  cbLoading.value = false
}

// ETF
const etfLoading = ref(false)
const etfKeyword = ref("")
const etfType = ref("all")
const etfSort = ref("成交额")
const etfs = ref<any[]>([])
const loadETF = async () => {
  etfLoading.value = true
  try {
    const { data } = await advancedApi.etfData(etfKeyword.value || undefined, etfType.value, etfSort.value)
    etfs.value = data.etfs || []
  } catch { ElMessage.error("加载ETF数据失败"); etfs.value = [] }
  etfLoading.value = false
}

onMounted(() => {
  loadCB()
  loadETF()
})
</script>

<style scoped>
.aa-page { display: flex; flex-direction: column; }
.tab-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
.card-glass { background: var(--card-bg); border-radius: var(--radius); padding: 14px; box-shadow: var(--shadow-sm); margin-bottom: 8px; }
.card-title { display: flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 600; color: var(--text-primary); margin-bottom: 10px; }
.sub-title { font-size: 12px; font-weight: 600; color: var(--text-secondary); margin-bottom: 4px; }
.valuation-big { text-align: center; padding: 16px; background: linear-gradient(135deg, #1e3a5f, #2d5a8e); border-radius: 12px; color: #fff; margin-bottom: 8px; }
.valuation-big .val-label { display: block; font-size: 12px; opacity: 0.8; margin-bottom: 4px; }
.valuation-big .val-number { font-size: 42px; font-weight: 800; }
.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
.chip-stats { display: flex; flex-direction: column; gap: 6px; }
.chip-stat-row { display: flex; justify-content: space-between; font-size: 13px; }
.chip-stat-row span { color: var(--text-secondary); }
.level-item { font-size: 13px; padding: 2px 0; }
</style>
