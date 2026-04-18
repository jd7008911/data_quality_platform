export interface Pipeline {
  id: string
  name: string
  description: string | null
  source_type: string
  source_config: Record<string, unknown>
  destination_type: string
  destination_config: Record<string, unknown>
  schedule: string | null
  status: string
  is_idempotent: boolean
  created_at: string
  updated_at: string
}

export interface PipelineCreate {
  name: string
  description?: string
  source_type: string
  source_config?: Record<string, unknown>
  destination_type: string
  destination_config?: Record<string, unknown>
  schedule?: string
  is_idempotent?: boolean
}

export interface PipelineUpdate {
  name?: string
  description?: string
  source_type?: string
  source_config?: Record<string, unknown>
  destination_type?: string
  destination_config?: Record<string, unknown>
  schedule?: string
  status?: 'active' | 'paused' | 'archived'
  is_idempotent?: boolean
}

export interface PipelineRun {
  id: string
  pipeline_id: string
  status: string
  started_at: string | null
  completed_at: string | null
  rows_processed: number
  rows_failed: number
  error_message: string | null
  idempotency_key: string | null
  created_at: string
}

export interface QualityRule {
  id: string
  name: string
  description: string | null
  rule_type: string
  severity: string
  table_name: string
  column_name: string | null
  expression: string
  parameters: Record<string, unknown> | null
  threshold: number
  is_active: boolean
  alert_on_failure: boolean
  quarantine_on_failure: boolean
  created_at: string
  updated_at: string
}

export interface QualityRuleCreate {
  name: string
  description?: string
  rule_type: string
  severity?: string
  table_name: string
  column_name?: string
  expression: string
  parameters?: Record<string, unknown>
  threshold?: number
  is_active?: boolean
  alert_on_failure?: boolean
  quarantine_on_failure?: boolean
}

export interface QualityRuleUpdate {
  name?: string
  description?: string
  rule_type?: string
  severity?: string
  table_name?: string
  column_name?: string
  expression?: string
  parameters?: Record<string, unknown>
  threshold?: number
  is_active?: boolean
  alert_on_failure?: boolean
  quarantine_on_failure?: boolean
}

export interface QualityResult {
  id: string
  rule_id: string
  run_id: string | null
  passed: boolean
  total_records: number
  failed_records: number
  failure_rate: number
  details: Record<string, unknown> | null
  executed_at: string
  created_at: string
}

export interface QuarantineRecord {
  id: string
  rule_id: string
  run_id: string | null
  source_table: string
  record_data: Record<string, unknown>
  failure_reason: string
  is_resolved: boolean
  resolved_at: string | null
  created_at: string
}

export interface DataContract {
  id: string
  name: string
  description: string | null
  table_name: string
  schema_definition: Record<string, unknown>
  volume_min: number | null
  volume_max: number | null
  freshness_sla_minutes: number | null
  owner: string | null
  status: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface DataContractCreate {
  name: string
  description?: string
  table_name: string
  schema_definition: Record<string, unknown>
  volume_min?: number | null
  volume_max?: number | null
  freshness_sla_minutes?: number | null
  owner?: string
}

export interface DataContractUpdate {
  name?: string
  description?: string
  table_name?: string
  schema_definition?: Record<string, unknown>
  volume_min?: number | null
  volume_max?: number | null
  freshness_sla_minutes?: number | null
  owner?: string
  is_active?: boolean
}

export interface LineageEntry {
  id: string
  pipeline_id: string
  run_id: string | null
  source_table: string
  source_column: string | null
  destination_table: string
  destination_column: string | null
  transformation: string | null
  transformation_metadata: Record<string, unknown> | null
  created_at: string
}

export interface LineageCreate {
  pipeline_id: string
  run_id?: string
  source_table: string
  source_column?: string
  destination_table: string
  destination_column?: string
  transformation?: string
  transformation_metadata?: Record<string, unknown>
}

export interface SchemaDriftRequest {
  previous_schema: Record<string, string>
  current_schema: Record<string, string>
}

export interface SchemaDriftResult {
  has_drift: boolean
  columns_added: string[]
  columns_removed: string[]
  type_changes: Record<string, { previous: string; current: string }>
}

export interface VolumeAnomalyRequest {
  current_count: number
  historical_counts: number[]
  threshold?: number
}

export interface VolumeAnomalyResult {
  is_anomaly: boolean
  current_count: number
  historical_average: number
  deviation_pct: number
  threshold_pct: number
  reason?: string
}

export interface HealthResponse {
  status: string
  version: string
}

export interface RuleTemplate {
  name: string
  description: string
  rule_type: string
  severity: string
  expression: string
  parameters: Record<string, unknown> | null
  threshold: number
  requires_column: boolean
}

export interface QualityReport {
  rule_id: string
  rule_name: string
  rule_type: string
  table_name: string
  severity: string
  total_evaluations: number
  passed_count: number
  failed_count: number
  pass_rate_pct: number | null
  avg_failure_rate_pct: number | null
  worst_failed_records: number | null
  last_evaluated: string | null
  failure_rank: number
}

export interface ContractValidation {
  id: string
  contract_id: string
  run_id: string | null
  passed: boolean
  schema_valid: boolean
  volume_valid: boolean
  freshness_valid: boolean
  violations: Record<string, unknown> | null
  created_at: string
}

export interface ValueAnomalyRequest {
  column_name: string
  current_stats: Record<string, number>
  historical_stats: Record<string, number>
  threshold?: number
}

export interface ValueAnomalyResult {
  column: string
  has_anomalies: boolean
  anomalies: Array<{
    metric: string
    current: number
    historical: number
    z_score: number
  }>
}
