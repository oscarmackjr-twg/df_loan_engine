import client from './client'

function encodePathSegments(filePath) {
  return String(filePath)
    .split('/')
    .map((segment) => encodeURIComponent(segment))
    .join('/')
}

export async function listFiles(params = {}) {
  const response = await client.get('/files/list', { params })
  return response.data
}

export async function uploadFile(file, path = '', area = 'inputs', onProgress) {
  const formData = new FormData()
  formData.append('file', file)

  const response = await client.post('/files/upload', formData, {
    params: { path, area },
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: (event) => {
      if (!onProgress || !event.total) {
        return
      }
      const pct = Math.round((event.loaded * 100) / event.total)
      onProgress(pct)
    },
  })

  return response.data
}

export async function downloadFile(filePath, area = 'inputs') {
  return client.get(`/files/download/${encodePathSegments(filePath)}`, {
    params: { area },
    responseType: 'blob',
  })
}

export async function getFileUrl(filePath, area = 'inputs', expiresIn = 3600) {
  const response = await client.get(`/files/url/${encodePathSegments(filePath)}`, {
    params: { area, expires_in: expiresIn },
  })
  return response.data
}

export async function deleteFile(filePath, area = 'inputs') {
  const response = await client.delete(`/files/${encodePathSegments(filePath)}`, {
    params: { area },
  })
  return response.data
}

export async function makeDirectory(path, area = 'inputs') {
  const response = await client.post('/files/mkdir', null, {
    params: { path, area },
  })
  return response.data
}
