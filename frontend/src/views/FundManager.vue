<template>
  <div class="fm-dashboard">
    <!-- 顶部状态栏 -->
    <el-row :gutter="12" class="fm-top-bar">
      <el-col :span="6">
        <div class="stat-mini" :class="'risk-'+briefing.risk_level" @click="loadBriefing(true)" title="点击刷新">
          <span class="stat-label">市场风险</span>
          <b>{{ riskLabel(briefing.risk_level) }}</b>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-mini" @click="loadBriefing(true)" title="点击刷新">
          <span class="stat-label">涨停/跌停</span>
          <b><span class="up">{{ briefing.anomalies_summary?.limit_up || 0 }}</span> / <span class="down">{{ briefing.anomalies_summary?.limit_down || 0 }}</span></b>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-mini">
          <span class="stat-label">宏观环境</span>
          <b>{{ macroLabel(briefing.macro_condition) }}</b>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="stat-mini">
          <span class="stat-label">执行模式</span>
          <b :class="execMode.mode === 'full_auto' ? 'up' : ''">{{ modeLabel(execMode.mode) }}</b>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="12" style="flex:1;min-height:0">
      <!-- 左侧：AI对话主界面 -->
      <el-col :span="14" style="height:100%;display:flex;flex-direction:column">
        <div class="card-glass chat-main">
          <div class="card-title">
            <el-icon><ChatDotRound /></el-icon> AI基金经理
            <el-tag v-if="aiAvailable" size="small" type="success" effect="dark">DeepSeek</el-tag>
            <el-tag v-else size="small" type="info">离线模式</el-tag>
          </div>
          <div class="chat-msgs" ref="chatRef">
            <div class="chat-welcome" v-if="!chatMsgs.length">
              <div class="welcome-icon">🤖</div>
              <h3>我是你的AI基金经理</h3>
              <p>可以帮你：分析股票 · 诊断持仓 · 制定策略 · 解读市场</p>
              <div class="quick-actions">
                <el-button size="small" @click="quickAsk('今天市场怎么样？')">今日市场概览</el-button>
                <el-button size="small" @click="quickAsk('帮我推荐几只值得关注的股票')">推荐股票</el-button>
                <el-button size="small" @click="quickAsk('当前风险应该怎么控制仓位？')">风控建议</el-button>
                <el-button size="small" @click="quickAsk('分析一下最近的热点板块')">热点板块</el-button>
              </div>
            </div>
            <div v-for="(m,i) in chatMsgs" :key="i" :class="['chat-msg', m.role]">
              <div class="chat-bubble">{{ m.content }}</div>
            </div>
            <div v-if="chatting" class="chat-msg ai"><div class="chat-bubble typing">思考中...</div></div>
          </div>
          <div class="chat-input-row">
            <el-input v-model="chatInput" placeholder="问AI基金经理任何问题..." @keyup.enter="sendChat" :disabled="chatting" size="large" />
            <el-button type="primary" @click="sendChat" :loading="chatting" size="large">发送</el-button>
          </div>
        </div>
      </el-col>

      <!-- 右侧：功能面板 -->
      <el-col :span="10" style="height:100%;overflow-y:auto">
        <!-- 股票分析 -->
        <div class="card-glass" style="margin-bottom:10px">
          <div class="card-title"><el-icon><Aim /></el-icon> 快速分析</div>
          <el-input v-model="quickCode" placeholder="输入代码如 000001" size="small" style="margin-bottom:8px" @keyup.enter="quickAnalyze">
            <template #prepend>
              <el-select v-model="quickMarket" size="small" style="width:75px">
                <el-option label="A股" value="A" />
                <el-option label="美股" value="US" />
                <el-option label="港股" value="HK" />
              </el-select>
            </template>
            <template #append>
              <el-button @click="quickAnalyze" :loading="analyzing">分析</el-button>
            </template>
          </el-input>
          <div v-if="quickResult" class="quick-result">
            <div class="result-header">
              <b>{{ quickResult.name || quickResult.code }}</b>
              <span class="score-badge" :style="{color: scoreColor(quickResult.composite_score)}">{{ quickResult.composite_score }}分</span>
              <el-tag :type="signalTag(quickResult.signal)" size="small">{{ signalLabel(quickResult.signal) }}</el-tag>
            </div>
            <div class="score-bars">
              <div class="sbar"><span>基本面</span><el-progress :percentage="quickResult.scores?.fundamental?.score||50" :stroke-width="6" :color="barC(quickResult.scores?.fundamental?.score||50)" /></div>
              <div class="sbar"><span>技术面</span><el-progress :percentage="quickResult.scores?.technical?.score||50" :stroke-width="6" :color="barC(quickResult.scores?.technical?.score||50)" /></div>
              <div class="sbar"><span>消息面</span><el-progress :percentage="quickResult.scores?.news?.score||50" :stroke-width="6" :color="barC(quickResult.scores?.news?.score||50)" /></div>
              <div class="sbar"><span>宏观面</span><el-progress :percentage="quickResult.scores?.macro?.score||50" :stroke-width="6" :color="barC(quickResult.scores?.macro?.score||50)" /></div>
            </div>
          </div>
        </div>

        <!-- 工作流快捷操作 -->
        <div class="card-glass" style="margin-bottom:10px">
          <div class="card-title"><el-icon><Clock /></el-icon> 每日工作流</div>
          <div class="wf-btns">
            <el-button size="small" @click="runWf('pre-market')" :loading="wfLoading==='pre-market'">盘前简报</el-button>
            <el-button size="small" @click="runWf('open')" :loading="wfLoading==='open'">开盘监控</el-button>
            <el-button size="small" @click="runWf('midday')" :loading="wfLoading==='midday'">午盘分析</el-button>
            <el-button size="small" @click="runWf('close')" :loading="wfLoading==='close'">收盘分析</el-button>
            <el-button size="small" type="primary" @click="runWf('evening')" :loading="wfLoading==='evening'">晚间报告</el-button>
          </div>
        </div>

        <!-- 股票池 -->
        <div class="card-glass" style="margin-bottom:10px">
          <div class="card-title"><el-icon><List /></el-icon> 股票池
            <span style="font-size:11px;color:var(--text-muted);margin-left:4px">核心{{pools.summary?.core||0}} 观察{{pools.summary?.watch||0}}</span>
          </div>
          <div v-if="pools.core?.length" class="pool-mini">
            <div v-for="s in pools.core.slice(0,5)" :key="s.code" class="pool-row">
              <span><b>{{ s.code }}</b> {{ s.name }}</span>
              <el-tag size="small" :type="s.score>=70?'danger':s.score>=50?'warning':'info'">{{ s.score }}分</el-tag>
            </div>
          </div>
          <el-empty v-else :image-size="30" description="评分后自动入池" />
        </div>

        <!-- 执行模式 -->
        <div class="card-glass">
          <div class="card-title"><el-icon><Switch /></el-icon> 自动执行模式</div>
          <el-radio-group v-model="execMode.mode" @change="saveMode" size="small">
            <el-radio-button value="suggestion">仅建议</el-radio-button>
            <el-radio-button value="semi_auto">半自动</el-radio-button>
            <el-radio-button value="full_auto">全自动</el-radio-button>
          </el-radio-group>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, nextTick } from "vue"
