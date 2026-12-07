import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client.js', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    patch: vi.fn(),
  },
}))

import client from './client.js'
import {
  RUTAS_CATALOGO,
  actualizarCatalogo,
  cambiarActivoCatalogo,
  crearCatalogo,
  listarCatalogo,
  listarCatalogoActivo,
  obtenerCatalogo,
} from './catalogo.js'

beforeEach(() => {
  vi.clearAllMocks()
})

describe('API de catálogo', () => {
  it('expone la ruta correcta para cada recurso', () => {
    expect(RUTAS_CATALOGO).toEqual({
      categorias: '/categorias/',
      marcas: '/marcas/',
      unidades: '/unidades-medida/',
      colores: '/colores/',
      acabados: '/acabados/',
      formatos: '/formatos-presentacion/',
      productos: '/productos/',
      presentaciones: '/presentaciones/',
    })
  })

  it('lista con parámetros limpios', async () => {
    client.get.mockResolvedValue({ data: { count: 0, results: [] } })

    const respuesta = await listarCatalogo('unidades', {
      activo: true,
      buscar: '',
      page: 1,
      categoria: null,
      marca: undefined,
    })

    expect(client.get).toHaveBeenCalledWith('/unidades-medida/', {
      params: { activo: true, page: 1 },
    })
    expect(respuesta).toEqual({ count: 0, results: [] })
  })

  it('lista solo registros activos', async () => {
    client.get.mockResolvedValue({ data: { count: 0, results: [] } })

    await listarCatalogoActivo('productos', { buscar: 'esmalte', page: 2 })

    expect(client.get).toHaveBeenCalledWith('/productos/', {
      params: { activo: true, buscar: 'esmalte', page: 2 },
    })
  })

  it('obtiene el detalle de un recurso', async () => {
    client.get.mockResolvedValue({ data: { id: 7, nombre: 'Esmaltes' } })

    const respuesta = await obtenerCatalogo('categorias', 7)

    expect(client.get).toHaveBeenCalledWith('/categorias/7/')
    expect(respuesta).toEqual({ id: 7, nombre: 'Esmaltes' })
  })

  it('crea un registro', async () => {
    client.post.mockResolvedValue({ data: { id: 1 } })

    await crearCatalogo('marcas', { nombre: 'Marca Nueva' })

    expect(client.post).toHaveBeenCalledWith('/marcas/', { nombre: 'Marca Nueva' })
  })

  it('actualiza con PATCH', async () => {
    client.patch.mockResolvedValue({ data: { id: 1 } })

    await actualizarCatalogo('colores', 1, { nombre: 'Rojo' })

    expect(client.patch).toHaveBeenCalledWith('/colores/1/', { nombre: 'Rojo' })
  })

  it('desactiva y reactiva con PATCH', async () => {
    client.patch.mockResolvedValue({ data: { id: 1, activo: false } })

    await cambiarActivoCatalogo('acabados', 1, false)

    expect(client.patch).toHaveBeenCalledWith('/acabados/1/', { activo: false })
  })

  it('rechaza recursos desconocidos', async () => {
    await expect(listarCatalogo('desconocido')).rejects.toThrow(
      'Recurso de catálogo desconocido: desconocido',
    )
  })
})
