<template>
  <div class="rc-page">
    <el-row :gutter="16">
      <!-- 左侧：风控配置 -->
      <el-col :span="10">
        <div class="card-glass" style="margin-bottom:12px">
          <div class="card-title"><el-icon><Setting /></el-icon> 风控参数</div>
          <el-form :model="config" label-width="140px" size="small">
            <el-form-item label="最高总仓位">
              <el-slider v-model="config.max_total_position" :min="0.1" :max="1" :step="0.05" show-input />
            </el-form-item>
            <el-form-item label="单只股票上限">
              <el-slider v-model="config.max_single_stock" :min="0.05" :max="0.5" :step="0.05" show-input />
            </el-form-item>
            <el-form-item label="行业集中度上限">
              <el-slider v-model="config.max_industry_exposure" :min="0.1" :max="0.6" :step="0.05" show-input />
            </el-form-item>
            <el-form-item label="日内亏损熔断">
              <el-slider v-model="config.max_daily_loss" :min="0.01" :max="0.15" :step="0.01" show-input />
            </el-form-item>
            <el-form-item label="最大回撤限制">
              <el-slider v-model="config.max_drawdown_limit" :min="0.05" :max="0.4" :step="0.05" show-input />
            </el-form-item>
            <el-form-item label="连续亏损天数">
              <el-input-number v-model="config.max_consecutive_loss_days" :min="1" :max="10" />
            </el-form-item>
            <el-form-item label="风控开关">
              <el-switch v-model="config.enabled" active-text="启用" inactive-text="关闭" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="saveConfig" :loading="saving">保存配置</el-button>
            </el-form-item>
          </el-form>
        </div>

        <!-- 黑名单 -->
        <div class="card-glass">
          <div class="card-title"><el-icon><Warning /></el-icon> 黑名单管理</div>
          <div style="display:flex;gap:8px;margin-bottom:8px">
            <el-input v-model="blCode" placeholder="股票代码" size="small" style="width:120px" />
            <el-input v-model="blName" placeholder="名称" size="small" style="width:100px" />
            <el-input v-model="blReason" placeholder="原因" size="small" style="width:150px" />
            <el-button size="small" type="danger" @click="addBlacklist">加入黑名单</el-button>
          </div>
          <el-table :data="blacklist" size="small" max-height="250" stripe>
            <el-table-column prop="code" label="代码" width="90" />
            <el-table-column prop="name" label="名称" width="80" />
            <el-table-column prop="reason" label="原因" min-width="140" />
            <el-table-column prop="added_at" label="添加时间" width="100" />
            <el-table-column label="操作" width="60">
              <template #default="{ row }">
                <el-button size="small" type="danger" @click="removeBlacklist(row.code)">移除</el-button>
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="!blacklist.length" description="黑名单为空" :image-size="40" />
        </div>
      </el-col>

      <!-- 右侧：交易合规检查 -->
      <el-col :span="14">
        <div class="card-glass">
          <div class="card-title"><el-icon><Checked /></el-icon> 交易合规检查</div>
          <el-form :model="checkForm" label-width="100px" size="small" :inline="true">
            <el-form-item label="股票代码">
              <el-input v-model="checkForm.code" placeholder="如 000001" style="width:130px" />
            </el-form-item>
            <el-form-item label="操作">
              <el-radio-group v-model="checkForm.action" size="small">
                <el-radio-button value="buy">买入</el-radio-button>
                <el-radio-button value="sell">卖出</el-radio-button>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="金额">
              <el-input-number v-model="checkForm.amount" :min="0" :step="10000" style="width:140px" />
            </el-form-item>
            <el-form-item label="总本金">
              <el-input-number v-model="checkForm.capital" :min="10000" :step="10000" style="width:140px" />
            </el-form-item>
            <el-form-item label="行业">
              <el-input v-model="checkForm.industry" placeholder="可选" style="width:100px" />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="runCheck" :loading="checking">合规检查</el-button>
            </el-form-item>
          </el-form>

          <!-- 检查结果 -->
          <div v-if="checkResult" style="margin-top:12px">
            <el-divider />
            <div class="check-summary">
              <el-tag :type="checkResult.approved ? 'success' : 'danger'" size="large" effect="dark">
                {{ checkResult.approved ? '审批通过' : '交易拦截' }}
              </el-tag>
              <span v-if="checkResult.warnings > 0" style="margin-left:8px">
                <el-tag type="warning" size="small">{{ checkResult.warnings }} 个警告</el-tag>
              </span>
            </div>
            <div style="margin-top:10px">
              <div v-for="(c, i) in checkResult.checks" :key="i" class="check-item" :class="'check-' + c.level">
                <el-icon v-if="c.passed" style="color:#22c55e"><CircleCheck /></el-icon>
                <el-icon v-else-if="c.level === 'block'" style="color:#ef4444"><CircleClose /></el-icon>
                <el-icon v-else style="color:#eab308"><WarningFilled /></el-icon>
                <span class="check-rule">{{ c.rule }}</span>
                <span class="check-msg">{{ c.message }}</span>
              </div>
            </div>
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import { Setting, Warning, Checked, CircleCheck, CircleClose, WarningFilled } from "@element-plus/icons-vue"
import { ElMessage, ElMessageBox } from "element-plus"
import { riskcontrolApi } from "../api"

