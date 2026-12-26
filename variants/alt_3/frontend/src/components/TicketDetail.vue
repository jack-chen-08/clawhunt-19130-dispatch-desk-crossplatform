<script setup>
import { ref, watch } from 'vue'
import { PRIORITY_LABEL, STATUS_LABEL } from '../lib/labels.js'

const props = defineProps({
  ticket: { type: Object, default: null },
  busy: { type: Boolean, default: false }
})
const emit = defineEmits(['assign', 'status'])

const assignee = ref('')
watch(
  () => props.ticket && props.ticket.assignee,
  (v) => {
    assignee.value = v || ''
  },
  { immediate: true }
)
</script>

<template>
  <section class="detail" data-testid="detail-panel">
    <h2 class="detail-heading">工单详情</h2>

    <div v-if="!ticket" class="detail-empty" data-testid="detail-empty">
      点击列表中的工单标题，查看留痕记录并派单。
    </div>

    <div v-else>
      <div class="detail-row">
        <span class="detail-label">工单号</span>
        <b data-testid="detail-id">{{ ticket.id }}</b>
      </div>
      <div class="detail-row">
        <span class="detail-label">标题</span>
        <b class="detail-title" data-testid="detail-title">{{ ticket.title }}</b>
      </div>
      <div class="detail-row">
        <span class="detail-label">状态</span>
        <b data-testid="detail-status">{{ STATUS_LABEL[ticket.status] || ticket.status }}</b>
      </div>
      <div class="detail-row">
        <span class="detail-label">优先级</span>
        <b>{{ PRIORITY_LABEL[ticket.priority] || ticket.priority }}</b>
      </div>
      <div class="detail-row">
        <span class="detail-label">维修工</span>
        <b data-testid="detail-assignee">{{ ticket.assignee || '未指派' }}</b>
      </div>

      <div class="detail-actions">
        <input
          v-model="assignee"
          class="input"
          data-testid="assignee-input"
          type="text"
          placeholder="维修工编号，如 W-03"
        />
        <div class="detail-buttons">
          <button class="btn" data-testid="btn-assign" :disabled="busy" @click="emit('assign', assignee)">改派</button>
          <button class="btn" data-testid="btn-start" :disabled="busy" @click="emit('status', 'working')">开始处理</button>
          <button class="btn" data-testid="btn-done" :disabled="busy" @click="emit('status', 'done')">标记完成</button>
        </div>
      </div>

      <h3 class="detail-subheading">留痕记录</h3>
      <ul class="records" data-testid="records">
        <li v-for="r in ticket.records || []" :key="r.id" class="record-item" data-testid="record-item">
          <span class="record-id">{{ r.id }}</span>
          <span class="record-action">{{ r.action === 'assign' ? '派单' : '状态流转' }}</span>
          <span class="record-value">{{ r.value }}</span>
          <span class="record-at">{{ r.at }}</span>
        </li>
        <li v-if="(ticket.records || []).length === 0" class="record-empty">暂无记录</li>
      </ul>
    </div>
  </section>
</template>
