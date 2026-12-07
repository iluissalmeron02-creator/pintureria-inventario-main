const CLAVE_ACCESS = 'colormax_access_token'
const CLAVE_REFRESH = 'colormax_refresh_token'

export function leerAccessToken() {
  return localStorage.getItem(CLAVE_ACCESS)
}

export function leerRefreshToken() {
  return localStorage.getItem(CLAVE_REFRESH)
}

export function guardarTokens({ access, refresh } = {}) {
  if (access) {
    localStorage.setItem(CLAVE_ACCESS, access)
  }
  if (refresh) {
    localStorage.setItem(CLAVE_REFRESH, refresh)
  }
}

export function limpiarTokens() {
  localStorage.removeItem(CLAVE_ACCESS)
  localStorage.removeItem(CLAVE_REFRESH)
}

export function haySesionGuardada() {
  return Boolean(leerAccessToken())
}
