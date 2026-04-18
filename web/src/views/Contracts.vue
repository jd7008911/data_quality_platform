<template>
  <div>
    <div class="page-header">
      <h1 class="page-title">Data Contracts</h1>
      <button class="btn primary" @click="showForm = !showForm">{{ showForm ? 'Cancel' : '+ New Contract' }}</button>
    </div>

    <div class="card form-card" v-if="showForm">
      <h3 class="card-title">{{ editing ? 'Edit Contract' : 'Create Contract' }}</h3>
      <form @submit.prevent="save" class="form-grid">
        <div class="field"><label>Name</label><input v-model="form.name" required /></div>
        <div class="field"><label>Table Name</label><input v-model="form.table_name" required /></div>
        <div class="field"><label>Owner</label><input v-model="form.owner" /></div>
        <div class="field"><label>Description</label><input v-model="form.description" /></div>
        <div class="field"><label>Volume Min</label><input type="number" v-model.number="form.volume_min" /></div>
        <div class="field"><label>Volume Max</label><input type="number" v-model.number="form.volume_max" /></div>
        <div class="field"><label>Freshness SLA (min)</label><input type="number" v-model.number="form.freshness_sla_minutes" /></div>
        <div class="field full">
          <label>Schema Definition (JSON)</label>
          <textarea v-model="schemaJson" rows="3"></textarea>
        </div>
        <div class="form-actions"><button type="submit" class="btn primary">{{ editing ? 'Update' : 'Create' }}</button></div>
      </form>
    </div>

    <div class="card">
      <table class="table" v-if="items.length">
        <thead>
          <tr><th>Name</th><th>Table</th><th>Owner</th><th>Volume</th><th>Freshness</th><th>Status</th><th>Actions</th></tr>
        </thead>
        <tbody>
          <tr v-for="c in items" :key="c.id">
            <td><strong>{{ c.name }}</strong><br/><small class="muted">{{ c.description || '—' }}</small></td>
            <td class="mono">{{ c.table_name }}</td>
            <td>{{ c.owner || '—' }}</td>
            <td>{{ c.volume_min ?? '—' }} – {{ c.volume_max ?? '—' }}</td>
            <td>{{ c.freshness_sla_minutes ? c.freshness_sla_minutes + 'min' : '—' }}</td>
            <td><span class="badge" :class="c.status === 'active' ? 'green' : 'muted'">{{ c.status }}</span></td>
            <td class="actions">
              <button class="btn-sm" @click="edit(c)">Edit</button>
              <button class="btn-sm blue" @click="validate(c.id)">Validate</button>
              <button class="btn-sm danger" @click="remove(c.id)">Del</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="empty" v-else>No contracts found</p>
    </div>

    <div class="card" v-if="validationResult">
      <h3 class="card-title">Validation Result</h3>
      <div class="result-box" :class="validationResult.passed ? 'ok' : 'warn'">
        <div class="result-header">
          <span>{{ validationResult.passed ? '✅' : '⚠️' }}</span>
          <strong>{{ validationResult.passed ? 'Contract Passed' : 'Contract Violated' }}</strong>
        </div>
        <div class="result-details">
          <span class="badge" :class="validationResult.schema_valid ? 'green' : 'red'">Schema: {{ validationResult.schema_valid ? 'Valid' : 'Invalid' }}</span>
          <span class="badge" :class="validationResult.volume_valid ? 'green' : 'red'">Volume: {{ validationResult.volume_valid ? 'Valid' : 'Invalid' }}</span>
          <span class="badge" :class="validationResult.freshness_valid ? 'green' : 'red'">Freshness: {{ validationResult.freshness_valid ? 'Valid' : 'Invalid' }}</span>
        </div>
        <pre v-if="validationResult.violations" class="violations">{{ JSON.stringify(validationResult.violations, null, 2) }}</pre>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api/contracts'
import type { DataContract, DataContractCreate, DataContractUpdate, ContractValidation } from '../types'

const items = ref<DataContract[]>([])
const showForm = ref<boolean>(false)
const editing = ref<string | null>(null)
const schemaJson = ref<string>('{}')
const validationResult = ref<ContractValidation | null>(null)
const form = ref<Omit<DataContractCreate, 'schema_definition'> & DataContractUpdate>(defaults())

function defaults(): Omit<DataContractCreate, 'schema_definition'> & DataContractUpdate {
  return { name: '', table_name: '', description: '', owner: '', volume_min: null, volume_max: null, freshness_sla_minutes: null }
}

async function load(): Promise<void> { items.value = (await api.list()).data }

function edit(c: DataContract): void {
  editing.value = c.id
  form.value = { name: c.name, table_name: c.table_name, description: c.description || '', owner: c.owner || '', volume_min: c.volume_min, volume_max: c.volume_max, freshness_sla_minutes: c.freshness_sla_minutes }
  schemaJson.value = JSON.stringify(c.schema_definition, null, 2)
  showForm.value = true
}

async function save(): Promise<void> {
  let schema: Record<string, unknown>
  try { schema = JSON.parse(schemaJson.value) } catch { alert('Invalid JSON schema'); return }
  const payload: DataContractCreate = { ...form.value, schema_definition: schema } as DataContractCreate
  if (editing.value) {
    await api.update(editing.value, payload)
  } else {
    await api.create(payload)
  }
  showForm.value = false; editing.value = null; form.value = defaults(); schemaJson.value = '{}'
  await load()
}

async function remove(id: string): Promise<void> {
  if (!confirm('Delete this contract?')) return
  await api.delete(id)
  await load()
}

async function validate(id: string): Promise<void> {
  try {
    const { data } = await api.validate(id)
    validationResult.value = data
    await load()
  } catch { alert('Validation failed') }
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
.field.full { grid-column: 1 / -1; }
.field label { font-size: 12px; color: var(--muted); }
.field input, .field select, .field textarea { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; color: var(--text); font-size: 13px; font-family: inherit; }
.form-actions { grid-column: 1 / -1; }
.btn { padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; color: #fff; }
.btn.primary { background: var(--primary); }
.btn-sm { padding: 4px 10px; border: 1px solid var(--border); border-radius: 4px; background: transparent; color: var(--text); cursor: pointer; font-size: 12px; margin-right: 4px; }
.btn-sm.danger { border-color: var(--red); color: var(--red); }
.btn-sm.blue { border-color: var(--blue); color: var(--blue); }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th { text-align: left; color: var(--muted); font-weight: 500; padding: 10px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; }
.badge.green { background: rgba(34,197,94,.15); color: var(--green); }
.badge.muted { background: rgba(139,143,163,.15); color: var(--muted); }
.mono { font-family: monospace; font-size: 12px; }
.muted { color: var(--muted); }
.actions { white-space: nowrap; }
.empty { color: var(--muted); font-size: 13px; padding: 20px 0; text-align: center; }
.result-box { padding: 16px; border-radius: 8px; margin-top: 4px; }
.result-box.warn { background: rgba(234,179,8,.08); border: 1px solid rgba(234,179,8,.3); }
.result-box.ok { background: rgba(34,197,94,.08); border: 1px solid rgba(34,197,94,.3); }
.result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 14px; }
.result-details { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 8px; }
.badge.red { background: rgba(239,68,68,.15); color: var(--red); }
.violations { font-size: 12px; background: var(--bg); padding: 12px; border-radius: 6px; overflow-x: auto; color: var(--muted); }
</style>
