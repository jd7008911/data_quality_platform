<template>
  <div>
    <div class="page-header">
      <h1 class="page-title">Pipelines</h1>
      <button class="btn primary" @click="showForm = !showForm">{{ showForm ? 'Cancel' : '+ New Pipeline' }}</button>
    </div>

    <div class="card form-card" v-if="showForm">
      <h3 class="card-title">{{ editing ? 'Edit Pipeline' : 'Create Pipeline' }}</h3>
      <form @submit.prevent="save" class="form-grid">
        <div class="field">
          <label>Name</label>
          <input v-model="form.name" required />
        </div>
        <div class="field">
          <label>Description</label>
          <input v-model="form.description" />
        </div>
        <div class="field">
          <label>Source Type</label>
          <select v-model="form.source_type" required>
            <option value="database">database</option>
            <option value="api">api</option>
            <option value="file">file</option>
          </select>
        </div>
        <div class="field">
          <label>Destination Type</label>
          <select v-model="form.destination_type" required>
            <option value="database">database</option>
            <option value="file">file</option>
          </select>
        </div>
        <div class="field">
          <label>Schedule (cron)</label>
          <input v-model="form.schedule" placeholder="0 */6 * * *" />
        </div>
        <div class="field">
          <label>
            <input type="checkbox" v-model="form.is_idempotent" /> Idempotent
          </label>
        </div>
        <div class="form-actions">
          <button type="submit" class="btn primary">{{ editing ? 'Update' : 'Create' }}</button>
        </div>
      </form>
    </div>

    <div class="card">
      <table class="table" v-if="items.length">
        <thead>
          <tr>
            <th>Name</th><th>Source</th><th>Destination</th>
            <th>Schedule</th><th>Idempotent</th><th>Status</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in items" :key="p.id">
            <td><strong>{{ p.name }}</strong><br/><small class="muted">{{ p.description || '—' }}</small></td>
            <td><span class="badge blue">{{ p.source_type }}</span></td>
            <td><span class="badge blue">{{ p.destination_type }}</span></td>
            <td class="mono">{{ p.schedule || 'manual' }}</td>
            <td>{{ p.is_idempotent ? '✓' : '✗' }}</td>
            <td><span class="badge" :class="p.status === 'active' ? 'green' : 'muted'">{{ p.status }}</span></td>
            <td class="actions">
              <button class="btn-sm" @click="edit(p)">Edit</button>
              <button class="btn-sm danger" @click="remove(p.id)">Del</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="empty" v-else>No pipelines found</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api/pipelines'
import type { Pipeline, PipelineCreate, PipelineUpdate } from '../types'

const items = ref<Pipeline[]>([])
const showForm = ref<boolean>(false)
const editing = ref<string | null>(null)
const form = ref<PipelineCreate & PipelineUpdate>(defaults())

function defaults(): PipelineCreate & PipelineUpdate {
  return { name: '', description: '', source_type: 'database', destination_type: 'database', schedule: '', is_idempotent: true }
}

async function load(): Promise<void> {
  const { data } = await api.list()
  items.value = data
}

function edit(p: Pipeline): void {
  editing.value = p.id
  form.value = { name: p.name, description: p.description || '', source_type: p.source_type, destination_type: p.destination_type, schedule: p.schedule || '', is_idempotent: p.is_idempotent }
  showForm.value = true
}

async function save(): Promise<void> {
  if (editing.value) {
    await api.update(editing.value, form.value)
  } else {
    await api.create(form.value as PipelineCreate)
  }
  showForm.value = false
  editing.value = null
  form.value = defaults()
  await load()
}

async function remove(id: string): Promise<void> {
  if (!confirm('Delete this pipeline?')) return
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
.form-card { margin-bottom: 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field { display: flex; flex-direction: column; gap: 4px; }
.field label { font-size: 12px; color: var(--muted); }
.field input, .field select {
  background: var(--bg); border: 1px solid var(--border); border-radius: 6px;
  padding: 8px 12px; color: var(--text); font-size: 13px;
}
.field input[type="checkbox"] { width: auto; margin-right: 6px; }
.form-actions { grid-column: 1 / -1; }
.btn {
  padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer;
  font-size: 13px; font-weight: 600; color: #fff;
}
.btn.primary { background: var(--primary); }
.btn.primary:hover { background: var(--primary-hover); }
.btn-sm {
  padding: 4px 10px; border: 1px solid var(--border); border-radius: 4px;
  background: transparent; color: var(--text); cursor: pointer; font-size: 12px; margin-right: 4px;
}
.btn-sm.danger { border-color: var(--red); color: var(--red); }
.btn-sm:hover { background: rgba(255,255,255,.05); }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th { text-align: left; color: var(--muted); font-weight: 500; padding: 10px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 10px 12px; border-bottom: 1px solid var(--border); vertical-align: top; }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; }
.badge.green { background: rgba(34,197,94,.15); color: var(--green); }
.badge.blue { background: rgba(59,130,246,.15); color: var(--blue); }
.badge.muted { background: rgba(139,143,163,.15); color: var(--muted); }
.mono { font-family: monospace; font-size: 12px; }
.muted { color: var(--muted); }
.actions { white-space: nowrap; }
.empty { color: var(--muted); font-size: 13px; padding: 20px 0; text-align: center; }
</style>
