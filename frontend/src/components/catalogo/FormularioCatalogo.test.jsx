import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('../../api/catalogo.js', () => ({
  listarCatalogoActivo: vi.fn(),
  obtenerCatalogo: vi.fn(),
  crearCatalogo: vi.fn(),
  actualizarCatalogo: vi.fn(),
}))

import { actualizarCatalogo, crearCatalogo } from '../../api/catalogo.js'
import FormularioCatalogo from './FormularioCatalogo.jsx'

const CAMPOS = [
  { name: 'nombre', label: 'Nombre', tipo: 'text', requerido: true },
  {
    name: 'categoria',
    label: 'Categoría',
    tipo: 'selector',
    recurso: 'categorias',
    requerido: true,
    campoEtiqueta: 'categoria_nombre',
  },
  {
    name: 'marca',
    label: 'Marca',
    tipo: 'selector',
    recurso: 'marcas',
    requerido: true,
    campoEtiqueta: 'marca_nombre',
  },
]

const REGISTRO = {
  id: 7,
  nombre: 'Producto anterior',
  categoria: 3,
  categoria_nombre: 'Categoría activa',
  marca: 4,
  marca_nombre: 'Marca activa',
}

beforeEach(() => {
  vi.clearAllMocks()
  actualizarCatalogo.mockResolvedValue({})
  crearCatalogo.mockResolvedValue({})
})

describe('FormularioCatalogo', () => {
  it('envía solo los campos modificados al editar', async () => {
    const onGuardado = vi.fn()

    render(
      <FormularioCatalogo
        recurso="productos"
        campos={CAMPOS}
        registro={REGISTRO}
        onGuardado={onGuardado}
        onCancelar={vi.fn()}
      />,
    )

    fireEvent.change(screen.getByLabelText(/Nombre/), {
      target: { value: 'Producto nuevo' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    await waitFor(() =>
      expect(actualizarCatalogo).toHaveBeenCalledWith('productos', 7, {
        nombre: 'Producto nuevo',
      }),
    )
    expect(crearCatalogo).not.toHaveBeenCalled()
    expect(onGuardado).toHaveBeenCalledTimes(1)
  })

  it('muestra los detalles de validación del backend', async () => {
    actualizarCatalogo.mockRejectedValue({
      response: {
        data: {
          error: {
            codigo: 'validacion',
            mensaje: 'Los datos enviados no son válidos.',
            detalles: {
              nombre: ['No puede repetirse.'],
              categoria: 'La categoría está inactiva; selecciona una activa.',
            },
          },
        },
      },
    })

    render(
      <FormularioCatalogo
        recurso="productos"
        campos={CAMPOS}
        registro={REGISTRO}
        onGuardado={vi.fn()}
        onCancelar={vi.fn()}
      />,
    )

    fireEvent.change(screen.getByLabelText(/Nombre/), {
      target: { value: 'Producto nuevo' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Guardar cambios' }))

    expect(await screen.findByText('nombre: No puede repetirse.')).toBeInTheDocument()
    expect(
      await screen.findByText('categoria: La categoría está inactiva; selecciona una activa.'),
    ).toBeInTheDocument()
  })
})