const saving = ref(false)
const config = reactive({
  max_total_position: 0.8,
  max_single_stock: 0.25,
  max_industry_exposure: 0.4,
  max_daily_loss: 0.05,
  max_drawdown_limit: 0.15,
  max_consecutive_loss_days: 3,
  enabled: true,
})

const blacklist = ref<any[]>([])
const blCode = ref("")
const blName = ref("")
const blReason = ref("")

const loadConfig = async () => {
  try {
    const { data } = await riskcontrolApi.getConfig()
    if (data.config) Object.assign(config, data.config)
  } catch { ElMessage.warning("加载风控配置失败") }
}
const loadBlacklist = async () => {
  try {
    const { data } = await riskcontrolApi.getBlacklist()
    blacklist.value = data.blacklist || []
  } catch {}
}
const saveConfig = async () => {
  saving.value = true
  try {
    await riskcontrolApi.updateConfig({ ...config })
    ElMessage.success("风控配置已保存")
  } catch (err: any) { ElMessage.error(err.response?.data?.detail || "保存失败") }
  saving.value = false
}
const addBlacklist = async () => {
  if (!blCode.value.trim()) { ElMessage.warning("请输入代码"); return }
  try {
    await riskcontrolApi.addToBlacklist({ code: blCode.value.trim(), name: blName.value, reason: blReason.value })
    ElMessage.success("已加入黑名单")
    blCode.value = ""; blName.value = ""; blReason.value = ""
    await loadBlacklist()
  } catch { ElMessage.error("操作失败") }
}
const removeBlacklist = async (code: string) => {
  try {
    await ElMessageBox.confirm("确定要从黑名单中移除该股票吗？", "确认操作", { type: "warning" })
    await riskcontrolApi.removeFromBlacklist(code)
    await loadBlacklist()
    ElMessage.success("已移除")
  } catch (e: any) {
    if (e !== "cancel") ElMessage.error("移除失败")
  }
}

const checking = ref(false)
const checkResult = ref<any>(null)
const checkForm = reactive({
  code: "",
  action: "buy",
  amount: 50000,
  capital: 100000,
  industry: "",
})

const runCheck = async () => {
  if (!checkForm.code.trim()) { ElMessage.warning("请输入股票代码"); return }
  checking.value = true
  try {
    const { data } = await riskcontrolApi.checkRisk({
      code: checkForm.code.trim(),
      action: checkForm.action,
      amount: checkForm.amount,
      capital: checkForm.capital,
      industry: checkForm.industry || undefined,
    })
    checkResult.value = data
  } catch { ElMessage.error("检查失败") }
  checking.value = false
}

onMounted(() => {
  loadConfig()
  loadBlacklist()
})
</script>

<style scoped>
.rc-page { display: flex; flex-direction: column; }
.card-glass { background: var(--card-bg); border-radius: var(--radius); padding: 16px; box-shadow: var(--shadow-sm); }
.card-title { display: flex; align-items: center; gap: 6px; font-size: 14px; font-weight: 600; color: var(--text-primary); margin-bottom: 12px; }
.check-summary { display: flex; align-items: center; gap: 8px; }
.check-item { display: flex; align-items: center; gap: 6px; padding: 6px 0; font-size: 13px; border-bottom: 1px solid var(--border-color); }
.check-item .check-rule { font-weight: 600; min-width: 80px; }
.check-item .check-msg { color: var(--text-secondary); }
.check-ok { opacity: 0.6; }
.check-warn { background: rgba(234,179,8,0.05); }
.check-block { background: rgba(239,68,68,0.05); }
</style>
