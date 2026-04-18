import client from './client'
import type { HealthResponse } from '../types'

export default {
  check() {
    return client.get<HealthResponse>('/health')
  },
}
