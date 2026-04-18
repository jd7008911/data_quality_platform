import client from './client'
import type { SchemaDriftRequest, SchemaDriftResult, VolumeAnomalyRequest, VolumeAnomalyResult, ValueAnomalyRequest, ValueAnomalyResult } from '../types'

const BASE = '/api/v1/variance'

export default {
  schemaDrift(data: SchemaDriftRequest) {
    return client.post<SchemaDriftResult>(`${BASE}/schema-drift`, data)
  },
  volumeAnomaly(data: VolumeAnomalyRequest) {
    return client.post<VolumeAnomalyResult>(`${BASE}/volume-anomaly`, data)
  },
  valueAnomaly(data: ValueAnomalyRequest) {
    return client.post<ValueAnomalyResult>(`${BASE}/value-anomaly`, data)
  },
}
