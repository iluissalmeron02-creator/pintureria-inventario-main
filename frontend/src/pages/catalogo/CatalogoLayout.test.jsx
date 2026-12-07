import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { describe, expect, it } from 'vitest'

import { AuthContext } from '../../auth/contexto.js'
import { ADMINISTRADOR, VENDEDOR } from '../../utils/roles.js'
import CatalogoLayout from './CatalogoLayout.jsx'

function renderizar(usuario) {
  return render(
    <AuthContext.Provider value={{ usuario, cargando: false }}>
      <MemoryRouter initialEntries={['/catalogo/categorias']}>
        <Routes>
          <Route path="/catalogo" element={<CatalogoLayout />}>
            <Route path="categorias" element={<p>Contenido del catálogo</p>} />
          </Route>
          <Route path="/" element={<p>Panel principal</p>} />
        </Routes>
      </MemoryRouter>
    </AuthContext.Provider>,
  )
}

describe('CatalogoLayout', () => {
  it('redirige al panel a un usuario sin rol', () => {
    renderizar({ is_superuser: false, roles: [] })

    expect(screen.getByText('Panel principal')).toBeInTheDocument()
    expect(screen.queryByText('Contenido del catálogo')).not.toBeInTheDocument()
  })

  it('permite entrar a los roles operativos', () => {
    renderizar({ is_superuser: false, roles: [VENDEDOR] })

    expect(screen.getByText('Catálogo de productos')).toBeInTheDocument()
    expect(screen.getByText('Contenido del catálogo')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Presentaciones' })).toBeInTheDocument()
  })

  it('permite entrar al Administrador', () => {
    renderizar({ is_superuser: false, roles: [ADMINISTRADOR] })

    expect(screen.getByText('Contenido del catálogo')).toBeInTheDocument()
  })
})
