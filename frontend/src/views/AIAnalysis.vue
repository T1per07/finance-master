<template>
  <div class="ai-analysis">
    <el-row :gutter="20" style="height: 100%">
      <!-- 左侧：对话区 -->
      <el-col :span="14">
        <el-card class="chat-card" shadow="never">
          <template #header>
            <div class="card-header">
              <el-icon><ChatDotRound /></el-icon>
              <span>AI 金融助手</span>
              <el-tag v-if="aiAvailable" type="success" size="small" effect="dark">在线</el-tag>
              <el-tag v-else type="info" size="small">未连接</el-tag>
            </div>
          </template>

          <div class="chat-messages" ref="chatBox">
            <div v-if="messages.length === 0" class="chat-welcome">
              <el-icon :size="40" color="#cbd5e1"><ChatLineSquare /></el-icon>
              <p>财智通AI，您的智能投资顾问</p>
              <div class="quick-actions">
                <el-button v-for="q in quickQuestions" :key="q" size="small" plain @click="sendMessage(q)">
                  {{ q }}
                </el-button>
              </div>
            </div>

            <div v-for="(msg, idx) in messages" :key="idx" class="chat-message" :class="msg.role">
              <div class="msg-avatar">
                <el-avatar v-if="msg.role === 'user'" :size="32" icon="UserFilled" />
                <el-avatar v-else :size="32" src="/logo.jpg" />
              </div>
              <div class="msg-content">
                <div class="msg-text" v-html="renderMsg(msg)"></div>
                <div class="msg-time">{{ msg.time }}</div>
              </div>
            </div>
            <div v-if="streaming" class="chat-message assistant">
              <div class="msg-avatar"><el-avatar :size="32" src="/logo.jpg" /></div>
              <div class="msg-content">
                <div class="msg-text streaming-text">{{ streamingText }}<span class="cursor">|</span></div>
              </div>
            </div>
          </div>

          <div class="chat-input-area">
            <el-input
              v-model="inputText"
              type="textarea"
              :rows="2"
              placeholder="输入金融问题..."
              :disabled="!aiAvailable || streaming"
              @keydown.enter.exact="handleEnter"
            />
            <div class="input-actions">
              <el-button type="primary" :disabled="!inputText.trim() || streaming" @click="sendMessage()" :loading="streaming">
                <el-icon><Promotion /></el-icon> 发送
              </el-button>
              <el-button @click="clearChat" :disabled="streaming">清空</el-button>
            </div>
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：工具面板 -->
      <el-col :span="10">
        <div class="right-panels">
          <!-- 未配置时显示 -->
          <el-card class="config-card" shadow="never" v-if="!aiAvailable">
            <template #header>
              <div class="card-header"><el-icon><Setting /></el-icon><span>连接AI</span></div>
            </template>
            <el-input v-model="apiKey" type="password" placeholder="DeepSeek API Key (sk-...)" show-password>
              <template #prepend>Key</template>
            </el-input>
            <el-button type="primary" :loading="configuring" @click="configureAI" style="margin-top: 10px; width: 100%">
              连接
            </el-button>
            <p class="hint">前往 platform.deepseek.com 获取密钥</p>
          </el-card>

          <!-- 个股AI分析（接入真实数据） -->
          <el-card class="tool-card" shadow="never">
            <template #header>
              <div class="card-header"><el-icon><MagicStick /></el-icon><span>个股AI分析</span></div>
            </template>
            <el-form :model="stockForm" label-width="70px" size="small">
              <el-form-item label="代码"><el-input v-model="stockForm.code" placeholder="600519" /></el-form-item>
              <el-form-item label="名称"><el-input v-model="stockForm.name" placeholder="贵州茅台" /></el-form-item>
              <el-form-item label="市场">
                <el-select v-model="stockForm.market" style="width:100%">
                  <el-option label="A股" value="A" /><el-option label="美股" value="US" /><el-option label="港股" value="HK" />
                </el-select>
              </el-form-item>
              <el-form-item>
                <el-button type="primary" :loading="analyzing" :disabled="!aiAvailable || !stockForm.code" @click="runQuickAnalysis" style="width:100%">
                  获取实时数据并AI分析
                </el-button>
              </el-form-item>
            </el-form>
          </el-card>

          <!-- 持股分析（读取监控列表真实数据） -->
          <el-card class="tool-card" shadow="never">
            <template #header>
              <div class="card-header"><el-icon><TrendCharts /></el-icon><span>持仓分析</span></div>
            </template>
            <p style="font-size:12px;color:var(--text-secondary);margin-bottom:10px">
              自动读取监控列表，获取每只股票实时行情，AI给出持股建议
            </p>
            <el-button type="success" :loading="reportGenerating" :disabled="!aiAvailable" @click="runPortfolioAnalysis" style="width:100%">
              AI分析我的持仓
            </el-button>
            <div v-if="reportResult" style="margin-top:12px;padding:12px;background:#f8fafc;border-radius:8px">
              <p style="font-weight:600;margin-bottom:6px">{{ reportResult.title }}</p>
              <p style="font-size:13px;color:var(--text-secondary)">{{ reportResult.summary }}</p>
              <div v-if="reportResult.portfolio_analysis?.length" style="margin-top:8px">
                <div v-for="item in reportResult.portfolio_analysis" :key="item.stock" style="display:flex;align-items:center;gap:8px;padding:4px 0;font-size:13px">
                  <b>{{ item.stock }}</b>
                  <el-tag :type="item.action==='增持'?'success':item.action==='减持'?'danger':'info'" size="small">{{ item.action }}</el-tag>
                  <span style="color:var(--text-secondary);flex:1">{{ item.analysis }}</span>
                </div>
              </div>
              <div v-if="reportResult.suggestions?.length" style="margin-top:6px">
                <p v-for="s in reportResult.suggestions" :key="s" style="font-size:12px;color:var(--primary)">• {{ s }}</p>
              </div>
            </div>
          </el-card>

          <!-- 分析结果 -->
          <el-card class="result-card" shadow="never" v-if="analysisResult">
            <template #header>
              <div class="card-header">
                <span>{{ analysisResult.stock_name || '分析结果' }}</span>
                <el-tag v-if="analysisResult.strength_score" :type="scoreType(analysisResult.strength_score)" size="small">
                  {{ analysisResult.strength_score }}/10
                </el-tag>
              </div>
            </template>
            <p class="result-summary">{{ analysisResult.summary }}</p>
            <el-divider />
            <div class="result-grid">
              <div v-if="analysisResult.valuation_analysis"><b>估值</b><br/>{{ analysisResult.valuation_analysis }}</div>
              <div v-if="analysisResult.profitability_analysis"><b>盈利</b><br/>{{ analysisResult.profitability_analysis }}</div>
              <div v-if="analysisResult.risk_analysis"><b>风险</b><br/>{{ analysisResult.risk_analysis }}</div>
              <div v-if="analysisResult.technical_analysis"><b>技术</b><br/>{{ analysisResult.technical_analysis }}</div>
            </div>
            <div v-if="analysisResult.recommendations?.length" style="margin-top:8px">
              <p v-for="r in analysisResult.recommendations" :key="r" style="font-size:13px;color:var(--primary)">• {{ r }}</p>
            </div>
            <div v-if="analysisResult.risk_warnings?.length" style="margin-top:6px">
              <p v-for="w in analysisResult.risk_warnings" :key="w" style="font-size:12px;color:#ef4444">⚠ {{ w }}</p>
            </div>
          </el-card>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from "vue"
