import { Link } from 'react-router-dom'

import { useAuth } from '../auth/contexto.js'
import IndicadorStock from '../components/inventario/IndicadorStock.jsx'
import {
  ADMINISTRADOR,
  ALMACENISTA,
  ROLES_LECTURA_CATALOGO,
  VENDEDOR,
  nombreVisible,
  tieneAlgunRol,
} from '../utils/roles.js'
import estilos from './Panel.module.css'

const modulos = [
  {
    to: '/ventas',
    nombre: 'Ventas',
    detalle: 'Registrar ventas y emitir notas de entrega.',
    roles: [ADMINISTRADOR, VENDEDOR],
  },
  {
    to: '/inventario',
    nombre: 'Inventario',
    detalle: 'Consultar existencias, alertas de stock mínimo y Kardex.',
    roles: [ADMINISTRADOR, VENDEDOR, ALMACENISTA],
  },
  {
    to: '/compras',
    nombre: 'Compras',
    detalle: 'Registrar compras y recepción de mercancía.',
    roles: [ADMINISTRADOR, ALMACENISTA],
  },
  {
    to: '/catalogo',
    nombre: 'Catálogo',
    detalle: 'Consultar productos, presentaciones y precios.',
    roles: ROLES_LECTURA_CATALOGO,
  },
  {
    to: '/usuarios',
    nombre: 'Usuarios',
    detalle: 'Crear usuarios, asignar roles y desactivar accesos.',
    roles: [ADMINISTRADOR],
  },
  {
    to: '/configuracion',
    nombre: 'Configuración',
    detalle: 'Tasa de cambio del día y límite de descuento.',
    roles: [ADMINISTRADOR],
  },
]

function Panel() {
  const { usuario } = useAuth()
  const disponibles = modulos.filter((modulo) => tieneAlgunRol(usuario, modulo.roles))

  return (
    <section>
      <p className={estilos.saludo}>Hola, {nombreVisible(usuario)}</p>
      <h1 className={estilos.titulo}>Panel principal</h1>
      <p className={estilos.descripcion}>
        Selecciona un módulo para comenzar. Las opciones visibles dependen de tu rol.
      </p>

      <IndicadorStock />

      <div className={estilos.grilla}>
        {disponibles.map((modulo) => (
          <Link key={modulo.to} to={modulo.to} className={estilos.tarjeta}>
            <h2 className={estilos.tarjetaTitulo}>{modulo.nombre}</h2>
            <p className={estilos.tarjetaDetalle}>{modulo.detalle}</p>
          </Link>
        ))}
      </div>
    </section>
  )
}

export default Panel
