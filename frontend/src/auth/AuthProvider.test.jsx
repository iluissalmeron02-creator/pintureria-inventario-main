import { act, renderHook, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api/client.js', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
  configurarManejadorSesionExpirada: vi.fn(() => vi.fn()),
}))

import client, { configurarManejadorSesionExpirada } from '../api/client.js'
import { guardarTokens, leerAccessToken, leerRefreshToken } from '../api/tokens.js'
import { AuthProvider } from './AuthProvider.jsx'
import { useAuth } from './contexto.js'

const perfil = {
  id: 7,
  username: 'ana',
  nombre: 'Ana Pérez',
  email: 'ana@colormax.test',
  is_active: true,
  is_superuser: false,
  roles: ['Vendedor'],
}

function Envoltorio({ children }) {
  return (
    <MemoryRouter>
      <AuthProvider>{children}</AuthProvider>
    </MemoryRouter>
  )
}

function montar() {
  return renderHook(() => useAuth(), { wrapper: Envoltorio })
}

beforeEach(() => {
  client.get.mockReset()
  client.post.mockReset()
  configurarManejadorSesionExpirada.mockReset()
  configurarManejadorSesionExpirada.mockReturnValue(vi.fn())
  localStorage.clear()
})

describe('AuthProvider', () => {
  it('termina la carga sin usuario cuando no hay sesión guardada', async () => {
    const { result } = montar()

    await waitFor(() => expect(result.current.cargando).toBe(false))

    expect(result.current.usuario).toBeNull()
    expect(client.get).not.toHaveBeenCalled()
  })

  it('restaura la sesión consultando /auth/me/', async () => {
    guardarTokens({ access: 'access-1', refresh: 'refresh-1' })
    client.get.mockResolvedValue({ data: perfil })

    const { result } = montar()

    await waitFor(() => expect(result.current.usuario).toEqual(perfil))

    expect(client.get).toHaveBeenCalledWith('/auth/me/')
    expect(result.current.cargando).toBe(false)
  })

  it('inicia sesión, guarda los tokens y carga el perfil', async () => {
    client.post.mockResolvedValue({
      data: { access: 'access-2', refresh: 'refresh-2' },
    })
    client.get.mockResolvedValue({ data: perfil })

    const { result } = montar()
    await waitFor(() => expect(result.current.cargando).toBe(false))

    let devuelto
    await act(async () => {
      devuelto = await result.current.login('ana', 'clave-segura')
    })

    expect(client.post).toHaveBeenCalledWith('/auth/token/', {
      username: 'ana',
      password: 'clave-segura',
    })
    expect(devuelto).toEqual(perfil)
    expect(result.current.usuario).toEqual(perfil)
    expect(leerAccessToken()).toBe('access-2')
    expect(leerRefreshToken()).toBe('refresh-2')
  })

  it('no inicia sesión con credenciales inválidas', async () => {
    const error = {
      response: {
        status: 401,
        data: {
          error: {
            codigo: 'credenciales_invalidas',
            mensaje: 'Usuario o contraseña incorrectos.',
          },
        },
      },
    }
    client.post.mockRejectedValue(error)

    const { result } = montar()
    await waitFor(() => expect(result.current.cargando).toBe(false))

    await act(async () => {
      await expect(result.current.login('ana', 'mala')).rejects.toBe(error)
    })

    expect(result.current.usuario).toBeNull()
    expect(leerAccessToken()).toBeNull()
    expect(leerRefreshToken()).toBeNull()
  })

  it('cierra la sesión y limpia los tokens', async () => {
    client.post.mockResolvedValue({
      data: { access: 'access-3', refresh: 'refresh-3' },
    })
    client.get.mockResolvedValue({ data: perfil })

    const { result } = montar()
    await waitFor(() => expect(result.current.cargando).toBe(false))

    await act(async () => {
      await result.current.login('ana', 'clave-segura')
    })

    act(() => {
      result.current.logout()
    })

    expect(result.current.usuario).toBeNull()
    expect(leerAccessToken()).toBeNull()
    expect(leerRefreshToken()).toBeNull()
    expect(client.post).toHaveBeenLastCalledWith(
      '/auth/logout/',
      { refresh: 'refresh-3' },
      { headers: { Authorization: 'Bearer access-3' } },
    )
  })

  it('limpia la sesión local aunque el logout del backend falle', async () => {
    client.post.mockResolvedValueOnce({
      data: { access: 'access-5', refresh: 'refresh-5' },
    })
    client.post.mockRejectedValueOnce(new Error('Sin conexión'))
    client.get.mockResolvedValue({ data: perfil })

    const { result } = montar()
    await waitFor(() => expect(result.current.cargando).toBe(false))

    await act(async () => {
      await result.current.login('ana', 'clave-segura')
    })

    act(() => {
      result.current.logout()
    })

    await waitFor(() => expect(client.post).toHaveBeenCalledTimes(2))

    expect(result.current.usuario).toBeNull()
    expect(leerAccessToken()).toBeNull()
    expect(leerRefreshToken()).toBeNull()
  })

  it('reacciona al aviso de sesión expirada del cliente HTTP', async () => {
    guardarTokens({ access: 'access-4', refresh: 'refresh-4' })
    client.get.mockResolvedValue({ data: perfil })

    const { result } = montar()
    await waitFor(() => expect(result.current.usuario).toEqual(perfil))

    const avisarSesionExpirada = configurarManejadorSesionExpirada.mock.calls.at(-1)[0]

    act(() => {
      avisarSesionExpirada()
    })

    expect(result.current.usuario).toBeNull()
  })
})
