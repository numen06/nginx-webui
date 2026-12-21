import api from './index'

export interface DnsRecordInput {
  rr: string
  type: string
  value: string
  ttl: number
  priority: number
  line: string
  confirm_acme?: boolean
}

export interface DnsRecord {
  RecordId: string
  RR: string
  Type: string
  Value: string
  TTL: number
  Priority?: number
  Line?: string
  Status?: string
  Locked?: boolean
}

export const aliyunDnsRecordsApi = {
  list(page = 1, pageSize = 20) {
    return api.get('/aliyun-dns/records', { params: { page, page_size: pageSize } })
  },
  create(record: DnsRecordInput) {
    return api.post('/aliyun-dns/records', record)
  },
  update(recordId: string, record: DnsRecordInput) {
    return api.put(`/aliyun-dns/records/${recordId}`, record)
  },
  remove(recordId: string, confirmAcme = false) {
    return api.delete(`/aliyun-dns/records/${recordId}`, { params: { confirm_acme: confirmAcme } })
  },
}
