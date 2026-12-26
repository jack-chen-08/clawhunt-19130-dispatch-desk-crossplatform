<script setup>
import { computed } from 'vue'

const props = defineProps({
  page: { type: Number, required: true },
  totalPages: { type: Number, required: true },
  total: { type: Number, required: true }
})
const emit = defineEmits(['prev', 'next'])

const info = computed(() => `第 ${props.page} / ${props.totalPages} 页 · 共 ${props.total} 条`)
const prevDisabled = computed(() => props.page <= 1)
const nextDisabled = computed(() => props.page >= props.totalPages)
</script>

<template>
  <div class="pager" data-testid="pagination">
    <button class="btn" data-testid="pagination-prev" :disabled="prevDisabled" @click="emit('prev')">上一页</button>
    <span class="pager-info" data-testid="pagination-info">{{ info }}</span>
    <button class="btn" data-testid="pagination-next" :disabled="nextDisabled" @click="emit('next')">下一页</button>
  </div>
</template>
