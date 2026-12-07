import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/inventario.js', () => ({
  crearAjuste: vi.fn(),
  obtenerInventario: vi.fn(),
}))

vi.mock('../catalogo/SelectorCatalogo.jsx', () => ({
  default: ({ etiqueta, value, onChange }) => (
    <label>
      {etiqueta}
      <select
        aria-label={etiqueta}
        value={value}
        onChange={(evento) => onChange(evento.target.value)}
      >
        <option value="">Selecciona</option>
        <option value="12">Esmalte Sintético — Galón (SKU-001)</option>
      </select>
    </label>
  ),
}))

import { crearAjuste, obtenerInventario } from '../../api/inventario.js'
import FormularioAjuste from './FormularioAjuste.jsx'

beforeEach(() => {
  vi.clearAllMocks()
  obtenerInventario.mockResolvedValue({ existencia_actual: '5.000' })
  crearAjuste.mockResolvedValue({ id: 1 })
})

describe('FormularioAjuste', () => {
  it('muestra la existencia y el saldo resultante, y envía el ajuste', async () => {
    const onGuardado = vi.fn()
    render(<FormularioAjuste onGuardado={onGuardado} />)

    fireEvent.change(screen.getByLabelText('Presentación'), { target: { value: '12' } })
    expect(await screen.findByText(/Existencia actual:/)).toHaveTextContent('5,000')
    fireEvent.change(screen.getByLabelText('Cantidad'), { target: { value: '2' } })
    fireEvent.change(screen.getByLabelText('Motivo'), { target: { value: 'Conteo físico' } })
    expect(screen.getByText(/Saldo resultante estimado:/)).toHaveTextContent('7,000')
    fireEvent.submit(screen.getByRole('button', { name: 'Registrar ajuste' }).closest('form'))

    await waitFor(() =>
      expect(crearAjuste).toHaveBeenCalledWith({
        presentacion: '12',
        tipo: 'ajuste_positivo',
        cantidad: '2',
        motivo: 'Conteo físico',
      }),
    )
    expect(onGuardado).toHaveBeenCalledOnce()
  })

  it('valida cantidad y motivo en cliente', async () => {
    render(<FormularioAjuste />)
    fireEvent.submit(screen.getByRole('button', { name: 'Registrar ajuste' }).closest('form'))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Selecciona una presentación e indica una cantidad mayor que cero y un motivo.',
    )
    expect(crearAjuste).not.toHaveBeenCalled()
  })

  it('presenta el error de stock negativo devuelto por la API', async () => {
    crearAjuste.mockRejectedValue({
      response: {
        data: {
          error: {
            detalles: { cantidad: ['El ajuste dejaría la existencia en negativo.'] },
          },
        },
      },
    })
    render(<FormularioAjuste presentacionInicial="12" />)
    await screen.findByText(/Existencia actual:/)
    fireEvent.change(screen.getByLabelText('Tipo de movimiento'), {
      target: { value: 'ajuste_negativo' },
    })
    fireEvent.change(screen.getByLabelText('Cantidad'), { target: { value: '3' } })
    fireEvent.change(screen.getByLabelText('Motivo'), { target: { value: 'Diferencia' } })
    fireEvent.submit(screen.getByRole('button', { name: 'Registrar ajuste' }).closest('form'))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'El ajuste dejaría la existencia en negativo.',
    )
  })
})
