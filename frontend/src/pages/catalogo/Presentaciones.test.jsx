import { render, screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/catalogo.js', () => ({
  listarCatalogo: vi.fn(),
  listarCatalogoActivo: vi.fn(),
  obtenerCatalogo: vi.fn(),
  crearCatalogo: vi.fn(),
  actualizarCatalogo: vi.fn(),
  cambiarActivoCatalogo: vi.fn(),
}))

import { listarCatalogo } from '../../api/catalogo.js'
import { AuthContext } from '../../auth/contexto.js'
import { ADMINISTRADOR, VENDEDOR } from '../../utils/roles.js'
import Presentaciones from './Presentaciones.jsx'

const PRESENTACION = {
  id: 1,
  producto_nombre: 'Esmalte Sintético',
  formato_presentacion_nombre: 'Galón',
  sku: 'SKU-001',
  codigo_barras: '759000000001',
  precio_venta: '12.50',
  costo_promedio: '8.0000',
  existencia_actual: '3.000',
  stock_minimo: '5.000',
  bajo_stock: true,
  activo: true,
}

const RESULTADO = {
  count: 1,
  next: null,
  previous: null,
  results: [PRESENTACION],
}

function renderizar(roles) {
  return render(
    <AuthContext.Provider value={{ usuario: { is_superuser: false, roles }, cargando: false }}>
      <Presentaciones />
    </AuthContext.Provider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  listarCatalogo.mockResolvedValue(RESULTADO)
})

describe('Presentaciones', () => {
  it('el Vendedor no ve costos ni acciones de escritura', async () => {
    renderizar([VENDEDOR])

    expect(await screen.findByText('SKU-001')).toBeInTheDocument()
    expect(screen.queryByText('Costo promedio (USD)')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Nueva presentación' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument()

    expect(listarCatalogo).toHaveBeenCalledWith('presentaciones', {
      activo: true,
      page: 1,
    })
  })

  it('el Administrador ve costos y acciones de escritura', async () => {
    renderizar([ADMINISTRADOR])

    expect(await screen.findByText('SKU-001')).toBeInTheDocument()
    expect(screen.getByText('Costo promedio (USD)')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Nueva presentación' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Editar' })).toBeInTheDocument()
  })
})
