import { AxiosError } from 'axios'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import client, { configurarManejadorSesionExpirada, refreshClient } from './client.js'
import { guardarTokens, leerAccessToken, leerRefreshToken, limpiarTokens } from './tokens.js'

const adaptadorApiOriginal = client.defaults.adapter
const adaptadorRefreshOriginal = refreshClient.defaults.adapter

function respuestaExitosa(config, data, status = 200) {
  return {
    data,
    status,
    statusText: 'OK',
    headers: {},
    config,
    request: {},
  }
}

function respuestaDeError(config, status, data) {
  const respuesta = {
    data,
    status,
    statusText: 'Error',
    headers: {},
    config,
    request: {},
  }
  return new AxiosError('Request failed', AxiosError.ERR_BAD_REQUEST, config, null, respuesta)
}

beforeEach(() => {
  limpiarTokens()
})

afterEach(() => {
  client.defaults.adapter = adaptadorApiOriginal
  refreshClient.defaults.adapter = adaptadorRefreshOriginal
  configurarManejadorSesionExpirada(null)
})

describe('cliente HTTP', () => {
  it('adjunta el access token a las peticiones autenticadas', async () => {
    guardarTokens({ access: 'access-1', refresh: 'refresh-1' })
    let peticion

    client.defaults.adapter = async (config) => {
      peticion = config
      return respuestaExitosa(config, { ok: true })
    }

    await client.get('/auth/me/')

    expect(peticion.headers.get('Authorization')).toBe('Bearer access-1')
  })

  it('no adjunta el token a la ruta de login', async () => {
    guardarTokens({ access: 'access-1', refresh: 'refresh-1' })
    let peticion

    client.defaults.adapter = async (config) => {
      peticion = config
      return respuestaExitosa(config, { access: 'nuevo', refresh: 'nuevo-refresh' })
    }

    await client.post('/auth/token/', { username: 'ana', password: 'clave' })

    expect(peticion.headers.get('Authorization')).toBeUndefined()
  })

  it('refresca el token ante un 401 y reintenta la petición', async () => {
    guardarTokens({ access: 'viejo', refresh: 'refresh-1' })
    let llamadasApi = 0
    let llamadasRefresh = 0

    client.defaults.adapter = async (config) => {
      llamadasApi += 1
      if (config.headers.get('Authorization') === 'Bearer nuevo') {
        return respuestaExitosa(config, { ok: true })
      }
      throw respuestaDeError(config, 401, { detail: 'Token expirado' })
    }

    refreshClient.defaults.adapter = async (config) => {
      llamadasRefresh += 1
      expect(config.url).toBe('/auth/token/refresh/')
      return respuestaExitosa(config, { access: 'nuevo', refresh: 'refresh-2' })
    }

    const respuesta = await client.get('/auth/me/')

    expect(respuesta.data).toEqual({ ok: true })
    expect(llamadasApi).toBe(2)
    expect(llamadasRefresh).toBe(1)
    expect(leerAccessToken()).toBe('nuevo')
    expect(leerRefreshToken()).toBe('refresh-2')
  })

  it('comparte un solo refresh entre peticiones concurrentes', async () => {
    guardarTokens({ access: 'viejo', refresh: 'refresh-1' })
    let llamadasRefresh = 0
    let resolverRefresh

    const refreshPendiente = new Promise((resolver) => {
      resolverRefresh = resolver
    })

    client.defaults.adapter = async (config) => {
      if (config.headers.get('Authorization') === 'Bearer nuevo') {
        return respuestaExitosa(config, { url: config.url })
      }
      throw respuestaDeError(config, 401, { detail: 'Token expirado' })
    }

    refreshClient.defaults.adapter = async (config) => {
      llamadasRefresh += 1
      await refreshPendiente
      return respuestaExitosa(config, { access: 'nuevo', refresh: 'refresh-2' })
    }

    const primera = client.get('/uno')
    const segunda = client.get('/dos')

    await vi.waitFor(() => expect(llamadasRefresh).toBe(1))
    resolverRefresh()

    const respuestas = await Promise.all([primera, segunda])

    expect(llamadasRefresh).toBe(1)
    expect(respuestas.map((respuesta) => respuesta.data.url)).toEqual(['/uno', '/dos'])
  })

  it('no intenta renovar la sesión cuando falla el logout', async () => {
    guardarTokens({ access: 'viejo', refresh: 'refresh-1' })
    const manejador = vi.fn()
    let llamadasRefresh = 0
    configurarManejadorSesionExpirada(manejador)

    client.defaults.adapter = async (config) => {
      throw respuestaDeError(config, 401, { detail: 'Access expirado' })
    }

    refreshClient.defaults.adapter = async (config) => {
      llamadasRefresh += 1
      return respuestaExitosa(config, { access: 'nuevo', refresh: 'refresh-2' })
    }

    await expect(
      client.post(
        '/auth/logout/',
        { refresh: 'refresh-1' },
        { headers: { Authorization: 'Bearer viejo' } },
      ),
    ).rejects.toBeTruthy()

    expect(llamadasRefresh).toBe(0)
    expect(manejador).not.toHaveBeenCalled()
  })

  it('no cierra la sesión si el reintento falla con un error distinto de 401', async () => {
    guardarTokens({ access: 'viejo', refresh: 'refresh-1' })
    const manejador = vi.fn()
    configurarManejadorSesionExpirada(manejador)

    client.defaults.adapter = async (config) => {
      if (config.headers.get('Authorization') === 'Bearer nuevo') {
        throw respuestaDeError(config, 500, { detail: 'Fallo del servidor' })
      }
      throw respuestaDeError(config, 401, { detail: 'Token expirado' })
    }

    refreshClient.defaults.adapter = async (config) =>
      respuestaExitosa(config, { access: 'nuevo', refresh: 'refresh-2' })

    await expect(client.get('/auth/me/')).rejects.toBeTruthy()

    expect(manejador).not.toHaveBeenCalled()
    expect(leerAccessToken()).toBe('nuevo')
    expect(leerRefreshToken()).toBe('refresh-2')
  })

  it('limpia la sesión y avisa cuando el refresh falla', async () => {
    guardarTokens({ access: 'viejo', refresh: 'refresh-1' })
    const manejador = vi.fn()
    configurarManejadorSesionExpirada(manejador)

    client.defaults.adapter = async (config) => {
      throw respuestaDeError(config, 401, { detail: 'Token expirado' })
    }

    refreshClient.defaults.adapter = async (config) => {
      throw respuestaDeError(config, 401, { detail: 'Refresh inválido' })
    }

    await expect(client.get('/auth/me/')).rejects.toBeTruthy()

    expect(manejador).toHaveBeenCalledTimes(1)
    expect(leerAccessToken()).toBeNull()
    expect(leerRefreshToken()).toBeNull()
  })
})
