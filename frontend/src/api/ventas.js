import client from './client.js'

function limpiarParametros(parametros = {}) {
  return Object.fromEntries(
    Object.entries(parametros).filter(([, valor]) => valor !== undefined && valor !== null && valor !== ''),
  )
}

export async function listarMetodosPago() {
  const { data } = await client.get('/ventas/metodos-pago/')
  return data
}

export async function obtenerTasaDia() {
  const { data } = await client.get('/ventas/tasa-dia/')
  return data
}

export async function obtenerConfiguracionVentas() {
  const { data } = await client.get('/ventas/configuracion/')
  return data
}

export async function actualizarConfiguracionVentas(descuentoMaximoVendedor) {
  const { data } = await client.post('/ventas/configuracion/', {
    descuento_maximo_vendedor: descuentoMaximoVendedor,
  })
  return data
}

export async function listarVentas(parametros = {}) {
  const { data } = await client.get('/ventas/', { params: limpiarParametros(parametros) })
  return data
}

export async function obtenerVenta(id) {
  const { data } = await client.get(`/ventas/${id}/`)
  return data
}

export async function crearVenta(datos) {
  const { data } = await client.post('/ventas/', datos)
  return data
}

export async function anularVenta(id, motivo) {
  const { data } = await client.post(`/ventas/${id}/anular/`, { motivo })
  return data
}

export async function listarTasasCambio() {
  const { data } = await client.get('/ventas/tasas/')
  return data
}

export async function sincronizarTasaBcv() {
  const { data } = await client.post('/ventas/sincronizar-bcv/', {})
  return data
}

export async function registrarTasaCambio(fecha, valor) {
  const { data } = await client.post('/ventas/tasa-dia/', { fecha, valor })
  return data
}
