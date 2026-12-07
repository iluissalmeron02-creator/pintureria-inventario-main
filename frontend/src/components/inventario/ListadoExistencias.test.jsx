import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/inventario.js', () => ({
  listarInventario: vi.fn(),
}))

import { listarInventario } from '../../api/inventario.js'
import { AuthContext } from '../../auth/contexto.js'
import { ADMINISTRADOR, VENDEDOR } from '../../utils/roles.js'
import ListadoExistencias from './ListadoExistencias.jsx'

const resultado = {
  count: 1,
  next: null,
  previous: null,
  results: [
    {
      id: 12,
      producto_nombre: 'Esmalte Sintético',
      formato_presentacion_nombre: 'Galón',
      sku: 'ESM-GAL-1',
      codigo_barras: null,
      precio_venta: '12.50',
      costo_promedio: '8.0000',
      existencia_actual: '3.000',
      stock_minimo: '5.000',
      bajo_stock: true,
      activo: true,
    },
  ],
}

function renderizar(usuario, soloBajoStock = false) {
  return render(
    <AuthContext.Provider value={{ usuario, cargando: false }}>
      <MemoryRouter>
        <ListadoExistencias soloBajoStock={soloBajoStock} />
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  listarInventario.mockResolvedValue(resultado)
})

describe('ListadoExistencias', () => {
  it('el Vendedor ve stock, pero no costos ni acciones de escritura', async () => {
    renderizar({ is_superuser: false, roles: [VENDEDOR] })

    expect(await screen.findByText('Esmalte Sintético')).toBeInTheDocument()
    expect(screen.queryByText('Costo promedio (USD)')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Ajustar' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Ver Kardex' })).not.toBeInTheDocument()
    expect(listarInventario).toHaveBeenCalledWith(
      'existencias',
      expect.objectContaining({ activo: true, page: 1 }),
    )
  })

  it('el Administrador ve costos y acciones', async () => {
    renderizar({ is_superuser: false, roles: [ADMINISTRADOR] })

    expect(await screen.findByText('8,0000')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Ajustar' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ver Kardex' })).toHaveAttribute(
      'href',
      '/inventario/kardex?presentacion=12',
    )
  })

  it('consulta alertas en el mismo endpoint de presentaciones', async () => {
    renderizar({ is_superuser: false, roles: [VENDEDOR] }, true)

    await waitFor(() => {
      expect(listarInventario).toHaveBeenCalledWith('existencias', {
        activo: true,
        bajo_stock: true,
        page: 1,
      })
    })
    expect(await screen.findByText('1 presentación requiere reposición.')).toBeInTheDocument()
  })
})
