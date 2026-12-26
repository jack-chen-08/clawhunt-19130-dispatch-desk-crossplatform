<script setup>
import { CATEGORY_LABEL, PRIORITY_LABEL, STATUS_LABEL } from '../lib/labels.js'

defineProps({
  items: { type: Array, required: true },
  loading: { type: Boolean, default: false }
})
const emit = defineEmits(['open'])
</script>

<template>
  <div class="table" data-testid="ticket-table">
    <div class="table-head">
      <span class="cell">工单</span>
      <span class="cell">标题</span>
      <span class="cell">分类</span>
      <span class="cell">优先级</span>
      <span class="cell">状态</span>
      <span class="cell">维修工</span>
    </div>

    <div v-if="loading" class="empty" data-testid="loading">加载中…</div>
    <div v-else-if="items.length === 0" class="empty" data-testid="empty-state">没有符合条件的工单</div>

    <div v-for="t in items" :key="t.id" class="table-row" data-testid="ticket-row">
      <span class="cell cell-id" data-testid="ticket-id">{{ t.id }}</span>
      <span class="cell ticket-title" data-testid="ticket-title" @click="emit('open', t.id)">{{ t.title }}</span>
      <span class="cell">{{ CATEGORY_LABEL[t.category] || t.category }}</span>
      <span class="cell">{{ PRIORITY_LABEL[t.priority] || t.priority }}</span>
      <span class="cell" data-testid="ticket-status">{{ STATUS_LABEL[t.status] || t.status }}</span>
      <span class="cell" data-testid="ticket-assignee">{{ t.assignee || '未指派' }}</span>
    </div>
  </div>
</template>
