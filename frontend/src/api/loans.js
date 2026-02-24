import client from './client'

export async function listLoans(params = {}) {
  const response = await client.get('/loans', { params })
  return response.data
}
