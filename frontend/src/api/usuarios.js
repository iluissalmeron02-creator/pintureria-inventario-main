import client from './client.js'

function limpiarParametros(parametros = {}) {
  return Object.fromEntries(
    Object.entries(parametros).filter(([, valor]) => valor !== undefined && valor !== null && valor !== ''),
  )
}

export async function listarUsuarios(parametros = {}) {
  const { data } = await client.get('/usuarios/', { params: limpiarParametros(parametros) })
  return data
}

export async function obtenerUsuario(id) {
  const { data } = await client.get(`/usuarios/${id}/`)
  return data
}

export async function crearUsuario(datos) {
  const { data } = await client.post('/usuarios/', datos)
  return data
}

export async function actualizarUsuario(id, datos) {
  const { data } = await client.patch(`/usuarios/${id}/`, datos)
  return data
}

export async function cambiarActivoUsuario(id, isActive) {
  return actualizarUsuario(id, { is_active: isActive })
}

export async function listarRolesUsuario() {
  const { data } = await client.get('/usuarios/roles/')
  return data
}
