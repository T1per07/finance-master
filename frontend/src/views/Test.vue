<template>
  <div style="padding: 20px; background: #f0f0f0; min-height: 100vh;">
    <h1 style="color: #333;">财智通测试页面</h1>
    <p>如果你能看到这行字，说明Vue正常工作。</p>
    <el-button type="primary" @click="count++">点击计数: {{ count }}</el-button>
  </div>
</template>

<script setup lang="ts">
import { ref } from "vue"
const count = ref(0)
</script>
