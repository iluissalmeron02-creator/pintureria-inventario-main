import client from './client.js'

function limpiarParametros(parametros = {}) {
  return Object.fromEntries(
    Object.entries(parametros).filter(([, valor]) => valor !== undefined && valor !== null && valor !== ''),
  )
}

export async function listarProveedores(parametros = {}) {
  const { data } = await client.get('/proveedores/', { params: limpiarParametros(parametros) })
  return data
}

export async function crearProveedor(datos) {
  const { data } = await client.post('/proveedores/', datos)
  return data
}

export async function actualizarProveedor(id, datos) {
  const { data } = await client.patch(`/proveedores/${id}/`, datos)
  return data
}

export async function listarCompras(parametros = {}) {
  const { data } = await client.get('/compras/', { params: limpiarParametros(parametros) })
  return data
}

export async function obtenerCompra(id) {
  const { data } = await client.get(`/compras/${id}/`)
  return data
}

export async function crearCompra(datos) {
  const { data } = await client.post('/compras/', datos)
  return data
}

export async function agregarDetalleCompra(id, datos) {
  const { data } = await client.post(`/compras/${id}/detalles/`, datos)
  return data
}

export async function confirmarCompra(id) {
  const { data } = await client.post(`/compras/${id}/confirmar/`, {})
  return data
}
