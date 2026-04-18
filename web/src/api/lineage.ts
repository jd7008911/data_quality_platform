import client from './client'
import type { LineageEntry, LineageCreate } from '../types'

const BASE = '/api/v1/lineage'

export default {
  list(params: Record<string, unknown> = {}) {
    return client.get<LineageEntry[]>(BASE, { params })
  },
  create(data: LineageCreate) {
    return client.post<LineageEntry>(BASE, data)
  },
  upstream(table: string, params: Record<string, unknown> = {}) {
    return client.get<LineageEntry[]>(`${BASE}/upstream/${table}`, { params })
  },
  downstream(table: string, params: Record<string, unknown> = {}) {
    return client.get<LineageEntry[]>(`${BASE}/downstream/${table}`, { params })
  },
}
