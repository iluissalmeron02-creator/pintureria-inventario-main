import axios from 'axios'

import { guardarTokens, leerAccessToken, leerRefreshToken, limpiarTokens } from './tokens.js'

const BASE_URL = import.meta.env.VITE_API_URL ?? '/api'

const client = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Cliente sin interceptores para renovar el token sin entrar en un ciclo.
const refreshClient = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

let refrescoEnCurso = null
let manejadorSesionExpirada = null

export function configurarManejadorSesionExpirada(manejador) {
  manejadorSesionExpirada = manejador
  return () => {
    if (manejadorSesionExpirada === manejador) {
      manejadorSesionExpirada = null
    }
  }
}

function notificarSesionExpirada() {
  if (manejadorSesionExpirada) {
    manejadorSesionExpirada()
    return
  }

  if (typeof window !== 'undefined') {
    window.location.assign('/login')
  }
}

function esRutaDeAutenticacion(config) {
  const url = config?.url ?? ''
  return (
    url.includes('/auth/token/') ||
    url.includes('/auth/token/refresh/') ||
    url.includes('/auth/logout/')
  )
}

function adjuntarToken(config, access) {
  if (!access) {
    return
  }
  config.headers = config.headers ?? {}
  config.headers.Authorization = `Bearer ${access}`
}

client.interceptors.request.use((config) => {
  if (!esRutaDeAutenticacion(config)) {
    adjuntarToken(config, leerAccessToken())
  }
  return config
})

client.interceptors.response.use(
  (respuesta) => respuesta,
  async (error) => {
    const { config, response } = error

    if (
      !config ||
      response?.status !== 401 ||
      config._reintentado ||
      esRutaDeAutenticacion(config)
    ) {
      return Promise.reject(error)
    }

    const refresh = leerRefreshToken()
    if (!refresh) {
      limpiarTokens()
      notificarSesionExpirada()
      return Promise.reject(error)
    }

    config._reintentado = true

    let access
    try {
      if (!refrescoEnCurso) {
        refrescoEnCurso = refreshClient
          .post('/auth/token/refresh/', { refresh })
          .then(({ data }) => {
            guardarTokens({ access: data.access, refresh: data.refresh })
            return data.access
          })
          .finally(() => {
            refrescoEnCurso = null
          })
      }

      access = await refrescoEnCurso
    } catch (errorRefresco) {
      limpiarTokens()
      notificarSesionExpirada()
      return Promise.reject(errorRefresco)
    }

    adjuntarToken(config, access)
    return client(config)
  },
)

export { refreshClient }
export default client
