import { useCallback, useEffect, useMemo, useState } from 'react'
import { tokenStore } from '../../services/apiClient.js'
import { authService } from '../../services/authService.js'
import { AuthContext } from './authContext.js'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [status, setStatus] = useState(() => (tokenStore.get() ? 'checking' : 'signed-out'))

  useEffect(() => {
    if (status !== 'checking') return undefined
    const controller = new AbortController()
    authService
      .me(controller.signal)
      .then((me) => {
        setUser(me)
        setStatus('signed-in')
      })
      .catch((error) => {
        if (error.name === 'AbortError') return
        tokenStore.clear()
        setStatus('signed-out')
      })
    return () => controller.abort()
  }, [status])

  const login = useCallback(async (credentials) => {
    const result = await authService.login(credentials)
    tokenStore.set(result.access_token)
    setUser(result.user)
    setStatus('signed-in')
    return result.user
  }, [])

  const register = useCallback(
    async (data) => {
      await authService.register(data)
      return login({ email: data.email, password: data.password })
    },
    [login],
  )

  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
    setStatus('signed-out')
  }, [])

  const value = useMemo(
    () => ({ user, status, login, register, logout }),
    [user, status, login, register, logout],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
