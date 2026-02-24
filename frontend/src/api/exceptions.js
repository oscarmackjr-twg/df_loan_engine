import client from './client'

export async function listExceptions(params = {}) {
  const response = await client.get('/exceptions', { params })
  return response.data
}

export async function exportExceptions(params = {}) {
  return client.get('/exceptions/export', {
    params,
    responseType: 'blob',
  })
}
