<script setup>
import { CATEGORY_LABEL, STATUS_LABEL } from '../lib/labels.js'

const props = defineProps({
  filters: { type: Object, required: true }
})
const emit = defineEmits(['change', 'refresh', 'reset', 'quick'])

function onSelect(field, value) {
  emit('change', { field, value })
}
</script>

<template>
  <section class="toolbar" data-testid="toolbar">
    <div class="toolbar-fields">
      <label class="field">
        <span class="field-label">状态</span>
        <select
          data-testid="filter-status"
          :value="filters.status"
          @change="onSelect('status', $event.target.value)"
        >
          <option value="">全部</option>
          <option v-for="(label, key) in STATUS_LABEL" :key="key" :value="key">{{ label }}</option>
        </select>
      </label>
      <label class="field">
        <span class="field-label">分类</span>
        <select
          data-testid="filter-category"
          :value="filters.category"
          @change="onSelect('category', $event.target.value)"
        >
          <option value="">全部</option>
          <option v-for="(label, key) in CATEGORY_LABEL" :key="key" :value="key">{{ label }}</option>
        </select>
      </label>
      <label class="field">
        <span class="field-label">排序</span>
        <select
          data-testid="sort-select"
          :value="filters.sort"
          @change="onSelect('sort', $event.target.value)"
        >
          <option value="priority_desc">按优先级</option>
          <option value="id_asc">按工单编号</option>
          <option value="created_desc">按创建时间</option>
        </select>
      </label>
    </div>

    <div class="toolbar-actions" data-testid="toolbar-actions">
      <button class="btn" data-testid="btn-refresh" @click="emit('refresh')">刷新</button>
      <button class="btn" data-testid="btn-reset" @click="emit('reset')">重置筛选</button>
      <button class="btn" data-testid="btn-open-only" @click="emit('quick', 'open')">只看待派单</button>
      <button class="btn" data-testid="btn-high-only" @click="emit('quick', 'high')">只看高优先级</button>
    </div>
  </section>
</template>
