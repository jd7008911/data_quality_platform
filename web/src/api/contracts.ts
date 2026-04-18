import client from './client'
import type { DataContract, DataContractCreate, DataContractUpdate, ContractValidation } from '../types'

const BASE = '/api/v1/contracts'

export default {
  list(params: Record<string, unknown> = {}) {
    return client.get<DataContract[]>(BASE, { params })
  },
  get(id: string) {
    return client.get<DataContract>(`${BASE}/${id}`)
  },
  create(data: DataContractCreate) {
    return client.post<DataContract>(BASE, data)
  },
  update(id: string, data: DataContractUpdate) {
    return client.patch<DataContract>(`${BASE}/${id}`, data)
  },
  delete(id: string) {
    return client.delete(`${BASE}/${id}`)
  },
  validations(id: string, params: Record<string, unknown> = {}) {
    return client.get<ContractValidation[]>(`${BASE}/${id}/validations`, { params })
  },
  validate(id: string) {
    return client.post<ContractValidation>(`${BASE}/${id}/validate`)
  },
}
