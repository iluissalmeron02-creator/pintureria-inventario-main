import client from './client.js'

export const RUTAS_CATALOGO = {
  categorias: '/categorias/',
  marcas: '/marcas/',
  unidades: '/unidades-medida/',
  colores: '/colores/',
  acabados: '/acabados/',
  formatos: '/formatos-presentacion/',
  productos: '/productos/',
  presentaciones: '/presentaciones/',
}

function rutaDe(recurso) {
  const ruta = RUTAS_CATALOGO[recurso]
  if (!ruta) {
    throw new Error(`Recurso de catálogo desconocido: ${recurso}`)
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

export async function listarCatalogo(recurso, parametros = {}) {
  const { data } = await client.get(rutaDe(recurso), {
    params: limpiarParametros(parametros),
  })
  return data
}

export async function listarCatalogoActivo(recurso, parametros = {}) {
  return listarCatalogo(recurso, { ...parametros, activo: true })
}

export async function obtenerCatalogo(recurso, id) {
  const { data } = await client.get(`${rutaDe(recurso)}${id}/`)
  return data
}

export async function crearCatalogo(recurso, datos) {
  const { data } = await client.post(rutaDe(recurso), datos)
  return data
}

export async function actualizarCatalogo(recurso, id, datos) {
  const { data } = await client.patch(`${rutaDe(recurso)}${id}/`, datos)
  return data
}

export async function cambiarActivoCatalogo(recurso, id, activo) {
  return actualizarCatalogo(recurso, id, { activo })
}