import { Aim, Clock, Switch, ChatDotRound, List } from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { fundmanagerApi } from "../api"

// ─── AI对话 ───
const chatInput = ref("")
const chatMsgs = ref<Array<{role:string;content:string}>>([])
const chatting = ref(false)
const chatRef = ref<HTMLElement>()
const aiAvailable = ref(false)

const sendChat = async () => {
  const msg = chatInput.value.trim()
  if (!msg || chatting.value) return
  chatMsgs.value.push({ role: "user", content: msg })
  chatInput.value = ""
  chatting.value = true
  try {
    const { data } = await fundmanagerApi.aiChat(msg)
    chatMsgs.value.push({ role: "ai", content: data.reply || "AI服务暂不可用" })
  } catch {
    chatMsgs.value.push({ role: "ai", content: "AI服务未配置。请在「AI分析」页面设置DeepSeek API Key后使用。" })
  }
  chatting.value = false
  nextTick(() => { if (chatRef.value) chatRef.value.scrollTop = chatRef.value.scrollHeight })
}

const quickAsk = (q: string) => { chatInput.value = q; sendChat() }

// ─── 顶部状态 ───
const briefing = ref<any>({})
const loadingBrief = ref(false)

const riskLabel = (lvl?: string) => ({ high: "高风险", medium: "中风险", low: "低风险" }[lvl || "low"] || "--")
const macroLabel = (cond?: string) => ({ favorable: "有利", neutral: "中性", unfavorable: "不利" }[cond || "neutral"] || "--")
const modeLabel = (m?: string) => ({ suggestion: "仅建议", semi_auto: "半自动", full_auto: "全自动" }[m || "suggestion"])

