<template>
  <div class="md-page">
    <el-tabs v-model="activeTab" type="border-card">
      <!-- 融资融券 -->
      <el-tab-pane label="融资融券" name="margin">
        <div class="tab-toolbar">
          <el-button size="small" @click="loadMargin" :loading="marginLoading">刷新</el-button>
          <span class="tab-desc">沪市融资融券余额（亿元）</span>
        </div>
        <el-table :data="marginStocks" size="small" max-height="400" stripe v-loading="marginLoading">
          <el-table-column prop="date" label="日期" width="110" />
          <el-table-column prop="margin_balance" label="融资余额(亿)" width="130" sortable>
            <template #default="{ row }">{{ (row.margin_balance / 1e8).toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="margin_buy" label="融资买入额(亿)" width="130" sortable>
            <template #default="{ row }">{{ (row.margin_buy / 1e8).toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="short_amount" label="融券余额(亿)" width="130" sortable>
            <template #default="{ row }">{{ (row.short_amount / 1e8).toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="short_sell" label="融券卖出量(万)" width="130" sortable>
            <template #default="{ row }">{{ (row.short_sell / 1e4).toFixed(0) }}</template>
          </el-table-column>
          <el-table-column prop="total_balance" label="两融余额(亿)" width="130" sortable>
            <template #default="{ row }">{{ (row.total_balance / 1e8).toFixed(2) }}</template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!marginLoading && !marginStocks.length" description="暂无融资融券数据" :image-size="50" />
      </el-tab-pane>

      <!-- 股东户数 -->
      <el-tab-pane label="股东户数" name="shareholders">
        <div class="tab-toolbar">
          <el-input v-model="shCode" placeholder="输入代码如 000001" size="small" style="width:150px" @keyup.enter="loadShareholders" />
          <el-button size="small" type="primary" @click="loadShareholders" :loading="shLoading">查询</el-button>
        </div>
        <div v-if="shResult" class="sh-result">
          <div class="result-header">
            <b>{{ shResult.code }}</b>
            <el-tag :type="shResult.trend === '集中' ? 'danger' : shResult.trend === '分散' ? 'success' : 'info'" size="small">
              {{ shResult.trend }}({{ shResult.change_pct > 0 ? '+' : '' }}{{ shResult.change_pct }}%)
            </el-tag>
            <span class="tab-desc">筹码集中度趋势</span>
          </div>
          <el-table :data="shResult.history" size="small" max-height="300" stripe>
            <el-table-column prop="date" label="日期" width="120" />
            <el-table-column prop="shareholders" label="股东户数" width="120" sortable />
            <el-table-column prop="avg_hold" label="户均持股" width="100" sortable />
            <el-table-column prop="change_ratio" label="环比变化%" width="100">
              <template #default="{ row }">
                <span :class="row.change_ratio < 0 ? 'text-up' : 'text-down'">{{ row.change_ratio > 0 ? '+' : '' }}{{ row.change_ratio }}%</span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-tab-pane>

      <!-- 限售解禁 -->
      <el-tab-pane label="限售解禁" name="lockup">
        <div class="tab-toolbar">
          <span class="tab-desc">未来</span>
          <el-input-number v-model="lockupDays" :min="7" :max="365" :step="7" size="small" style="width:100px" />
          <span class="tab-desc">天解禁，总市值 <b>{{ fmtNum(totalLockupValue / 1e8) }}</b> 亿</span>
          <el-button size="small" @click="loadLockup" :loading="lockupLoading">刷新</el-button>
        </div>
        <el-table :data="lockupList" size="small" max-height="400" stripe v-loading="lockupLoading">
          <el-table-column prop="date" label="解禁日期" width="120" sortable />
          <el-table-column prop="stock_count" label="解禁家数" width="90" sortable />
          <el-table-column prop="unlock_value" label="解禁市值(亿)" width="130" sortable>
            <template #default="{ row }">{{ (row.unlock_value / 1e8).toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="actual_shares" label="实际解禁数量(亿股)" width="150" sortable>
            <template #default="{ row }">{{ (row.actual_shares / 1e8).toFixed(2) }}</template>
          </el-table-column>
          <el-table-column prop="index_level" label="沪深300" width="100">
            <template #default="{ row }">{{ row.index_level?.toFixed(0) }}</template>
          </el-table-column>
          <el-table-column prop="index_change" label="300涨跌幅%" width="100">
            <template #default="{ row }">{{ row.index_change > 0 ? '+' : '' }}{{ row.index_change?.toFixed(2) }}%</template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!lockupLoading && !lockupList.length" description="暂无解禁数据" :image-size="50" />
      </el-tab-pane>

      <!-- 大宗交易 -->
      <el-tab-pane label="大宗交易" name="block">
        <div class="tab-toolbar">
          <el-date-picker v-model="blockDate" type="date" placeholder="选择日期" size="small" style="width:150px" value-format="YYYYMMDD" />
          <el-button size="small" type="primary" @click="loadBlockTrades" :loading="blockLoading">查询</el-button>
        </div>
        <el-table :data="blockTrades" size="small" max-height="400" stripe v-loading="blockLoading">
          <el-table-column prop="code" label="代码" width="90" />
          <el-table-column prop="name" label="名称" width="100" />
          <el-table-column prop="price" label="成交价" width="80" />
          <el-table-column prop="close_price" label="收盘价" width="80" />
          <el-table-column prop="volume" label="成交量(万)" width="100">
            <template #default="{ row }">{{ (row.volume / 1e4).toFixed(1) }}</template>
          </el-table-column>
          <el-table-column prop="amount" label="成交额(万)" width="110" sortable>
            <template #default="{ row }">{{ (row.amount / 1e4).toFixed(1) }}</template>
          </el-table-column>
          <el-table-column prop="premium" label="折溢率" width="90">
            <template #default="{ row }">
              <span :class="row.premium > 0 ? 'text-up' : 'text-down'">{{ (row.premium * 100).toFixed(2) }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="trades_count" label="成交笔数" width="80" />
          <el-table-column prop="change_pct" label="涨跌幅%" width="90">
            <template #default="{ row }">{{ row.change_pct > 0 ? '+' : '' }}{{ row.change_pct?.toFixed(2) }}%</template>
          </el-table-column>
        </el-table>
        <el-empty v-if="!blockLoading && !blockTrades.length" description="暂无大宗交易数据" :image-size="50" />
      </el-tab-pane>

      <!-- 分红送转 -->
      <el-tab-pane label="分红送转" name="dividends">
        <div class="tab-toolbar">
          <el-input v-model="divCode" placeholder="代码(可选)" size="small" style="width:140px" />
          <el-button size="small" type="primary" @click="loadDividends" :loading="divLoading">查询</el-button>
        </div>
        <el-table :data="dividends" size="small" max-height="400" stripe v-loading="divLoading">
          <el-table-column prop="code" label="代码" width="90" />
          <el-table-column prop="name" label="名称" width="100" />
          <el-table-column prop="ex_date" label="除权日" width="100" />
          <el-table-column prop="record_date" label="股权登记日" width="110" />
          <el-table-column prop="cash_div" label="每股派息" width="90" />
          <el-table-column prop="bonus_ratio" label="送股比例" width="90" />
          <el-table-column prop="transfer_ratio" label="转增比例" width="90" />
          <el-table-column prop="dividend_type" label="分红类型" width="90" />
          <el-table-column prop="description" label="说明" min-width="160" />
        </el-table>
        <el-empty v-if="!divLoading && !dividends.length" description="暂无分红数据" :image-size="50" />
      </el-tab-pane>

      <!-- 概念板块 -->
      <el-tab-pane label="概念板块" name="concept">
        <el-row :gutter="12">
          <el-col :span="8">
            <div class="card-glass" style="margin-bottom:8px">
              <div class="card-title">板块排行</div>
              <el-table :data="conceptBoards" size="small" max-height="450" stripe v-loading="boardLoading"
                @row-click="selectBoard" highlight-current-row>
                <el-table-column prop="name" label="板块" width="100" />
                <el-table-column prop="change" label="涨跌幅%" width="90" sortable>
                  <template #default="{ row }">
                    <span :class="row.change >= 0 ? 'text-up' : 'text-down'">{{ row.change >= 0 ? '+' : '' }}{{ row.change }}%</span>
                  </template>
                </el-table-column>
                <el-table-column prop="leading_stock" label="领涨股" width="90" />
              </el-table>
            </div>
          </el-col>
          <el-col :span="16">
            <div class="card-glass">
              <div class="card-title">{{ selectedBoard ? selectedBoard.name + ' - 成分股' : '点击板块查看成分股' }}</div>
              <el-table :data="boardStocks" size="small" max-height="450" stripe v-loading="stockLoading">
                <el-table-column prop="code" label="代码" width="90" />
                <el-table-column prop="name" label="名称" width="100" />
                <el-table-column prop="price" label="最新价" width="90" />
                <el-table-column prop="change" label="涨跌幅%" width="90" sortable>
                  <template #default="{ row }">
                    <span :class="row.change >= 0 ? 'text-up' : 'text-down'">{{ row.change >= 0 ? '+' : '' }}{{ row.change }}%</span>
                  </template>
                </el-table-column>
                <el-table-column prop="volume" label="成交量" width="100" />
              </el-table>
            </div>
          </el-col>
        </el-row>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from "vue"
import { ElMessage } from "element-plus"
import { marketdataApi } from "../api"

const activeTab = ref("margin")

// 融资融券
const marginLoading = ref(false)
const marginStocks = ref<any[]>([])
const loadMargin = async () => {
  marginLoading.value = true
  try {
    const { data } = await marketdataApi.getMarginTrading()
    marginStocks.value = data.sh_market || data.data || []
  } catch { ElMessage.error("加载融资融券数据失败"); marginStocks.value = [] }
  marginLoading.value = false
}

// 股东户数
const shLoading = ref(false)
const shCode = ref("")
const shResult = ref<any>(null)
const loadShareholders = async () => {
  if (!shCode.value.trim()) { ElMessage.warning("请输入股票代码"); return }
  shLoading.value = true
  try {
    const { data } = await marketdataApi.getShareholders(shCode.value.trim())
    shResult.value = data
  } catch { ElMessage.error("查询失败"); shResult.value = null }
  shLoading.value = false
}

// 限售解禁
const lockupLoading = ref(false)
const lockupDays = ref(30)
const lockupList = ref<any[]>([])
const totalLockupValue = ref(0)
const loadLockup = async () => {
  lockupLoading.value = true
  try {
    const { data } = await marketdataApi.getLockupExpiry(lockupDays.value)
    lockupList.value = data.upcoming || []
    totalLockupValue.value = data.total_value || 0
    if (data.error) ElMessage.warning(data.error)
  } catch { lockupList.value = []; ElMessage.error("加载限售解禁数据失败") }
  lockupLoading.value = false
}

// 大宗交易
const blockLoading = ref(false)
const blockDate = ref("")
const blockTrades = ref<any[]>([])
const loadBlockTrades = async () => {
  blockLoading.value = true
  try {
    const { data } = await marketdataApi.getBlockTrades(blockDate.value || undefined)
    blockTrades.value = data.trades || []
  } catch { blockTrades.value = []; ElMessage.error("加载大宗交易数据失败") }
  blockLoading.value = false
}

// 分红送转
const divLoading = ref(false)
const divCode = ref("")
const dividends = ref<any[]>([])
const loadDividends = async () => {
  divLoading.value = true
  try {
    const { data } = await marketdataApi.getDividends(divCode.value.trim() || undefined)
    dividends.value = data.dividends || []
  } catch { dividends.value = []; ElMessage.error("加载分红数据失败") }
  divLoading.value = false
}

// 概念板块
const boardLoading = ref(false)
const stockLoading = ref(false)
const conceptBoards = ref<any[]>([])
const selectedBoard = ref<any>(null)
const boardStocks = ref<any[]>([])
const loadBoards = async () => {
  boardLoading.value = true
  try {
    const { data } = await marketdataApi.getConceptBoards()
    conceptBoards.value = data.boards || []
  } catch { conceptBoards.value = []; ElMessage.error("加载概念板块失败") }
  boardLoading.value = false
}
const selectBoard = async (board: any) => {
  selectedBoard.value = board
  stockLoading.value = true
  try {
    const { data } = await marketdataApi.getConceptBoardStocks(board.code)
    boardStocks.value = data.stocks || []
  } catch { boardStocks.value = []; ElMessage.error("加载板块成分股失败") }
  stockLoading.value = false
}

const fmtNum = (v: number) => (v != null ? v.toFixed(1) : "0")

onMounted(() => {
  loadMargin()
  loadLockup()
  loadBoards()
})
</script>

<style scoped>
.md-page { display: flex; flex-direction: column; }
.tab-toolbar { display: flex; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
.tab-desc { font-size: 12px; color: var(--text-secondary); }
.sh-result { margin-top: 8px; }
.sh-result .result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; }
.text-up { color: #ef4444; font-weight: 600; }
.text-down { color: #22c55e; font-weight: 600; }
.card-glass { background: var(--card-bg); border-radius: var(--radius); padding: 12px; box-shadow: var(--shadow-sm); }
.card-title { font-size: 13px; font-weight: 600; color: var(--text-primary); margin-bottom: 8px; }
</style>
