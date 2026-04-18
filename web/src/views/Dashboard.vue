<template>
  <div>
    <h1 class="page-title">Dashboard</h1>

    <div class="stats-grid">
      <div class="stat-card">
        <div class="stat-label">Pipelines</div>
        <div class="stat-value">{{ pipelines.length }}</div>
        <div class="stat-detail">
          <span class="badge green">{{ pipelines.filter(p => p.status === 'active').length }} active</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Quality Rules</div>
        <div class="stat-value">{{ rules.length }}</div>
        <div class="stat-detail">
          <span class="badge green">{{ rules.filter(r => r.is_active).length }} active</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Data Contracts</div>
        <div class="stat-value">{{ contracts.length }}</div>
        <div class="stat-detail">
          <span class="badge green">{{ contracts.filter(c => c.is_active).length }} active</span>
        </div>
      </div>
      <div class="stat-card">
        <div class="stat-label">Lineage Entries</div>
        <div class="stat-value">{{ lineage.length }}</div>
        <div class="stat-detail">
          <span class="badge blue">column-level</span>
        </div>
      </div>
    </div>

    <div class="grid-2col">
      <div class="card">
        <h3 class="card-title">Recent Pipelines</h3>
        <table class="table" v-if="pipelines.length">
          <thead><tr><th>Name</th><th>Source</th><th>Dest</th><th>Status</th></tr></thead>
          <tbody>
            <tr v-for="p in pipelines.slice(0, 5)" :key="p.id">
              <td>{{ p.name }}</td>
              <td><span class="badge blue">{{ p.source_type }}</span></td>
              <td><span class="badge blue">{{ p.destination_type }}</span></td>
              <td><span class="badge" :class="p.status === 'active' ? 'green' : 'muted'">{{ p.status }}</span></td>
            </tr>
          </tbody>
        </table>
        <p class="empty" v-else>No pipelines yet</p>
      </div>

      <div class="card">
        <h3 class="card-title">Quality Rules by Severity</h3>
        <div class="severity-bars" v-if="rules.length">
          <div class="severity-row" v-for="sev in severities" :key="sev.label">
            <span class="sev-label">{{ sev.label }}</span>
            <div class="sev-bar-bg">
              <div class="sev-bar" :class="sev.cls" :style="{ width: sev.pct + '%' }"></div>
            </div>
            <span class="sev-count">{{ sev.count }}</span>
          </div>
        </div>
        <p class="empty" v-else>No rules yet</p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import pipelinesApi from '../api/pipelines'
import qualityApi from '../api/quality'
import contractsApi from '../api/contracts'
import lineageApi from '../api/lineage'
import type { Pipeline, QualityRule, DataContract, LineageEntry } from '../types'

const pipelines = ref<Pipeline[]>([])
const rules = ref<QualityRule[]>([])
const contracts = ref<DataContract[]>([])
const lineage = ref<LineageEntry[]>([])

interface SeverityInfo {
  label: string
  cls: string
  count: number
  pct: number
}

const severities = computed<SeverityInfo[]>(() => {
  const counts: Record<string, number> = { critical: 0, high: 0, medium: 0, low: 0 }
  rules.value.forEach(r => { if (counts[r.severity] !== undefined) counts[r.severity]++ })
  const max = Math.max(...Object.values(counts), 1)
  return [
    { label: 'Critical', cls: 'red', count: counts.critical, pct: (counts.critical / max) * 100 },
    { label: 'High', cls: 'yellow', count: counts.high, pct: (counts.high / max) * 100 },
    { label: 'Medium', cls: 'blue', count: counts.medium, pct: (counts.medium / max) * 100 },
    { label: 'Low', cls: 'muted', count: counts.low, pct: (counts.low / max) * 100 },
  ]
})

onMounted(async () => {
  const [p, r, c, l] = await Promise.all([
    pipelinesApi.list().catch(() => ({ data: [] })),
    qualityApi.listRules().catch(() => ({ data: [] })),
    contractsApi.list().catch(() => ({ data: [] })),
    lineageApi.list().catch(() => ({ data: [] })),
  ])
  pipelines.value = p.data
  rules.value = r.data
  contracts.value = c.data
  lineage.value = l.data
})
</script>

<style scoped>
.page-title { font-size: 24px; font-weight: 700; margin-bottom: 24px; }
.stats-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; margin-bottom: 24px; }
.stat-card {
  background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px;
}
.stat-label { font-size: 13px; color: var(--muted); margin-bottom: 4px; }
.stat-value { font-size: 32px; font-weight: 700; }
.stat-detail { margin-top: 8px; }
.grid-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card {
  background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px;
}
.card-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th { text-align: left; color: var(--muted); font-weight: 500; padding: 8px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 8px 12px; border-bottom: 1px solid var(--border); }
.badge {
  display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;
}
.badge.green { background: rgba(34,197,94,.15); color: var(--green); }
.badge.red { background: rgba(239,68,68,.15); color: var(--red); }
.badge.yellow { background: rgba(234,179,8,.15); color: var(--yellow); }
.badge.blue { background: rgba(59,130,246,.15); color: var(--blue); }
.badge.muted { background: rgba(139,143,163,.15); color: var(--muted); }
.severity-bars { display: flex; flex-direction: column; gap: 12px; }
.severity-row { display: flex; align-items: center; gap: 12px; }
.sev-label { width: 60px; font-size: 13px; color: var(--muted); }
.sev-bar-bg { flex: 1; height: 8px; background: var(--border); border-radius: 4px; overflow: hidden; }
.sev-bar { height: 100%; border-radius: 4px; transition: width .3s; }
.sev-bar.red { background: var(--red); }
.sev-bar.yellow { background: var(--yellow); }
.sev-bar.blue { background: var(--blue); }
.sev-bar.muted { background: var(--muted); }
.sev-count { width: 24px; text-align: right; font-size: 13px; font-weight: 600; }
.empty { color: var(--muted); font-size: 13px; padding: 20px 0; text-align: center; }
</style>
