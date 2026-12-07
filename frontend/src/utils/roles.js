export const ADMINISTRADOR = 'Administrador'
export const VENDEDOR = 'Vendedor'
export const ALMACENISTA = 'Almacenista'

export const ROLES_LECTURA_CATALOGO = [ADMINISTRADOR, VENDEDOR, ALMACENISTA]
export const ROLES_EDICION_CATALOGO = [ADMINISTRADOR, ALMACENISTA]
export const ROLES_COSTOS = [ADMINISTRADOR, ALMACENISTA]
export const ROLES_INVENTARIO = [ADMINISTRADOR, ALMACENISTA, VENDEDOR]
export const ROLES_INVENTARIO_GESTION = [ADMINISTRADOR, ALMACENISTA]

export function esAdministrador(usuario) {
  return Boolean(usuario?.is_superuser) || Boolean(usuario?.roles?.includes(ADMINISTRADOR))
}

export function esAlmacenista(usuario) {
  return Boolean(usuario?.is_superuser) || Boolean(usuario?.roles?.includes(ALMACENISTA))
}

export function puedeVender(usuario) {
  return esAdministrador(usuario) || Boolean(usuario?.roles?.includes(VENDEDOR))
}

export function puedeEditarCatalogo(usuario) {
  return tieneAlgunRol(usuario, ROLES_EDICION_CATALOGO)
}

export function puedeVerCostos(usuario) {
  return tieneAlgunRol(usuario, ROLES_COSTOS)
}

export function puedeAccederCatalogo(usuario) {
  return tieneAlgunRol(usuario, ROLES_LECTURA_CATALOGO)
}

export function puedeAccederInventario(usuario) {
  return tieneAlgunRol(usuario, ROLES_INVENTARIO)
}

export function puedeVerKardex(usuario) {
  return tieneAlgunRol(usuario, ROLES_INVENTARIO_GESTION)
}

export function puedeAjustarInventario(usuario) {
  return tieneAlgunRol(usuario, ROLES_INVENTARIO_GESTION)
}

export function tieneAlgunRol(usuario, roles) {
  if (!usuario) {
    return false
  }
  if (usuario.is_superuser) {
    return true
  }
  if (!roles?.length) {
    return true
  }
  return roles.some((rol) => usuario.roles?.includes(rol))
}

export function nombreVisible(usuario) {
  return usuario?.nombre?.trim() || usuario?.username || 'Usuario'
}

export function etiquetaRoles(usuario) {
  if (usuario?.is_superuser) {
    return 'Superusuario'
  }
  return usuario?.roles?.length ? usuario.roles.join(', ') : 'Sin rol asignado'
}
