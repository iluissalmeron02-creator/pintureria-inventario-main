import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { AuthContext } from '../../auth/contexto.js'
import { RutaPorRol } from '../../auth/guards.jsx'
import {
  ADMINISTRADOR,
  ALMACENISTA,
  ROLES_INVENTARIO_GESTION,
  VENDEDOR,
} from '../../utils/roles.js'
import InventarioLayout from './InventarioLayout.jsx'

function renderizar(usuario, ruta = '/inventario/existencias') {
  return render(
    <AuthContext.Provider value={{ usuario, cargando: false }}>
      <MemoryRouter initialEntries={[ruta]}>
        <Routes>
          <Route path="/inventario" element={<InventarioLayout />}>
            <Route path="existencias" element={<p>Vista de existencias</p>} />
            <Route path="alertas" element={<p>Vista de alertas</p>} />
            <Route element={<RutaPorRol roles={ROLES_INVENTARIO_GESTION} />}>
              <Route path="kardex" element={<p>Kardex privado</p>} />
              <Route path="ajustes" element={<p>Ajustes privados</p>} />
            </Route>
          </Route>
          <Route path="/" element={<p>Panel principal</p>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

describe('InventarioLayout', () => {
  it('redirige al panel a un usuario sin rol', () => {
    renderizar({ is_superuser: false, roles: [] })

    expect(screen.getByText('Panel principal')).toBeInTheDocument()
  })

  it('muestra existencias y alertas al Vendedor, pero no Kardex ni ajustes', () => {
    renderizar({ is_superuser: false, roles: [VENDEDOR] })

    expect(screen.getByRole('link', { name: 'Existencias' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Alertas' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Kardex' })).not.toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Ajustes' })).not.toBeInTheDocument()
  })

  it.each(['kardex', 'ajustes'])('redirige al Vendedor si abre %s por URL directa', (ruta) => {
    renderizar({ is_superuser: false, roles: [VENDEDOR] }, `/inventario/${ruta}`)

    expect(screen.getByText('Panel principal')).toBeInTheDocument()
    expect(screen.queryByText('Kardex privado')).not.toBeInTheDocument()
    expect(screen.queryByText('Ajustes privados')).not.toBeInTheDocument()
  })

  it.each([ADMINISTRADOR, ALMACENISTA])('muestra todas las pestañas a %s', (rol) => {
    renderizar({ is_superuser: false, roles: [rol] })

    expect(screen.getByRole('link', { name: 'Existencias' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Alertas' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Kardex' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ajustes' })).toBeInTheDocument()
  })
})
