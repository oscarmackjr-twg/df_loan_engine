import { createContext, useCallback, useEffect, useMemo, useState } from 'react'

import { getMe, login as apiLogin } from '../api/auth'

export const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem('user')
    if (!raw) {
      return null
    }

    try {
      return JSON.parse(raw)
    } catch {
      return null
    }
  })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let isMounted = true

    async function bootstrapAuth() {
      const token = localStorage.getItem('access_token')
      if (!token) {
        if (isMounted) {
          setLoading(false)
        }
        return
      }

      try {
        const me = await getMe()
        if (isMounted) {
          setUser(me)
          localStorage.setItem('user', JSON.stringify(me))
        }
      } catch {
        localStorage.removeItem('access_token')
        localStorage.removeItem('user')
        if (isMounted) {
          setUser(null)
        }
      } finally {
        if (isMounted) {
          setLoading(false)
        }
      }
    }

    bootstrapAuth()

    return () => {
      isMounted = false
    }
  }, [])

  const login = useCallback(async (username, password) => {
    setError(null)
    const tokenData = await apiLogin(username, password)
    localStorage.setItem('access_token', tokenData.access_token)
    localStorage.setItem('user', JSON.stringify(tokenData.user))
    setUser(tokenData.user)
    return tokenData
  }, [])

  const logout = useCallback(() => {
    localStorage.removeItem('access_token')
    localStorage.removeItem('user')
    setUser(null)
    window.location.href = '/login'
  }, [])

  const value = useMemo(
    () => ({
      user,
      loading,
      error,
      login,
      logout,
      isAdmin: user?.role === 'admin',
      isAuthenticated: Boolean(user),
    }),
    [user, loading, error, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
