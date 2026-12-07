import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('./client.js', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
  },
}))

import client from './client.js'
import { RUTAS_INVENTARIO, crearAjuste, listarInventario, obtenerInventario } from './inventario.js'

beforeEach(() => {
  vi.clearAllMocks()
})

describe('API de inventario', () => {
  it('mapea las existencias a presentaciones y usa las rutas de inventario', () => {
    expect(RUTAS_INVENTARIO).toEqual({
      existencias: '/presentaciones/',
      movimientos: '/inventario/movimientos/',
      ajustes: '/inventario/ajustes/',
    })
  })

  it('limpia parámetros vacíos al listar', async () => {
    client.get.mockResolvedValue({ data: { count: 0, results: [] } })

    await listarInventario('existencias', {
      bajo_stock: true,
      activo: true,
      buscar: '',
      presentacion: null,
    })

    expect(client.get).toHaveBeenCalledWith('/presentaciones/', {
      params: { bajo_stock: true, activo: true },
    })
  })

  it('obtiene un recurso y crea ajustes en las rutas correctas', async () => {
    client.get.mockResolvedValue({ data: { id: 8 } })
    client.post.mockResolvedValue({ data: { id: 9 } })

    await obtenerInventario('existencias', 8)
    await crearAjuste({ presentacion: 8, tipo: 'merma' })

    expect(client.get).toHaveBeenCalledWith('/presentaciones/8/')
    expect(client.post).toHaveBeenCalledWith('/inventario/ajustes/', {
      presentacion: 8,
      tipo: 'merma',
    })
  })
})
