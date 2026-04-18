<template>
  <div>
    <div class="page-header">
      <h1 class="page-title">Quality Rules</h1>
      <div class="header-actions">
        <button class="btn secondary" @click="showTemplates = !showTemplates">{{ showTemplates ? 'Hide Templates' : 'Templates' }}</button>
        <button class="btn primary" @click="showForm = !showForm">{{ showForm ? 'Cancel' : '+ New Rule' }}</button>
      </div>
    </div>

    <div class="card" v-if="showTemplates">
      <h3 class="card-title">Rule Templates — Quick Create</h3>
      <div class="templates-grid">
        <div class="template-card" v-for="t in templates" :key="t.name">
          <div class="template-name">{{ t.name }}</div>
          <div class="template-desc">{{ t.description }}</div>
          <div class="template-meta">
            <span class="badge blue">{{ t.rule_type }}</span>
            <span class="badge" :class="sevClass(t.severity)">{{ t.severity }}</span>
          </div>
          <form @submit.prevent="applyTemplate(t)" class="template-form">
            <input v-model="templateInputs[t.name].table_name" placeholder="table_name" required />
            <input v-if="t.requires_column" v-model="templateInputs[t.name].column_name" placeholder="column_name" required />
            <button type="submit" class="btn-sm blue">Apply</button>
          </form>
        </div>
      </div>
    </div>

    <div class="card form-card" v-if="showForm">
      <h3 class="card-title">{{ editing ? 'Edit Rule' : 'Create Rule' }}</h3>
      <form @submit.prevent="save" class="form-grid">
        <div class="field"><label>Name</label><input v-model="form.name" required /></div>
        <div class="field"><label>Table Name</label><input v-model="form.table_name" required /></div>
        <div class="field">
          <label>Rule Type</label>
          <select v-model="form.rule_type" required>
            <option v-for="t in ruleTypes" :key="t" :value="t">{{ t }}</option>
          </select>
        </div>
        <div class="field">
          <label>Severity</label>
          <select v-model="form.severity">
            <option v-for="s in ['critical','high','medium','low']" :key="s" :value="s">{{ s }}</option>
          </select>
        </div>
        <div class="field"><label>Column Name</label><input v-model="form.column_name" /></div>
        <div class="field"><label>Threshold</label><input type="number" step="0.001" v-model.number="form.threshold" /></div>
        <div class="field full"><label>Expression</label><input v-model="form.expression" required /></div>
        <div class="field"><label><input type="checkbox" v-model="form.alert_on_failure" /> Alert on Failure</label></div>
        <div class="field"><label><input type="checkbox" v-model="form.quarantine_on_failure" /> Quarantine on Failure</label></div>
        <div class="form-actions"><button type="submit" class="btn primary">{{ editing ? 'Update' : 'Create' }}</button></div>
      </form>
    </div>

    <div class="card">
      <table class="table" v-if="items.length">
        <thead>
          <tr>
            <th>Name</th><th>Type</th><th>Table.Column</th>
            <th>Severity</th><th>Threshold</th><th>Alert</th><th>Quarantine</th><th>Active</th><th>Actions</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in items" :key="r.id">
            <td><strong>{{ r.name }}</strong></td>
            <td><span class="badge blue">{{ r.rule_type }}</span></td>
            <td class="mono">{{ r.table_name }}.{{ r.column_name || '*' }}</td>
            <td><span class="badge" :class="sevClass(r.severity)">{{ r.severity }}</span></td>
            <td>{{ r.threshold }}</td>
            <td>{{ r.alert_on_failure ? '✓' : '✗' }}</td>
            <td>{{ r.quarantine_on_failure ? '✓' : '✗' }}</td>
            <td><span class="badge" :class="r.is_active ? 'green' : 'muted'">{{ r.is_active ? 'on' : 'off' }}</span></td>
            <td class="actions">
              <button class="btn-sm" @click="edit(r)">Edit</button>
              <button class="btn-sm danger" @click="remove(r.id)">Del</button>
            </td>
          </tr>
        </tbody>
      </table>
      <p class="empty" v-else>No quality rules found</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import api from '../api/quality'
import type { QualityRule, QualityRuleCreate, QualityRuleUpdate, RuleTemplate } from '../types'

const ruleTypes: string[] = ['completeness', 'uniqueness', 'validity', 'consistency', 'timeliness', 'accuracy', 'custom']
const items = ref<QualityRule[]>([])
const showForm = ref<boolean>(false)
const showTemplates = ref<boolean>(false)
const editing = ref<string | null>(null)
const form = ref<QualityRuleCreate & QualityRuleUpdate>(defaults())
const templates = ref<RuleTemplate[]>([])
const templateInputs = ref<Record<string, { table_name: string; column_name: string }>>({})

