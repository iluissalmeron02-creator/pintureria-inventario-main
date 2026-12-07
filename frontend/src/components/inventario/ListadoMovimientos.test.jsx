import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/inventario.js', () => ({
  listarInventario: vi.fn(),
}))

import { listarInventario } from '../../api/inventario.js'
import ListadoMovimientos from './ListadoMovimientos.jsx'

beforeEach(() => {
  vi.clearAllMocks()
  listarInventario.mockResolvedValue({
    count: 0,
    next: null,
    previous: null,
    results: [],
  })
})

describe('ListadoMovimientos', () => {
  it('inicializa el filtro de presentación desde el query string', async () => {
    render(
      <MemoryRouter initialEntries={['/inventario/kardex?presentacion=12']}>
        <ListadoMovimientos />
      </MemoryRouter>,
    )

    await waitFor(() => {
      expect(listarInventario).toHaveBeenCalledWith(
        'movimientos',
        expect.objectContaining({ presentacion: '12', page: 1 }),
      )
    })
    expect(await screen.findByText('No hay movimientos para mostrar.')).toBeInTheDocument()
  })
})
