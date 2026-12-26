<script setup>
import { computed } from 'vue'

const props = defineProps({
  stats: { type: Object, required: true }
})

const byStatus = computed(() => props.stats.byStatus || {})
const rate = computed(() => {
  const v = Number(props.stats.completionRate || 0)
  return (v * 100).toFixed(1) + '%'
})
</script>

<template>
  <section class="stats" data-testid="stats">
    <div class="stat-card">
      <span class="stat-label">工单总数</span>
      <b class="stat-value" data-testid="stats-total">{{ stats.total }}</b>
    </div>
    <div class="stat-card">
      <span class="stat-label">待派单</span>
      <b class="stat-value" data-testid="stats-open">{{ byStatus.open || 0 }}</b>
    </div>
    <div class="stat-card">
      <span class="stat-label">已完成</span>
      <b class="stat-value" data-testid="stats-done">{{ byStatus.done || 0 }}</b>
    </div>
    <div class="stat-card">
      <span class="stat-label">完成率</span>
      <b class="stat-value" data-testid="stats-rate">{{ rate }}</b>
    </div>
  </section>
</template>
