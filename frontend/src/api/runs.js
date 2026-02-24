import client from './client'

export async function createRun(runData) {
  const response = await client.post('/pipeline/run', runData)
  return response.data
}

export async function listRuns(params = {}) {
  const response = await client.get('/runs', { params })
  return response.data
}

export async function getRun(runId) {
  const response = await client.get(`/runs/${runId}`)
  return response.data
}

export async function getRunSummary(runId) {
  const response = await client.get(`/summary/${runId}`)
  return response.data
}

export async function listNotebookOutputs(runId) {
  const response = await client.get(`/runs/${runId}/notebook-outputs`)
  return response.data
}

export async function downloadNotebookOutput(runId, outputKey) {
  return client.get(`/runs/${runId}/notebook-outputs/${encodeURIComponent(outputKey)}/download`, {
    responseType: 'blob',
  })
}

export async function listRunArchive(runId) {
  const response = await client.get(`/runs/${runId}/archive`)
  return response.data
}

export async function downloadArchiveFile(runId, path) {
  return client.get(`/runs/${runId}/archive/download`, {
    params: { path },
    responseType: 'blob',
  })
}

export async function getSalesTeams() {
  const response = await client.get('/sales-teams')
  return response.data
}

export async function getConfig() {
  const response = await client.get('/config')
  return response.data
}
