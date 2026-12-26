<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import StatsCards from './components/StatsCards.vue'
import FilterToolbar from './components/FilterToolbar.vue'
import TicketTable from './components/TicketTable.vue'
import Pager from './components/Pager.vue'
import TicketDetail from './components/TicketDetail.vue'
import { request } from './api/client.js'
import { PAGE_SIZE, pageCount, toApiPage } from './lib/pagination.js'
import { describeError } from './lib/errors.js'

const items = ref([])
const stats = ref({ total: 0, byStatus: {}, byPriority: {}, unassigned: 0, completionRate: 0 })
const detail = ref(null)
const errorText = ref('')
const loading = ref(false)
const busy = ref(false)
const page = ref(1)
const total = ref(0)
const totalPages = computed(() => pageCount(total.value))
const filters = reactive({ status: '', category: '', priority: '', sort: 'priority_desc' })

function key() {
  return 'k-' + Date.now() + '-' + Math.random().toString(16).slice(2, 10)
}

function buildQuery() {
  const q = new URLSearchParams()
  q.set('page', String(toApiPage(page.value)))
  q.set('size', String(PAGE_SIZE))
  q.set('sort', filters.sort)
  if (filters.status) q.set('status', filters.status)
  if (filters.category) q.set('category', filters.category)
  if (filters.priority) q.set('priority', filters.priority)
  return q.toString()
}

async function loadList() {
  loading.value = true
  const res = await request('/api/tickets?' + buildQuery())
  loading.value = false
  if (!res.ok) {
    errorText.value = describeError(res.status, res.body)
    return
  }
  items.value = res.body.items || []
  total.value = res.body.total || 0
  errorText.value = ''
}

async function loadStats() {
  const res = await request('/api/stats')
  if (!res.ok) {
    errorText.value = describeError(res.status, res.body)
    return
  }
  stats.value = res.body
}

async function loadDetail(id) {
  const res = await request('/api/tickets/' + encodeURIComponent(id))
  if (!res.ok) {
    detail.value = null
    errorText.value = describeError(res.status, res.body)
    return
  }
  detail.value = res.body
  errorText.value = ''
}

async function reload() {
  await Promise.all([loadList(), loadStats()])
}

function onFilterChange({ field, value }) {
  filters[field] = value
  page.value = 1
  loadList()
}

function resetFilters() {
  filters.status = ''
  filters.category = ''
  filters.priority = ''
  filters.sort = 'priority_desc'
  page.value = 1
  loadList()
}

function quickFilter(kind) {
  if (kind === 'open') {
    filters.status = 'open'
    filters.priority = ''
  } else {
    filters.priority = 'high'
    filters.status = ''
  }
  page.value = 1
  loadList()
}

function go(delta) {
  const next = page.value + delta
  if (next < 1 || next > totalPages.value) return
  page.value = next
  loadList()
}

async function doAssign(assignee) {
  if (!detail.value) return
  busy.value = true
  const res = await request('/api/tickets/' + detail.value.id + '/assign', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key() },
    body: JSON.stringify({ assignee })
  })
  busy.value = false
  if (!res.ok) {
    errorText.value = describeError(res.status, res.body)
    return
  }
  detail.value = res.body
  errorText.value = ''
  await reload()
}

async function doStatus(next) {
  if (!detail.value) return
  busy.value = true
  const res = await request('/api/tickets/' + detail.value.id + '/status', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'Idempotency-Key': key() },
    body: JSON.stringify({ status: next })
  })
  busy.value = false
  if (!res.ok) {
    errorText.value = describeError(res.status, res.body)
    return
  }
  detail.value = res.body
  errorText.value = ''
  await reload()
}

function openDetail(id) {
  window.location.hash = '#/tickets/' + id
}

function routeId() {
  const m = /^#\/tickets\/([A-Za-z0-9-]+)$/.exec(window.location.hash || '')
  return m ? m[1] : ''
}

async function syncRoute() {
  const id = routeId()
  if (id) await loadDetail(id)
}

onMounted(async () => {
  await reload()
  await syncRoute()
  window.addEventListener('hashchange', syncRoute)
})
</script>

<template>
  <div class="app-shell" data-testid="app-root">
    <aside class="col col-left">
      <StatsCards :stats="stats" />
      <FilterToolbar
        :filters="filters"
        @change="onFilterChange"
        @refresh="reload"
        @reset="resetFilters"
        @quick="quickFilter"
      />
    </aside>

    <section class="col col-center">
      <header class="page-head">
        <h1 class="page-title">社区维修工单调度台</h1>
        <p class="page-sub">共 40 条脱敏种子工单 · 支持按状态/分类/优先级筛选与分页</p>
      </header>

      <div v-if="errorText" class="error-banner" data-testid="error-banner">{{ errorText }}</div>

      <TicketTable :items="items" :loading="loading" @open="openDetail" />
      <Pager :page="page" :total-pages="totalPages" :total="total" @prev="go(-1)" @next="go(1)" />
    </section>

    <aside class="col col-right">
      <TicketDetail :ticket="detail" :busy="busy" @assign="doAssign" @status="doStatus" />
    </aside>
  </div>
</template>