import {
  ChatDotRound, ChatLineSquare, Promotion, Setting,
  MagicStick, TrendCharts
} from "@element-plus/icons-vue"
import { ElMessage } from "element-plus"
import { aiApi, companyApi, analysisApi, schedulerApi } from "../api/index"

const apiKey = ref("")
const aiAvailable = ref(false)
const configuring = ref(false)
const inputText = ref("")
const streaming = ref(false)
const streamingText = ref("")
const analyzing = ref(false)
const reportGenerating = ref(false)
const chatBox = ref<HTMLElement>()
const messages = ref<Array<{ role: string; content: string; time: string }>>([])
const analysisResult = ref<any>(null)
const reportResult = ref<any>(null)
const watchedStocks = ref<Array<{ code: string; market: string; name: string }>>([])

const stockForm = ref({ code: "", name: "", market: "A" })

const quickQuestions = [
  "当前A股市场整体估值水平如何？",
  "如何判断一只股票是否值得长期持有？",
  "MACD金叉和死叉分别代表什么信号？",
  "什么是杜邦分析法？能帮我解释一下吗？"
]

const renderMsg = (msg: { role: string; content: string }) =>
  msg.content.replace(/\n/g, "<br>").replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>")

const scoreType = (s: number) => (s >= 7 ? "success" : s >= 4 ? "warning" : "danger")

const scrollToBottom = async () => {
  await nextTick()
  if (chatBox.value) chatBox.value.scrollTop = chatBox.value.scrollHeight
}

const handleEnter = (e: KeyboardEvent) => {
  if (!e.shiftKey) { e.preventDefault(); sendMessage() }
}

onMounted(async () => {
  try {
    const res = await aiApi.getStatus()
    aiAvailable.value = res.data?.available ?? false
  } catch { /* AI服务暂不可用 */ }
})

const configureAI = async () => {
  if (!apiKey.value.trim()) return ElMessage.warning("请输入API密钥")
  configuring.value = true
  try {
    await aiApi.configure(apiKey.value.trim())
    aiAvailable.value = true
    ElMessage.success("AI已连接")
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "连接失败")
  } finally { configuring.value = false }
}

