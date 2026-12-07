import { describe, expect, it } from 'vitest'

import {
  ADMINISTRADOR,
  ALMACENISTA,
  VENDEDOR,
  puedeAccederInventario,
  puedeAccederCatalogo,
  puedeAjustarInventario,
  puedeEditarCatalogo,
  puedeVerKardex,
  puedeVerCostos,
} from './roles.js'

function conRoles(...roles) {
  return { is_superuser: false, roles }
}

const sinRol = conRoles()
const administrador = conRoles(ADMINISTRADOR)
const almacenista = conRoles(ALMACENISTA)
const vendedor = conRoles(VENDEDOR)
const superusuario = { is_superuser: true, roles: [] }

describe('permisos de catálogo', () => {
  it('solo Administrador y Almacenista pueden editar el catálogo', () => {
    expect(puedeEditarCatalogo(administrador)).toBe(true)
    expect(puedeEditarCatalogo(almacenista)).toBe(true)
    expect(puedeEditarCatalogo(vendedor)).toBe(false)
    expect(puedeEditarCatalogo(sinRol)).toBe(false)
    expect(puedeEditarCatalogo(superusuario)).toBe(true)
  })

  describe('permisos de inventario', () => {
    it('permite existencias a roles operativos y restringe Kardex y ajustes', () => {
      for (const usuario of [administrador, almacenista, vendedor]) {
        expect(puedeAccederInventario(usuario)).toBe(true)
      }
      expect(puedeAccederInventario(sinRol)).toBe(false)
      expect(puedeAccederInventario(superusuario)).toBe(true)

      for (const usuario of [administrador, almacenista, superusuario]) {
        expect(puedeVerKardex(usuario)).toBe(true)
        expect(puedeAjustarInventario(usuario)).toBe(true)
      }
      expect(puedeVerKardex(vendedor)).toBe(false)
      expect(puedeAjustarInventario(vendedor)).toBe(false)
      expect(puedeVerKardex(sinRol)).toBe(false)
      expect(puedeAjustarInventario(sinRol)).toBe(false)
    })
  })

  it('solo Administrador y Almacenista pueden ver costos', () => {
    expect(puedeVerCostos(administrador)).toBe(true)
    expect(puedeVerCostos(almacenista)).toBe(true)
    expect(puedeVerCostos(vendedor)).toBe(false)
    expect(puedeVerCostos(sinRol)).toBe(false)
    expect(puedeVerCostos(superusuario)).toBe(true)
  })

  it('los tres roles operativos pueden entrar al catálogo', () => {
    expect(puedeAccederCatalogo(administrador)).toBe(true)
    expect(puedeAccederCatalogo(almacenista)).toBe(true)
    expect(puedeAccederCatalogo(vendedor)).toBe(true)
    expect(puedeAccederCatalogo(sinRol)).toBe(false)
    expect(puedeAccederCatalogo(superusuario)).toBe(true)
  })
})
