import { NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../auth/contexto.js'
import {
  ADMINISTRADOR,
  ALMACENISTA,
  ROLES_LECTURA_CATALOGO,
  VENDEDOR,
  etiquetaRoles,
  nombreVisible,
  tieneAlgunRol,
} from '../utils/roles.js'
import estilos from './Layout.module.css'

const navegacion = [
  { to: '/', etiqueta: 'Panel', roles: [] },
  { to: '/ventas', etiqueta: 'Ventas', roles: [ADMINISTRADOR, VENDEDOR] },
  {
    to: '/inventario',
    etiqueta: 'Inventario',
    roles: [ADMINISTRADOR, VENDEDOR, ALMACENISTA],
  },
  { to: '/compras', etiqueta: 'Compras', roles: [ADMINISTRADOR, ALMACENISTA] },
  { to: '/catalogo', etiqueta: 'Catálogo', roles: ROLES_LECTURA_CATALOGO },
  { to: '/usuarios', etiqueta: 'Usuarios', roles: [ADMINISTRADOR] },
  { to: '/configuracion', etiqueta: 'Configuración', roles: [ADMINISTRADOR] },
]

function Layout() {
  const { usuario, logout } = useAuth()
  const enlaces = navegacion.filter((enlace) => tieneAlgunRol(usuario, enlace.roles))

  return (
    <div className={estilos.contenedor}>
      <aside className={estilos.barraLateral}>
        <div className={estilos.marca}>
          <span className={estilos.marcaNombre}>ColorMax</span>
          <span className={estilos.marcaDetalle}>Gestión Web</span>
        </div>

        <nav className={estilos.navegacion} aria-label="Navegación principal">
          {enlaces.map((enlace) => (
            <NavLink
              key={enlace.to}
              to={enlace.to}
              end={enlace.to === '/'}
              className={({ isActive }) =>
                isActive ? `${estilos.enlace} ${estilos.enlaceActivo}` : estilos.enlace
              }
            >
              {enlace.etiqueta}
            </NavLink>
          ))}
        </nav>
      </aside>

      <div className={estilos.contenido}>
        <header className={estilos.encabezado}>
          <div>
            <p className={estilos.sesion}>Sesión iniciada</p>
            <p className={estilos.usuario}>{nombreVisible(usuario)}</p>
          </div>
          <div className={estilos.acciones}>
            <span className={estilos.rol}>{etiquetaRoles(usuario)}</span>
            <button type="button" className={estilos.botonSalir} onClick={logout}>
              Cerrar sesión
            </button>
          </div>
        </header>

        <main className={estilos.principal}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}

export default Layout