// 构建实时市场上下文，注入每次AI对话
const buildMarketContext = async (): Promise<string> => {
  const parts: string[] = []
  try {
    // 大盘指数
    const idxRes = await companyApi.getIndices()
    const indices = idxRes.data.indices || []
    if (indices.length > 0) {
      parts.push("【当前大盘】")
      indices.forEach((i: any) => {
        const dir = i.change >= 0 ? "涨" : "跌"
        parts.push(`${i.name}: ${i.price} (${dir}${Math.abs(i.change)?.toFixed(2)}%)`)
      })
    }
  } catch { /* 大盘数据暂不可用 */ }
  try {
    // 用户持仓/监控
    const wRes = await schedulerApi.getWatched()
    const watched = wRes.data || []
    if (watched.length > 0) {
      parts.push("【用户监控列表】")
      watched.slice(0, 10).forEach((s: any) => {
        parts.push(`${s.name || s.code} (${s.market}/${s.code})`)
      })
    }
  } catch { /* 监控列表暂不可用 */ }
  return parts.join("\n")
}

const sendMessage = async (text?: string) => {
  const msg = text || inputText.value.trim()
  if (!msg || streaming.value) return

  const now = new Date().toLocaleTimeString("zh-CN")
  messages.value.push({ role: "user", content: msg, time: now })
  inputText.value = ""
  streaming.value = true
  streamingText.value = ""
  await scrollToBottom()

  try {
    const history = messages.value.slice(0, -1).map(m => ({ role: m.role, content: m.content }))
    const context = await buildMarketContext()
    const res = await fetch("/api/ai/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: msg, history, context })
    })

    const reader = res.body?.getReader()
    if (!reader) throw new Error("No reader")

    const decoder = new TextDecoder()
    let buffer = ""
    const fullContent: string[] = []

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
            fullContent.push(chunk)
            streamingText.value = fullContent.join("")
            await scrollToBottom()
          }
        }
      }
    }

    const full = fullContent.join("")
    messages.value.push({ role: "assistant", content: full, time: new Date().toLocaleTimeString("zh-CN") })
    streamingText.value = ""
  } catch (err: any) {
    if (!(err instanceof DOMException && err.name === 'AbortError')) {
      ElMessage.error("发送失败")
    }
    messages.value.push({ role: "assistant", content: "服务暂时不可用，请稍后重试。", time: new Date().toLocaleTimeString("zh-CN") })
  } finally {
    streaming.value = false
    await scrollToBottom()
  }
}

const clearChat = () => { messages.value = []; ElMessage.success("已清空") }

const runQuickAnalysis = async () => {
  if (!stockForm.value.code) return ElMessage.warning("请输入股票代码")
  analyzing.value = true
  analysisResult.value = null

  try {
    // 第1步：从后端获取真实数据
    let financialData: any = {}
    let priceData: any = {}
    let analysisData: any = null

    try {
      const [finRes, priceRes] = await Promise.all([
        companyApi.getFinancial(stockForm.value.market, stockForm.value.code),
        companyApi.getPrice(stockForm.value.market, stockForm.value.code)
      ])
      financialData = finRes.data
      priceData = priceRes.data
    } catch { /* 数据获取失败用空值 */ }

    // 第2步：尝试获取历史价格做技术分析
    let prices: number[] = []
    try {
      const histRes = await companyApi.getHistory(stockForm.value.market, stockForm.value.code, "daily", 60)
      prices = (histRes.data.data || []).map((d: any) => d.close)
    } catch { /* 历史价格不可用 */ }

    // 第3步：运行综合分析
    if (Object.keys(financialData).length > 0 || Object.keys(priceData).length > 0) {
      try {
        const compRes = await analysisApi.comprehensive({
          price: priceData.price || 0,
          pe_ttm: priceData.pe_ttm || null,
          pb: priceData.pb || null,
          eps: financialData.eps || 0,
          market_cap: priceData.market_cap || 0,
          revenue: financialData.revenue || 0,
          net_income: financialData.net_income || 0,
          avg_equity: financialData.total_equity || 0,
          avg_total_assets: financialData.total_assets || 0,
          total_liabilities: financialData.total_liabilities || 0,
          total_assets: financialData.total_assets || 0,
          current_assets: financialData.current_assets || 0,
          current_liabilities: financialData.current_liabilities || 0,
          prices: prices
        })
        analysisData = compRes.data
      } catch { /* 综合分析不可用 */ }
    }

    // 第4步：将真实数据发送给AI
    const res = await aiApi.analyze({
      stock_name: stockForm.value.name || priceData.name || stockForm.value.code,
      stock_code: stockForm.value.code,
      market: stockForm.value.market,
      financial_data: {
        实时价格: priceData.price,
        涨跌幅: priceData.change,
        市值: priceData.market_cap,
        EPS: financialData.eps,
        ROE: financialData.roe,
        毛利率: financialData.gross_margin,
        净利率: financialData.net_margin,
        营收: financialData.revenue,
        净利润: financialData.net_income,
        总资产: financialData.total_assets,
        总负债: financialData.total_liabilities,
        资产负债率: financialData.debt_ratio,
        流动比率: financialData.current_ratio,
        速动比率: financialData.quick_ratio,
      },
      analysis_results: analysisData ? {
        估值: analysisData.valuation,
        盈利: analysisData.profitability,
        偿债: analysisData.solvency,
        成长: analysisData.growth,
        ZScore: analysisData.z_score,
        技术信号: analysisData.technical?.signal,
      } : null
    })
    analysisResult.value = res.data
    if (res.data?.error) {
      ElMessage.warning(res.data.summary || res.data.error)
    } else {
      ElMessage.success("AI分析完成（基于实时数据）")
    }
  } catch (e: any) {
    ElMessage.error(e?.response?.data?.detail || "分析失败")
  } finally { analyzing.value = false }
}

