import { Navigate, Outlet, useLocation } from 'react-router-dom'

import Cargando from '../components/Cargando.jsx'
import { tieneAlgunRol } from '../utils/roles.js'
import { useAuth } from './contexto.js'

export function RutaProtegida() {
  const { usuario, cargando } = useAuth()
  const ubicacion = useLocation()

  if (cargando) {
    return <Cargando mensaje="Restaurando sesión…" />
  }

  if (!usuario) {
    return (
      <Navigate to="/login" replace state={{ desde: `${ubicacion.pathname}${ubicacion.search}` }} />
    )
  }

  return <Outlet />
}

export function RutaPorRol({ roles = [], children }) {
  const { usuario, cargando } = useAuth()

  if (cargando) {
    return <Cargando mensaje="Verificando permisos…" />
  }

  if (!usuario) {
    return <Navigate to="/login" replace />
  }

  if (!tieneAlgunRol(usuario, roles)) {
    return <Navigate to="/" replace />
  }

  return children ?? <Outlet />
}
