<template>
  <div class="settings-page">
    <!-- 调度器状态 -->
    <div class="card-glass">
      <div class="card-title">
        <el-icon><Timer /></el-icon>
        <span>定时任务调度器</span>
        <el-tag :type="schedulerStatus.running ? 'success' : 'info'" effect="dark" style="margin-left: auto">
          {{ schedulerStatus.running ? '运行中' : '已停止' }}
        </el-tag>
      </div>
      <el-row :gutter="16">
        <el-col :span="6">
          <div class="status-item">
            <div class="status-num">{{ schedulerStatus.jobs?.length || 0 }}</div>
            <div class="status-label">定时任务</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="status-item">
            <div class="status-num">{{ schedulerStatus.watched_count || 0 }}</div>
            <div class="status-label">监控股票</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="status-item">
            <div class="status-num">{{ schedulerStatus.task_count || 0 }}</div>
            <div class="status-label">执行记录</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="status-actions">
            <el-button type="success" @click="startScheduler" :loading="starting" :disabled="schedulerStatus.running" round>
              <el-icon><VideoPlay /></el-icon> 启动
            </el-button>
            <el-button type="danger" @click="stopScheduler" :loading="stopping" :disabled="!schedulerStatus.running" round>
              <el-icon><VideoPause /></el-icon> 停止
            </el-button>
          </div>
        </el-col>
      </el-row>

      <!-- 任务列表 -->
      <div v-if="schedulerStatus.jobs?.length" style="margin-top: 16px">
        <el-table :data="schedulerStatus.jobs" border size="small" stripe>
          <el-table-column prop="id" label="任务ID" width="180" />
          <el-table-column prop="name" label="任务名称" />
          <el-table-column prop="next_run" label="下次执行" />
        </el-table>
      </div>
    </div>

    <!-- AI API 配置 -->
    <div class="card-glass" style="margin-top: 16px">
      <div class="card-title">
        <el-icon><Connection /></el-icon>
        <span>AI API 配置</span>
        <el-tag :type="aiConfigured ? 'success' : 'info'" size="small" effect="dark" style="margin-left: auto">
          {{ aiConfigured ? '已配置' : '未配置' }}
        </el-tag>
      </div>
      <div style="display:flex;gap:12px;align-items:center">
        <el-input v-model="aiApiKey" type="password" placeholder="输入 DeepSeek API Key (sk-...)" show-password style="flex:1" />
        <el-button type="primary" @click="configureAI" :loading="configuringAI">保存</el-button>
      </div>
      <p style="font-size:12px;color:var(--text-secondary);margin:8px 0 0">
        前往 <a href="https://platform.deepseek.com" target="_blank">platform.deepseek.com</a> 获取 API Key，用于 AI 金融分析和智能助手功能
      </p>
    </div>

    <!-- 监控股票管理 -->
    <el-row :gutter="16" style="margin-top: 16px">
      <el-col :span="12">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><View /></el-icon>
            <span>监控股票列表</span>
          </div>
          <el-form :inline="true" style="margin-bottom: 12px">
            <el-form-item label="代码">
              <el-input v-model="newStock.code" placeholder="如 600519" style="width: 120px" />
            </el-form-item>
            <el-form-item label="市场">
              <el-select v-model="newStock.market" style="width: 90px">
                <el-option label="A股" value="A" />
                <el-option label="美股" value="US" />
                <el-option label="港股" value="HK" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="primary" @click="addStock" size="small" round>添加</el-button>
            </el-form-item>
          </el-form>
          <el-table :data="watchedStocks" border size="small" stripe>
            <el-table-column prop="code" label="代码" width="100" />
            <el-table-column prop="market" label="市场" width="80">
              <template #default="scope">
                <el-tag size="small">{{ scope.row.market }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="名称" />
            <el-table-column label="操作" width="80">
              <template #default="scope">
                <el-button type="danger" size="small" text @click="removeStock(scope.row.code)">移除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>

      <!-- 任务日志 -->
      <el-col :span="12">
        <div class="card-glass">
          <div class="card-title">
            <el-icon><Document /></el-icon>
            <span>任务执行日志</span>
            <el-button size="small" @click="loadLog" style="margin-left: auto" round>
              <el-icon><Refresh /></el-icon> 刷新
            </el-button>
          </div>
          <div class="log-list">
            <div v-for="(item, idx) in taskLog" :key="idx" class="log-item">
              <el-tag :type="item.status === 'completed' ? 'success' : item.status === 'failed' ? 'danger' : 'info'" size="small" effect="dark">
                {{ item.status === 'completed' ? '成功' : item.status === 'failed' ? '失败' : '运行中' }}
              </el-tag>
              <span class="log-task">{{ item.task }}</span>
              <span class="log-msg">{{ item.message }}</span>
              <span class="log-time">{{ new Date(item.time).toLocaleString() }}</span>
            </div>
            <el-empty v-if="taskLog.length === 0" description="暂无日志" :image-size="60" />
          </div>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from "vue"
import { ElMessage, ElMessageBox } from "element-plus"
import {
  Timer, VideoPlay, VideoPause, View, Document, Refresh, Connection
} from "@element-plus/icons-vue"
import { schedulerApi, aiApi } from "../api"

const schedulerStatus = ref<any>({ running: false, jobs: [], watched_count: 0, task_count: 0 })
const watchedStocks = ref<any[]>([])
const taskLog = ref<any[]>([])
const starting = ref(false)
const stopping = ref(false)

const newStock = reactive({ code: "", market: "A" })

// AI API 配置
const aiApiKey = ref("")
const aiConfigured = ref(false)
const configuringAI = ref(false)

const checkAIConfig = async () => {
  try {
    const res = await aiApi.getStatus()
    aiConfigured.value = res.data.available || res.data.configured || false
  } catch { aiConfigured.value = false }
}

const configureAI = async () => {
  if (!aiApiKey.value.trim()) { ElMessage.warning("请输入 API Key"); return }
  configuringAI.value = true
  try {
    await aiApi.configure(aiApiKey.value.trim())
    aiConfigured.value = true
    ElMessage.success("AI API 配置成功")
  } catch { ElMessage.error("配置失败") }
  configuringAI.value = false
}

const loadStatus = async () => {
  try {
    const res = await schedulerApi.getStatus()
    schedulerStatus.value = res.data
  } catch { ElMessage.error("加载调度器状态失败") }
}

const loadWatched = async () => {
  try {
    const res = await schedulerApi.getWatched()
    watchedStocks.value = res.data.stocks || []
  } catch { ElMessage.error("加载监控股票失败") }
}

const loadLog = async () => {
  try {
    const res = await schedulerApi.getLog()
    taskLog.value = res.data.log || []
  } catch { ElMessage.error("加载任务日志失败") }
}

const startScheduler = async () => {
  starting.value = true
  try {
    await schedulerApi.start()
    await loadStatus()
    ElMessage.success("调度器已启动")
  } catch {
    ElMessage.error("启动失败")
  } finally {
    starting.value = false
  }
}

const stopScheduler = async () => {
  stopping.value = true
  try {
    await schedulerApi.stop()
    await loadStatus()
    ElMessage.success("调度器已停止")
  } catch {
    ElMessage.error("停止失败")
  } finally {
    stopping.value = false
  }
}

const addStock = async () => {
  if (!newStock.code.trim()) {
    ElMessage.warning("请输入股票代码")
    return
  }
  try {
    await schedulerApi.addWatch({ code: newStock.code, market: newStock.market })
    newStock.code = ""
    await loadWatched()
    ElMessage.success("添加成功")
  } catch {
    ElMessage.error("添加失败")
  }
}

const removeStock = async (code: string) => {
  try {
    await ElMessageBox.confirm("确定要移除该监控股票吗？", "确认操作", { type: "warning" })
    await schedulerApi.removeWatch(code)
    await loadWatched()
    ElMessage.success("已移除")
  } catch (e: any) {
    if (e !== "cancel") ElMessage.error("移除失败")
  }
}

onMounted(async () => {
  await Promise.all([loadStatus(), loadWatched(), loadLog(), checkAIConfig()])
})
</script>

<style scoped>
.settings-page { padding: 0; }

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

.status-item {
  text-align: center;
  padding: 12px;
  background: var(--main-bg);
  border-radius: 8px;
}
.status-num {
  font-size: 28px;
  font-weight: 700;
  color: var(--primary);
}
.status-label {
  font-size: 13px;
  color: var(--text-secondary);
  margin-top: 4px;
}
.status-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  justify-content: center;
  height: 100%;
}

.log-list { max-height: 400px; overflow-y: auto; }
.log-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border-color);
  font-size: 13px;
}
.log-item:last-child { border-bottom: none; }
.log-task { font-weight: 600; color: var(--text-primary); }
.log-msg { color: var(--text-secondary); flex: 1; }
.log-time { font-size: 11px; color: var(--text-secondary); white-space: nowrap; }
</style>