const loadBriefing = async (force = false) => {
  loadingBrief.value = true
  try {
    const { data } = await fundmanagerApi.getBriefing()
    briefing.value = data
  } catch { ElMessage.error("加载市场简报失败") }
  loadingBrief.value = false
}

// ─── 快速分析 ───
const quickCode = ref("")
const quickMarket = ref("A")
const analyzing = ref(false)
const quickResult = ref<any>(null)

const signalLabel = (s: string) => ({ strong_buy:"强烈买入", buy:"买入", hold:"持有", reduce:"减持", sell:"卖出" }[s]||"--")
const signalTag = (s: string) => s==="strong_buy"||s==="buy"?"danger":s==="hold"?"warning":s==="reduce"?"":"info"
const scoreColor = (v: number) => v>=70?"#ef4444":v>=50?"#eab308":"#22c55e"
const barC = (v: number) => v>=70?"#22c55e":v>=50?"#eab308":"#ef4444"

const quickAnalyze = async () => {
  if (!quickCode.value.trim()) { ElMessage.warning("输入股票代码"); return }
  analyzing.value = true
  try {
    const { data } = await fundmanagerApi.scoreStock({ code: quickCode.value.trim(), name: "", market: quickMarket.value })
    quickResult.value = data
  } catch { ElMessage.error("分析失败") }
  analyzing.value = false
}

// ─── 工作流 ───
const wfLoading = ref("")
const wfMap: Record<string, () => Promise<any>> = {
  "pre-market": () => fundmanagerApi.getPreMarket(),
  "open": () => fundmanagerApi.getOpenMonitoring(),
  "midday": () => fundmanagerApi.getMidday(),
  "close": () => fundmanagerApi.getClose(),
  "evening": () => fundmanagerApi.getEvening(),
}

const runWf = async (key: string) => {
  wfLoading.value = key
  try {
    const { data } = await (wfMap[key]())
    ElMessage.success(`${{["pre-market"]:"盘前简报",open:"开盘监控",midday:"午盘分析",close:"收盘分析",evening:"晚间报告"}[key]} 完成`)
  } catch { ElMessage.error("执行失败") }
  wfLoading.value = ""
}

// ─── 股票池 & 模式 ───
const pools = ref<any>({ core:[], watch:[], eliminated:[], summary:{} })
const execMode = reactive({ mode: "suggestion", max_position_ratio: 0.8, max_single_ratio: 0.25, max_drawdown_limit: 0.15, max_daily_loss: 0.05 })