function initTemplateInputs(tmpls: RuleTemplate[]): void {
  const inputs: Record<string, { table_name: string; column_name: string }> = {}
  tmpls.forEach(t => { inputs[t.name] = { table_name: '', column_name: '' } })
  templateInputs.value = inputs
}

function defaults(): QualityRuleCreate & QualityRuleUpdate {
  return { name: '', table_name: '', rule_type: 'completeness', severity: 'medium', column_name: '', expression: '', threshold: 0, alert_on_failure: true, quarantine_on_failure: false }
}

function sevClass(s: string): string {
  const map: Record<string, string> = { critical: 'red', high: 'yellow', medium: 'blue', low: 'muted' }
  return map[s] || 'muted'
}

async function load(): Promise<void> {
  items.value = (await api.listRules()).data
  if (!templates.value.length) {
    templates.value = (await api.listTemplates()).data
    initTemplateInputs(templates.value)
  }
}

function edit(r: QualityRule): void {
  editing.value = r.id
  form.value = { name: r.name, table_name: r.table_name, rule_type: r.rule_type, severity: r.severity, column_name: r.column_name || '', expression: r.expression, threshold: r.threshold, alert_on_failure: r.alert_on_failure, quarantine_on_failure: r.quarantine_on_failure }
  showForm.value = true
}

async function save(): Promise<void> {
  if (editing.value) {
    await api.updateRule(editing.value, form.value)
  } else {
    await api.createRule(form.value as QualityRuleCreate)
  }
  showForm.value = false; editing.value = null; form.value = defaults()
  await load()
}

async function remove(id: string): Promise<void> {
  if (!confirm('Delete this rule?')) return
  await api.deleteRule(id)
  await load()
}

async function applyTemplate(t: RuleTemplate): Promise<void> {
  const input = templateInputs.value[t.name]
  if (!input.table_name) { alert('Table name is required'); return }
  const params: Record<string, unknown> = { table_name: input.table_name }
  if (t.requires_column) params.column_name = input.column_name
  try {
    await api.applyTemplate(t.name, params)
    input.table_name = ''; input.column_name = ''
    await load()
  } catch { alert('Failed to apply template') }
}

onMounted(load)
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; }
.page-title { font-size: 24px; font-weight: 700; }
.header-actions { display: flex; gap: 8px; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px; margin-bottom: 16px; }
.card-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.field { display: flex; flex-direction: column; gap: 4px; }
.field.full { grid-column: 1 / -1; }
.field label { font-size: 12px; color: var(--muted); }
.field input, .field select { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; color: var(--text); font-size: 13px; }
.field input[type="checkbox"] { width: auto; margin-right: 6px; }
.form-actions { grid-column: 1 / -1; }
.btn { padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; color: #fff; }
.btn.primary { background: var(--primary); }
.btn.primary:hover { background: var(--primary-hover); }
.btn.secondary { background: transparent; border: 1px solid var(--border); color: var(--text); }
.btn-sm { padding: 4px 10px; border: 1px solid var(--border); border-radius: 4px; background: transparent; color: var(--text); cursor: pointer; font-size: 12px; margin-right: 4px; }
.btn-sm.danger { border-color: var(--red); color: var(--red); }
.btn-sm.blue { border-color: var(--blue); color: var(--blue); }
.templates-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 12px; }
.template-card { background: var(--bg); border: 1px solid var(--border); border-radius: 8px; padding: 14px; }
.template-name { font-weight: 600; font-size: 14px; margin-bottom: 4px; }
.template-desc { font-size: 12px; color: var(--muted); margin-bottom: 8px; }
.template-meta { display: flex; gap: 6px; margin-bottom: 10px; }
.template-form { display: flex; gap: 6px; flex-wrap: wrap; }
.template-form input { flex: 1; min-width: 80px; background: var(--card); border: 1px solid var(--border); border-radius: 4px; padding: 4px 8px; color: var(--text); font-size: 12px; }
.table { width: 100%; border-collapse: collapse; font-size: 13px; }
.table th { text-align: left; color: var(--muted); font-weight: 500; padding: 10px 12px; border-bottom: 1px solid var(--border); }
.table td { padding: 10px 12px; border-bottom: 1px solid var(--border); }
.badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600; }
.badge.green { background: rgba(34,197,94,.15); color: var(--green); }
.badge.red { background: rgba(239,68,68,.15); color: var(--red); }
.badge.yellow { background: rgba(234,179,8,.15); color: var(--yellow); }
.badge.blue { background: rgba(59,130,246,.15); color: var(--blue); }
.badge.muted { background: rgba(139,143,163,.15); color: var(--muted); }
.mono { font-family: monospace; font-size: 12px; }
.actions { white-space: nowrap; }
.empty { color: var(--muted); font-size: 13px; padding: 20px 0; text-align: center; }
</style>
