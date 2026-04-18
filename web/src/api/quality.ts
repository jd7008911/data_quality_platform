import client from './client'
import type { QualityRule, QualityRuleCreate, QualityRuleUpdate, QualityResult, QuarantineRecord, RuleTemplate, QualityReport } from '../types'

const BASE = '/api/v1/quality'

export default {
  listRules(params: Record<string, unknown> = {}) {
    return client.get<QualityRule[]>(`${BASE}/rules`, { params })
  },
  getRule(id: string) {
    return client.get<QualityRule>(`${BASE}/rules/${id}`)
  },
  createRule(data: QualityRuleCreate) {
    return client.post<QualityRule>(`${BASE}/rules`, data)
  },
  updateRule(id: string, data: QualityRuleUpdate) {
    return client.patch<QualityRule>(`${BASE}/rules/${id}`, data)
  },
  deleteRule(id: string) {
    return client.delete(`${BASE}/rules/${id}`)
  },
  evaluateRule(id: string) {
    return client.post<QualityResult>(`${BASE}/rules/${id}/evaluate`)
  },
  evaluateAll(params: Record<string, unknown> = {}) {
    return client.post<QualityResult[]>(`${BASE}/evaluate`, {}, { params })
  },
  listResults(params: Record<string, unknown> = {}) {
    return client.get<QualityResult[]>(`${BASE}/results`, { params })
  },
  listQuarantine(params: Record<string, unknown> = {}) {
    return client.get<QuarantineRecord[]>(`${BASE}/quarantine`, { params })
  },
  resolveQuarantine(id: string) {
    return client.patch<QuarantineRecord>(`${BASE}/quarantine/${id}/resolve`)
  },
  listTemplates() {
    return client.get<RuleTemplate[]>(`${BASE}/templates`)
  },
  applyTemplate(templateName: string, params: Record<string, unknown>) {
    return client.post<QualityRule>(`${BASE}/templates/${templateName}/apply`, null, { params })
  },
  reportSummary(params: Record<string, unknown> = {}) {
    return client.get<QualityReport[]>(`${BASE}/reports/summary`, { params })
  },
}