const loadPools = async () => { try { const { data } = await fundmanagerApi.getPools(); pools.value = data } catch { ElMessage.error("加载股票池失败") } }
const loadExecMode = async () => { try { const { data } = await fundmanagerApi.getExecMode(); Object.assign(execMode, data) } catch { ElMessage.error("加载执行模式失败") } }

const saveMode = async () => {
  try {
    await fundmanagerApi.setExecMode({ mode: execMode.mode })
    ElMessage.success(`已切换为${modeLabel(execMode.mode)}`)
  } catch {}
}

// init - 只加载轻量数据
onMounted(async () => {
  loadBriefing()
  loadPools()
  loadExecMode()
  // 检查AI可用性
  try { const { data } = await (await import("../api")).aiApi.getStatus(); aiAvailable.value = data.available } catch {}
})
</script>

<style scoped>
.fm-dashboard { display: flex; flex-direction: column; height: calc(100vh - 120px); gap: 10px; }
.fm-top-bar { flex-shrink: 0; }
.stat-mini {
  background: var(--card-bg); border-radius: var(--radius); padding: 12px 16px;
  box-shadow: var(--shadow-sm); cursor: pointer; transition: all 0.2s;
}
.stat-mini:hover { box-shadow: var(--shadow-md); }
.stat-mini.risk-low { border-left: 3px solid #22c55e; }
.stat-mini.risk-medium { border-left: 3px solid #eab308; }
.stat-mini.risk-high { border-left: 3px solid #ef4444; }
.stat-label { font-size: 12px; color: var(--text-muted); display: block; }
.stat-mini b { font-size: 18px; }
.up { color: #ef4444; }
.down { color: #22c55e; }

/* AI对话 */
.chat-main { flex: 1; display: flex; flex-direction: column; min-height: 400px; }
.chat-msgs { flex: 1; overflow-y: auto; padding: 8px 0; display: flex; flex-direction: column; gap: 8px; }
.chat-welcome { text-align: center; padding: 30px 20px; }
.welcome-icon { font-size: 48px; margin-bottom: 10px; }
.chat-welcome h3 { font-size: 18px; margin: 0 0 6px; }
.chat-welcome p { color: var(--text-secondary); font-size: 13px; margin: 0 0 16px; }
.quick-actions { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; }
.chat-msg { display: flex; }
.chat-msg.user { justify-content: flex-end; }
.chat-msg.ai { justify-content: flex-start; }
.chat-bubble { max-width: 85%; padding: 10px 14px; border-radius: 12px; font-size: 13px; line-height: 1.6; word-break: break-word; }
.chat-msg.user .chat-bubble { background: var(--primary); color: #fff; border-bottom-right-radius: 4px; }
.chat-msg.ai .chat-bubble { background: rgba(30,58,95,0.06); border-bottom-left-radius: 4px; }
.typing { color: var(--text-muted); font-style: italic; }
.chat-input-row { display: flex; gap: 8px; padding-top: 8px; border-top: 1px solid var(--border-color); }

/* 快速分析 */
.quick-result { margin-top: 8px; }
.result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 6px; }
.score-badge { font-size: 28px; font-weight: 800; }
.score-bars { display: flex; flex-direction: column; gap: 4px; }
.sbar { display: flex; align-items: center; gap: 6px; font-size: 12px; }
.sbar span { width: 50px; text-align: right; color: var(--text-secondary); }
.sbar .el-progress { flex: 1; }

/* 工作流 */
.wf-btns { display: flex; flex-wrap: wrap; gap: 6px; }

/* 股票池 */
.pool-mini { display: flex; flex-direction: column; }
.pool-row { display: flex; justify-content: space-between; align-items: center; padding: 4px 0; font-size: 13px; border-bottom: 1px solid var(--border-color); }

/* 通用 */
.card-glass { background: var(--card-bg); border-radius: var(--radius); padding: 14px; box-shadow: var(--shadow-sm); }
.card-title { display: flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 600; margin-bottom: 8px; color: var(--text-primary); }
</style>
