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
              <button class="btn-sm danger" @click="remove(c.id)">Del</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="empty" v-else>No contracts found</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api/contracts'
import type { DataContract, DataContractCreate, DataContractUpdate } from '../types'

const items = ref<DataContract[]>([])
const showForm = ref<boolean>(false)
const editing = ref<string | null>(null)
const schemaJson = ref<string>('{}')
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
</style>
