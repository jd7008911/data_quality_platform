import client from './client'
import type { Pipeline, PipelineCreate, PipelineUpdate, PipelineRun } from '../types'

const BASE = '/api/v1/pipelines'

export default {
  list(params: Record<string, unknown> = {}) {
    return client.get<Pipeline[]>(BASE, { params })
  },
  get(id: string) {
    return client.get<Pipeline>(`${BASE}/${id}`)
  },
  create(data: PipelineCreate) {
    return client.post<Pipeline>(BASE, data)
  },
  update(id: string, data: PipelineUpdate) {
    return client.patch<Pipeline>(`${BASE}/${id}`, data)
  },
  delete(id: string) {
    return client.delete(`${BASE}/${id}`)
  },
  execute(id: string, data: Record<string, unknown> = {}) {
    return client.post<PipelineRun>(`${BASE}/${id}/execute`, data)
  },
  runs(id: string, params: Record<string, unknown> = {}) {
    return client.get<PipelineRun[]>(`${BASE}/${id}/runs`, { params })
  },
}
