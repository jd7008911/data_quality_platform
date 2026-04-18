<template>
  <div>
    <div class="page-header">
      <h1 class="page-title">Data Lineage</h1>
      <button class="btn primary" @click="showForm = !showForm">{{ showForm ? 'Cancel' : '+ New Entry' }}</button>
    </div>

    <div class="card form-card" v-if="showForm">
      <h3 class="card-title">Add Lineage Entry</h3>
      <form @submit.prevent="save" class="form-grid">
        <div class="field"><label>Pipeline ID</label><input v-model="form.pipeline_id" required placeholder="UUID" /></div>
        <div class="field"><label>Transformation</label><input v-model="form.transformation" placeholder="e.g. TRIM(UPPER(col))" /></div>
        <div class="field"><label>Source Table</label><input v-model="form.source_table" required /></div>
        <div class="field"><label>Source Column</label><input v-model="form.source_column" /></div>
        <div class="field"><label>Destination Table</label><input v-model="form.destination_table" required /></div>
        <div class="field"><label>Destination Column</label><input v-model="form.destination_column" /></div>
        <div class="form-actions"><button type="submit" class="btn primary">Create</button></div>
      </form>
    </div>

    <div class="lookup-bar card">
      <div class="lookup-row">
        <input v-model="lookupTable" placeholder="Enter table name..." class="lookup-input" />
        <button class="btn primary" @click="findUpstream">Upstream</button>
        <button class="btn primary" @click="findDownstream">Downstream</button>
        <button class="btn-sm" @click="lookupResults = null">Clear</button>
      </div>
      <div v-if="lookupResults" class="lookup-results">
        <h4>{{ lookupDirection }} of <code>{{ lookupTable }}</code></h4>
        <table class="table" v-if="lookupResults.length">
          <thead><tr><th>Source</th><th>→</th><th>Destination</th><th>Transform</th></tr></thead>
          <tbody>
            <tr v-for="l in lookupResults" :key="l.id">
              <td class="mono">{{ l.source_table }}.{{ l.source_column || '*' }}</td>
              <td>→</td>
              <td class="mono">{{ l.destination_table }}.{{ l.destination_column || '*' }}</td>
              <td>{{ l.transformation || '—' }}</td>
            </tr>
          </tbody>
        </table>
        <p class="empty" v-else>No {{ lookupDirection.toLowerCase() }} dependencies found</p>
      </div>
    </div>

    <div class="card">
      <h3 class="card-title">All Lineage Entries</h3>
      <table class="table" v-if="items.length">
        <thead>
          <tr><th>Source</th><th>→</th><th>Destination</th><th>Transform</th><th>Pipeline</th></tr>
        </thead>
        <tbody>
          <tr v-for="l in items" :key="l.id">
            <td class="mono">{{ l.source_table }}.{{ l.source_column || '*' }}</td>
            <td class="arrow">→</td>
            <td class="mono">{{ l.destination_table }}.{{ l.destination_column || '*' }}</td>
            <td>{{ l.transformation || '—' }}</td>
            <td class="mono small">{{ l.pipeline_id.slice(0, 8) }}…</td>
          </tr>
        </tbody>
      </table>
      <p class="empty" v-else>No lineage entries found</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api/lineage'
import type { LineageEntry, LineageCreate } from '../types'

const items = ref<LineageEntry[]>([])
const showForm = ref<boolean>(false)
const form = ref<LineageCreate>({ pipeline_id: '', source_table: '', source_column: '', destination_table: '', destination_column: '', transformation: '' })
const lookupTable = ref<string>('')
const lookupDirection = ref<string>('')
const lookupResults = ref<LineageEntry[] | null>(null)

async function load(): Promise<void> { items.value = (await api.list()).data }

async function save(): Promise<void> {
  await api.create(form.value)
  showForm.value = false
  form.value = { pipeline_id: '', source_table: '', source_column: '', destination_table: '', destination_column: '', transformation: '' }
  await load()
}

async function findUpstream(): Promise<void> {
  if (!lookupTable.value) return
  lookupDirection.value = 'Upstream'
  lookupResults.value = (await api.upstream(lookupTable.value)).data
}

async function findDownstream(): Promise<void> {
  if (!lookupTable.value) return
  lookupDirection.value = 'Downstream'
  lookupResults.value = (await api.downstream(lookupTable.value)).data
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 24px; font-weight: 700; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px; margin-bottom: 16px; }
.card-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field { display: flex; flex-direction: column; gap: 4px; }
.field label { font-size: 12px; color: var(--muted); }
.field input { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; color: var(--text); font-size: 13px; }
.form-actions { grid-column: 1 / -1; }
.btn { padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; color: #fff; }
.btn.primary { background: var(--primary); }
.btn-sm { padding: 4px 10px; border: 1px solid var(--border); border-radius: 4px; background: transparent; color: var(--text); cursor: pointer; font-size: 12px; }
.lookup-bar { margin-bottom: 16px; }
.lookup-row { display: flex; gap: 8px; align-items: center; margin-bottom: 12px; }
.lookup-input { flex: 1; background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; color: var(--text); font-size: 13px; }
.lookup-results h4 { font-size: 14px; margin-bottom: 12px; }
.lookup-results code { color: var(--primary); }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th { text-align: left; color: var(--muted); font-weight: 500; padding: 10px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 10px 12px; border-bottom: 1px solid var(--border); }
.arrow { color: var(--primary); font-weight: bold; }
.mono { font-family: monospace; font-size: 12px; }
.small { font-size: 11px; color: var(--muted); }
.empty { color: var(--muted); font-size: 13px; padding: 20px 0; text-align: center; }
</style>