// 持仓分析：读取监控列表，获取每只股票数据，让AI给出持股建议
const runPortfolioAnalysis = async () => {
  reportGenerating.value = true
  reportResult.value = null
  try {
    // 获取监控列表
    let watched: any[] = []
    try {
      const wRes = await schedulerApi.getWatched()
      watched = wRes.data || []
    } catch { /* 监控列表加载失败 */ }

    if (watched.length === 0) {
      ElMessage.warning("请先在「定时任务」页面添加监控股票")
      reportGenerating.value = false
      return
    }

    // 为每只股票获取实时数据
    const portfolio: any[] = []
    for (const stock of watched) {
      try {
        const [priceRes] = await Promise.all([
          companyApi.getPrice(stock.market || "A", stock.code)
        ])
        portfolio.push({
          code: stock.code,
          name: stock.name || "",
          market: stock.market || "A",
          price: priceRes.data.price,
          change: priceRes.data.change,
        })
      } catch {
        portfolio.push({ code: stock.code, name: stock.name || "", market: stock.market || "A" })
      }
    }

    // 发送给AI生成报告
    const res = await aiApi.report(portfolio, "weekly")
    reportResult.value = res.data
    if (res.data?.error) {
      ElMessage.warning(res.data.summary || res.data.error)
    } else {
      ElMessage.success("持仓分析完成")
    }
  } catch (e: any) {
    ElMessage.error("报告生成失败")
  } finally { reportGenerating.value = false }
}
</script>

<style scoped>
.ai-analysis { height: calc(100vh - 100px); }
.chat-card { height: 100%; display: flex; flex-direction: column; }
.chat-card :deep(.el-card__body) { flex: 1; display: flex; flex-direction: column; padding: 0; }

.card-header { display: flex; align-items: center; gap: 8px; }

.chat-messages { flex: 1; overflow-y: auto; padding: 16px; background: #f8fafc; }
.chat-welcome { text-align: center; padding: 40px 16px; color: var(--text-secondary); }
.chat-welcome p { margin: 12px 0; font-size: 16px; }
.quick-actions { display: flex; flex-wrap: wrap; gap: 6px; justify-content: center; margin-top: 12px; }

.chat-message { display: flex; gap: 10px; margin-bottom: 14px; }
.chat-message.user { flex-direction: row-reverse; }
.chat-message.user .msg-text { background: var(--primary); color: #fff; border-radius: 14px 4px 14px 14px; }
.chat-message.assistant .msg-text { background: #fff; border: 1px solid var(--border-color); border-radius: 4px 14px 14px 14px; }
.msg-avatar { flex-shrink: 0; }
.msg-content { max-width: 75%; }
.msg-text { padding: 10px 14px; font-size: 14px; line-height: 1.65; word-break: break-word; }
.msg-time { font-size: 11px; color: #94a3b8; margin-top: 4px; }

.streaming-text { }
.cursor { animation: blink 1s infinite; color: var(--primary); }
@keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }

.chat-input-area { padding: 12px 16px; border-top: 1px solid var(--border-color); background: #fff; }
.input-actions { display: flex; gap: 8px; margin-top: 8px; }

.right-panels { height: 100%; overflow-y: auto; display: flex; flex-direction: column; gap: 14px; }
.hint { margin-top: 8px; font-size: 12px; color: var(--text-secondary); }
.result-summary { font-size: 14px; line-height: 1.6; color: var(--text-primary); }
.result-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.result-grid > div { padding: 8px; background: #f8fafc; border-radius: 8px; font-size: 13px; }
.result-grid b { font-size: 11px; color: var(--text-secondary); }
</style>
