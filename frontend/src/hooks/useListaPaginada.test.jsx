import { act, renderHook, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../api/catalogo.js', () => ({
  listarCatalogo: vi.fn(),
}))

import { listarCatalogo } from '../api/catalogo.js'
import { useListaPaginada } from './useListaPaginada.js'

const RESULTADO_VACIO = { count: 0, next: null, previous: null, results: [] }
const listarPersonalizado = vi.fn()

beforeEach(() => {
  listarCatalogo.mockReset()
  listarCatalogo.mockResolvedValue(RESULTADO_VACIO)
  listarPersonalizado.mockReset()
  listarPersonalizado.mockResolvedValue(RESULTADO_VACIO)
})

describe('useListaPaginada', () => {
  it('carga la primera página y expone los resultados', async () => {
    listarCatalogo.mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [{ id: 1 }],
    })

    const { result } = renderHook(() => useListaPaginada({ recurso: 'categorias' }))

    await waitFor(() => expect(result.current.cargando).toBe(false))

    expect(listarCatalogo).toHaveBeenCalledWith('categorias', { page: 1 })
    expect(result.current.resultados).toEqual([{ id: 1 }])
    expect(result.current.total).toBe(1)
  })

  it('cambia de página sin reiniciar la consulta', async () => {
    const { result } = renderHook(() => useListaPaginada({ recurso: 'productos', debounceMs: 0 }))

    await waitFor(() => expect(result.current.cargando).toBe(false))

    act(() => result.current.irAPagina(2))

    await waitFor(() => expect(result.current.pagina).toBe(2))
    await waitFor(() => expect(listarCatalogo).toHaveBeenLastCalledWith('productos', { page: 2 }))
  })

  it('vuelve a la página 1 cuando cambia la búsqueda', async () => {
    const { result } = renderHook(() => useListaPaginada({ recurso: 'productos', debounceMs: 0 }))

    await waitFor(() => expect(result.current.cargando).toBe(false))

    act(() => result.current.irAPagina(3))
    await waitFor(() => expect(result.current.pagina).toBe(3))

    act(() => result.current.cambiarBusqueda('galon'))

    await waitFor(() => expect(result.current.pagina).toBe(1))
    await waitFor(() =>
      expect(listarCatalogo).toHaveBeenLastCalledWith('productos', {
        buscar: 'galon',
        page: 1,
      }),
    )
  })

  it('vuelve a la página 1 cuando cambian los filtros', async () => {
    const { result, rerender } = renderHook(
      ({ filtros }) => useListaPaginada({ recurso: 'productos', filtros, debounceMs: 0 }),
      { initialProps: { filtros: { activo: true } } },
    )

    await waitFor(() => expect(result.current.cargando).toBe(false))
    expect(listarCatalogo).toHaveBeenLastCalledWith('productos', {
      activo: true,
      page: 1,
    })

    act(() => result.current.irAPagina(2))
    await waitFor(() => expect(result.current.pagina).toBe(2))

    rerender({ filtros: { activo: false } })

    await waitFor(() => expect(result.current.pagina).toBe(1))
    await waitFor(() =>
      expect(listarCatalogo).toHaveBeenLastCalledWith('productos', {
        activo: false,
        page: 1,
      }),
    )
  })

  it('retrocede una página si la solicitada ya no existe', async () => {
    listarCatalogo.mockImplementation((recurso, parametros) => {
      if (parametros.page === 2) {
        return Promise.reject({ response: { status: 404 } })
      }
      return Promise.resolve({
        count: 1,
        next: null,
        previous: null,
        results: [{ id: 1 }],
      })
    })

    const { result } = renderHook(() => useListaPaginada({ recurso: 'categorias', debounceMs: 0 }))

    await waitFor(() => expect(result.current.cargando).toBe(false))

    act(() => result.current.irAPagina(2))

    await waitFor(() => expect(result.current.pagina).toBe(1))
    await waitFor(() => expect(result.current.error).toBeNull())
  })

  it('permite inyectar una función de listado distinta del catálogo', async () => {
    listarPersonalizado.mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [{ id: 4 }],
    })

    const { result } = renderHook(() =>
      useListaPaginada({
        recurso: 'existencias',
        filtros: { bajo_stock: true },
        listar: listarPersonalizado,
      }),
    )

    await waitFor(() => expect(result.current.cargando).toBe(false))

    expect(listarPersonalizado).toHaveBeenCalledWith('existencias', {
      bajo_stock: true,
      page: 1,
    })
    expect(result.current.resultados).toEqual([{ id: 4 }])
    expect(listarCatalogo).not.toHaveBeenCalled()
  })
})
