import client from './client.js'

export const RUTAS_INVENTARIO = {
  existencias: '/presentaciones/',
  movimientos: '/inventario/movimientos/',
  ajustes: '/inventario/ajustes/',
}

function rutaDe(recurso) {
  const ruta = RUTAS_INVENTARIO[recurso]
  if (!ruta) {
    throw new Error(`Recurso de inventario desconocido: ${recurso}`)
  }
  return ruta
}

function limpiarParametros(parametros = {}) {
  return Object.fromEntries(
    Object.entries(parametros).filter(
      ([, valor]) => valor !== undefined && valor !== null && valor !== '',
    ),
  )
}

export async function listarInventario(recurso, parametros = {}) {
  const { data } = await client.get(rutaDe(recurso), {
    params: limpiarParametros(parametros),
  })
  return data
}

export async function obtenerInventario(recurso, id) {
  const { data } = await client.get(`${rutaDe(recurso)}${id}/`)
  return data
}

export async function crearAjuste(datos) {
  const { data } = await client.post(RUTAS_INVENTARIO.ajustes, datos)
  return data
}
