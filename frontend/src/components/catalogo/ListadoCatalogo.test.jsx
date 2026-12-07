import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/catalogo.js', () => ({
  listarCatalogo: vi.fn(),
  listarCatalogoActivo: vi.fn(),
  obtenerCatalogo: vi.fn(),
  crearCatalogo: vi.fn(),
  actualizarCatalogo: vi.fn(),
  cambiarActivoCatalogo: vi.fn(),
}))

import { cambiarActivoCatalogo, listarCatalogo } from '../../api/catalogo.js'
import ListadoCatalogo from './ListadoCatalogo.jsx'

const COLUMNAS = [{ etiqueta: 'Nombre', render: (item) => item.nombre }]
const CAMPOS = [{ name: 'nombre', label: 'Nombre', tipo: 'text', requerido: true }]
const RESULTADO = {
  count: 1,
  next: null,
  previous: null,
  results: [{ id: 1, nombre: 'Esmaltes', activo: true }],
}

function renderizar(puedeEditar) {
  return render(
    <ListadoCatalogo
      recurso="categorias"
      titulo="Categorías"
      singular="categoría"
      descripcion="Descripción de prueba"
      textoNuevo="Nueva categoría"
      columnas={COLUMNAS}
      campos={CAMPOS}
      puedeEditar={puedeEditar}
    />,
  )
}

beforeEach(() => {
  vi.clearAllMocks()
  listarCatalogo.mockResolvedValue(RESULTADO)
  cambiarActivoCatalogo.mockResolvedValue({})
})

describe('ListadoCatalogo', () => {
  it('oculta las acciones de escritura a quien solo puede consultar', async () => {
    renderizar(false)

    expect(await screen.findByText('Esmaltes')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Nueva categoría' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Editar' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Desactivar' })).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Estado')).not.toBeInTheDocument()

    expect(listarCatalogo).toHaveBeenCalledWith('categorias', {
      activo: true,
      page: 1,
    })
  })

  it('muestra las acciones y el filtro de estado a quien puede editar', async () => {
    renderizar(true)

    expect(await screen.findByText('Esmaltes')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Nueva categoría' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Editar' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Desactivar' })).toBeInTheDocument()
    expect(screen.getByLabelText('Estado')).toBeInTheDocument()
  })

  it('desactiva un registro y recarga el listado', async () => {
    renderizar(true)

    fireEvent.click(await screen.findByRole('button', { name: 'Desactivar' }))

    await waitFor(() => expect(cambiarActivoCatalogo).toHaveBeenCalledWith('categorias', 1, false))
    await waitFor(() => expect(listarCatalogo).toHaveBeenCalledTimes(2))
  })
})
