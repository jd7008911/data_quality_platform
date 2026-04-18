<template>
  <div>
    <h1 class="page-title">Variance Detection</h1>

    <div class="grid-2col">
      <div class="card">
        <h3 class="card-title">Schema Drift Detection</h3>
        <form @submit.prevent="checkDrift">
          <div class="field">
            <label>Previous Schema (JSON)</label>
            <textarea v-model="driftForm.previous" rows="4" placeholder='{"id": "integer", "name": "varchar"}'></textarea>
          </div>
          <div class="field">
            <label>Current Schema (JSON)</label>
            <textarea v-model="driftForm.current" rows="4" placeholder='{"id": "integer", "name": "varchar", "phone": "varchar"}'></textarea>
          </div>
          <button type="submit" class="btn primary" :disabled="driftLoading">{{ driftLoading ? 'Checking…' : 'Detect Drift' }}</button>
        </form>
        <div v-if="driftResult" class="result-box" :class="driftResult.has_drift ? 'warn' : 'ok'">
          <div class="result-header">
            <span class="result-icon">{{ driftResult.has_drift ? '⚠️' : '✅' }}</span>
            <strong>{{ driftResult.has_drift ? 'Drift Detected' : 'No Drift' }}</strong>
          </div>
          <div v-if="driftResult.has_drift" class="result-details">
            <div v-if="driftResult.columns_added?.length"><span class="label green">Added:</span> {{ driftResult.columns_added.join(', ') }}</div>
            <div v-if="driftResult.columns_removed?.length"><span class="label red">Removed:</span> {{ driftResult.columns_removed.join(', ') }}</div>
            <div v-if="driftResult.type_changes && Object.keys(driftResult.type_changes).length">
              <span class="label yellow">Changed:</span>
              <span v-for="(v, k) in driftResult.type_changes" :key="k" class="mono">{{ k }}: {{ v.previous }} → {{ v.current }}; </span>
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <h3 class="card-title">Volume Anomaly Detection</h3>
        <form @submit.prevent="checkVolume">
          <div class="field">
            <label>Current Row Count</label>
            <input type="number" v-model.number="volForm.current_count" required />
          </div>
          <div class="field">
            <label>Historical Counts (comma-separated)</label>
            <input v-model="volForm.historicalStr" placeholder="100, 110, 95, 105, 100" required />
          </div>
          <div class="field">
            <label>Threshold (0–1)</label>
            <input type="number" step="0.01" v-model.number="volForm.threshold" />
          </div>
          <button type="submit" class="btn primary" :disabled="volLoading">{{ volLoading ? 'Checking…' : 'Detect Anomaly' }}</button>
        </form>
        <div v-if="volResult" class="result-box" :class="volResult.is_anomaly ? 'warn' : 'ok'">
          <div class="result-header">
            <span class="result-icon">{{ volResult.is_anomaly ? '🚨' : '✅' }}</span>
            <strong>{{ volResult.is_anomaly ? 'Anomaly Detected' : 'Normal' }}</strong>
          </div>
          <div class="result-details">
            <div>Current: <strong>{{ volResult.current_count }}</strong> | Average: <strong>{{ volResult.historical_average }}</strong></div>
            <div>Deviation: <strong :class="volResult.is_anomaly ? 'red-text' : ''">{{ volResult.deviation_pct }}%</strong></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import api from '../api/variance'
import type { SchemaDriftResult, VolumeAnomalyResult } from '../types'

interface DriftForm {
  previous: string
  current: string
}

interface VolForm {
  current_count: number
  historicalStr: string
  threshold: number
}

const driftForm = ref<DriftForm>({ previous: '', current: '' })
const driftResult = ref<SchemaDriftResult | null>(null)
const driftLoading = ref<boolean>(false)

const volForm = ref<VolForm>({ current_count: 0, historicalStr: '', threshold: 0.5 })
const volResult = ref<VolumeAnomalyResult | null>(null)
const volLoading = ref<boolean>(false)

async function checkDrift(): Promise<void> {
  let prev: Record<string, string>, cur: Record<string, string>
  try { prev = JSON.parse(driftForm.value.previous); cur = JSON.parse(driftForm.value.current) }
  catch { alert('Invalid JSON'); return }
  driftLoading.value = true
  try {
    const { data } = await api.schemaDrift({ previous_schema: prev, current_schema: cur })
    driftResult.value = data
  } finally { driftLoading.value = false }
}

async function checkVolume(): Promise<void> {
  const counts = volForm.value.historicalStr.split(',').map(s => parseInt(s.trim())).filter(n => !isNaN(n))
  if (!counts.length) { alert('Enter historical counts'); return }
  volLoading.value = true
  try {
    const { data } = await api.volumeAnomaly({ current_count: volForm.value.current_count, historical_counts: counts, threshold: volForm.value.threshold })
    volResult.value = data
  } finally { volLoading.value = false }
}
</script>

<style scoped>
.page-title { font-size: 24px; font-weight: 700; margin-bottom: 24px; }
.grid-2col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 20px; }
.card-title { font-size: 15px; font-weight: 600; margin-bottom: 16px; }
.field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; }
.field label { font-size: 12px; color: var(--muted); }
.field input, .field textarea { background: var(--bg); border: 1px solid var(--border); border-radius: 6px; padding: 8px 12px; color: var(--text); font-size: 13px; font-family: inherit; }
.btn { padding: 8px 16px; border: none; border-radius: 6px; cursor: pointer; font-size: 13px; font-weight: 600; color: #fff; margin-bottom: 16px; }
.btn.primary { background: var(--primary); }
.btn:disabled { opacity: 0.5; cursor: not-allowed; }
.result-box { padding: 16px; border-radius: 8px; margin-top: 4px; }
.result-box.warn { background: rgba(234,179,8,.08); border: 1px solid rgba(234,179,8,.3); }
.result-box.ok { background: rgba(34,197,94,.08); border: 1px solid rgba(34,197,94,.3); }
.result-header { display: flex; align-items: center; gap: 8px; margin-bottom: 8px; font-size: 14px; }
.result-icon { font-size: 18px; }
.result-details { font-size: 13px; color: var(--muted); }
.result-details div { margin-bottom: 4px; }
.label { font-weight: 600; margin-right: 4px; }
.label.green { color: var(--green); }
.label.red { color: var(--red); }
.label.yellow { color: var(--yellow); }
.mono { font-family: monospace; font-size: 12px; }
.red-text { color: var(--red); }
</style>
