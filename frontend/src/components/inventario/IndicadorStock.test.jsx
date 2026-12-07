import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/inventario.js', () => ({
  listarInventario: vi.fn(),
}))

import { listarInventario } from '../../api/inventario.js'
import { AuthContext } from '../../auth/contexto.js'
import { VENDEDOR } from '../../utils/roles.js'
import IndicadorStock from './IndicadorStock.jsx'

function renderizar(usuario) {
  return render(
    <AuthContext.Provider value={{ usuario, cargando: false }}>
      <MemoryRouter>
        <IndicadorStock />
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
})

describe('IndicadorStock', () => {
  it('consulta existencias y muestra el total de alertas', async () => {
    listarInventario.mockResolvedValue({ count: 3 })
    renderizar({ is_superuser: false, roles: [VENDEDOR] })

    expect(await screen.findByRole('alert')).toHaveTextContent('Hay 3 presentaciones')
    expect(listarInventario).toHaveBeenCalledWith('existencias', {
      bajo_stock: true,
      activo: true,
      page: 1,
    })
  })

  it('no llama a la API para un usuario sin rol', async () => {
    renderizar({ is_superuser: false, roles: [] })

    await waitFor(() => expect(listarInventario).not.toHaveBeenCalled())
    expect(screen.queryByRole('alert')).not.toBeInTheDocument()
  })

  it('muestra un aviso no bloqueante si falla la llamada', async () => {
    listarInventario.mockRejectedValue(new Error('Error de red'))
    renderizar({ is_superuser: false, roles: [VENDEDOR] })

    expect(await screen.findByRole('status')).toHaveTextContent(
      'No se pudieron consultar las alertas',
    )
  })
})
