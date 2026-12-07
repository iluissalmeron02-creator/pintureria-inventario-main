import { Navigate, NavLink, Outlet } from 'react-router-dom'

import { useAuth } from '../../auth/contexto.js'
import { puedeAccederInventario, puedeVerKardex } from '../../utils/roles.js'
import estilos from '../../pages/inventario/Inventario.module.css'

function InventarioLayout() {
  const { usuario } = useAuth()

  if (!puedeAccederInventario(usuario)) {
    return <Navigate to="/" replace />
  }

  const pestanas = [
    { to: 'existencias', etiqueta: 'Existencias' },
    { to: 'alertas', etiqueta: 'Alertas' },
    ...(puedeVerKardex(usuario)
      ? [
          { to: 'kardex', etiqueta: 'Kardex' },
          { to: 'ajustes', etiqueta: 'Ajustes' },
        ]
      : []),
  ]

  return (
    <section className={estilos.pagina}>
      <header className={estilos.encabezado}>
        <h1 className={estilos.titulo}>Inventario</h1>
        <p className={estilos.descripcion}>Existencias, alertas y movimientos de inventario.</p>
      </header>

      <nav className={estilos.pestanas} aria-label="Secciones de inventario">
        {pestanas.map((pestana) => (
          <NavLink
            key={pestana.to}
            to={pestana.to}
            className={({ isActive }) =>
              isActive ? `${estilos.pestana} ${estilos.pestanaActiva}` : estilos.pestana
            }
          >
            {pestana.etiqueta}
          </NavLink>
        ))}
      </nav>

      <Outlet />
    </section>
  )
}

export default InventarioLayout
