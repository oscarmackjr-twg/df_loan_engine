import client from './client'

export async function login(username, password) {
  const params = new URLSearchParams()
  params.append('username', username)
  params.append('password', password)

  const response = await client.post('/auth/login', params, {
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
  })
  return response.data
}

export async function getMe() {
  const response = await client.get('/auth/me')
  return response.data
}

export async function registerUser(userData) {
  const response = await client.post('/auth/register', userData)
  return response.data
}

export async function updateUser(userId, userData) {
  const response = await client.put(`/auth/users/${userId}`, userData)
  return response.data
}

export async function listUsers(params = {}) {
  const response = await client.get('/auth/users', { params })
  return response.data
}
