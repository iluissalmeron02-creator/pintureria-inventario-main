import { Navigate, NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../../auth/contexto.js'
import { puedeAccederCatalogo } from '../../utils/roles.js'
import { SECCIONES_CATALOGO } from './recursos.js'
import estilos from './Catalogo.module.css'

function CatalogoLayout() {
  const { usuario } = useAuth()

  if (!puedeAccederCatalogo(usuario)) {
    return <Navigate to="/" replace />
  }

  return (
    <section className={estilos.pagina}>
      <header>
        <p className={estilos.etiqueta}>Catálogo</p>
        <h1 className={estilos.titulo}>Catálogo de productos</h1>
        <p className={estilos.descripcion}>
          Consulta y administra las categorías, marcas, productos y presentaciones.
        </p>
      </header>

      <nav className={estilos.tabs} aria-label="Secciones del catálogo">
        {SECCIONES_CATALOGO.map((seccion) => (
          <NavLink
            key={seccion.to}
            to={seccion.to}
            className={({ isActive }) =>
              isActive ? `${estilos.tab} ${estilos.tabActivo}` : estilos.tab
            }
          >
            {seccion.etiqueta}
          </NavLink>
        ))}
      </nav>

      <Outlet />
    </section>
  )
}

export default CatalogoLayout
