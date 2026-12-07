import { describe, expect, it } from 'vitest'

import { listaDeErrores, mensajeDeError } from './errores.js'

function errorConDetalles(detalles) {
  return {
    message: 'Los datos enviados no son válidos.',
    response: {
      data: {
        error: {
          codigo: 'validacion',
          mensaje: 'Los datos enviados no son válidos.',
          detalles,
        },
      },
    },
  }
}

describe('utilidades de errores', () => {
  describe('listaDeErrores', () => {
    it('devuelve un mensaje por cada elemento cuando los detalles son listas', () => {
      const error = errorConDetalles({ cantidad: ['La cantidad debe ser mayor que cero.'] })

      expect(listaDeErrores(error)).toEqual(['cantidad: La cantidad debe ser mayor que cero.'])
    })

    it('acepta un detalle con texto suelto sin lista', () => {
      const error = errorConDetalles({ cantidad: 'La cantidad debe ser mayor que cero.' })

      expect(listaDeErrores(error)).toEqual(['cantidad: La cantidad debe ser mayor que cero.'])
    })

    it('normaliza diccionarios anidados', () => {
      const error = errorConDetalles({ ajuste: { motivo: ['El motivo es obligatorio.'] } })

      expect(listaDeErrores(error)).toEqual(['motivo: El motivo es obligatorio.'])
    })

    it('devuelve el mensaje del error cuando no hay detalles estructurados', () => {
      const error = { message: 'Ocurrió un error.' }

      expect(listaDeErrores(error)).toEqual(['Ocurrió un error.'])
      expect(mensajeDeError(error)).toBe('Ocurrió un error.')

      expect(mensajeDeError({}, 'Fallo de red')).toBe('Fallo de red')
    })
  })
})
