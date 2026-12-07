import { useCallback, useEffect, useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'

import client, { configurarManejadorSesionExpirada } from '../api/client.js'
import {
  guardarTokens,
  haySesionGuardada,
  leerAccessToken,
  leerRefreshToken,
  limpiarTokens,
} from '../api/tokens.js'
import { AuthContext } from './contexto.js'

export function AuthProvider({ children }) {
  const [usuario, setUsuario] = useState(null)
  const [cargando, setCargando] = useState(true)
  const navigate = useNavigate()

  const logout = useCallback(() => {
    const access = leerAccessToken()
    const refresh = leerRefreshToken()

    limpiarTokens()
    setUsuario(null)
    navigate('/login', { replace: true })

    // La revocación es best-effort: la sesión local se cierra siempre, aunque
    // el backend no responda o el token ya no sea válido.
    if (refresh) {
      client
        .post(
          '/auth/logout/',
          { refresh },
          { headers: access ? { Authorization: `Bearer ${access}` } : undefined },
        )
        .catch(() => {})
    }
  }, [navigate])

  useEffect(() => {
    return configurarManejadorSesionExpirada(() => {
      limpiarTokens()
      setUsuario(null)
      navigate('/login', { replace: true })
    })
  }, [navigate])

  useEffect(() => {
    let activo = true

    async function restaurarSesion() {
      if (!haySesionGuardada()) {
        if (activo) {
          setCargando(false)
        }
        return
      }

      try {
        const { data } = await client.get('/auth/me/')
        if (activo) {
          setUsuario(data)
        }
      } catch (error) {
        if (error?.response?.status === 401 || error?.response?.status === 403) {
          limpiarTokens()
        }
        if (activo) {
          setUsuario(null)
        }
      } finally {
        if (activo) {
          setCargando(false)
        }
      }
    }

    restaurarSesion()

    return () => {
      activo = false
    }
  }, [])

  const login = useCallback(async (username, password) => {
    const { data: tokens } = await client.post('/auth/token/', { username, password })
    guardarTokens(tokens)

    try {
      const { data: perfil } = await client.get('/auth/me/')
      setUsuario(perfil)
      return perfil
    } catch (error) {
      limpiarTokens()
      setUsuario(null)
      throw error
    }
  }, [])

  const valor = useMemo(
    () => ({ usuario, cargando, login, logout }),
    [usuario, cargando, login, logout],
  )

  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>
}
