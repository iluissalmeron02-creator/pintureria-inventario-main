import { Navigate, Route, Routes } from 'react-router-dom'

import { RutaPorRol, RutaProtegida } from './auth/guards.jsx'
import Layout from './components/Layout.jsx'
import InventarioLayout from './components/inventario/InventarioLayout.jsx'
import Login from './pages/Login.jsx'
import NoEncontrado from './pages/NoEncontrado.jsx'
import Panel from './pages/Panel.jsx'
import Pendiente from './pages/Pendiente.jsx'
import CatalogoLayout from './pages/catalogo/CatalogoLayout.jsx'
import CatalogoSimple from './pages/catalogo/CatalogoSimple.jsx'
import Presentaciones from './pages/catalogo/Presentaciones.jsx'
import Productos from './pages/catalogo/Productos.jsx'
import Ajustes from './pages/inventario/Ajustes.jsx'
import Alertas from './pages/inventario/Alertas.jsx'
import Existencias from './pages/inventario/Existencias.jsx'
import Kardex from './pages/inventario/Kardex.jsx'
import Usuarios from './pages/usuarios/Usuarios.jsx'
import Compras from './pages/compras/Compras.jsx'
import Ventas from './pages/ventas/Ventas.jsx'
import Configuracion from './pages/configuracion/Configuracion.jsx'
import {
  ADMINISTRADOR,
  ALMACENISTA,
  ROLES_INVENTARIO,
  ROLES_INVENTARIO_GESTION,
  ROLES_LECTURA_CATALOGO,
  VENDEDOR,
} from './utils/roles.js'

function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<RutaProtegida />}>
        <Route element={<Layout />}>
          <Route index element={<Panel />} />

          <Route element={<RutaPorRol roles={[ADMINISTRADOR, VENDEDOR]} />}>
            <Route
              path="ventas"
              element={<Ventas />}
            />
          </Route>

          <Route element={<RutaPorRol roles={ROLES_INVENTARIO} />}>
            <Route path="inventario" element={<InventarioLayout />}>
              <Route index element={<Navigate to="existencias" replace />} />
              <Route path="existencias" element={<Existencias />} />
              <Route path="alertas" element={<Alertas />} />
              <Route element={<RutaPorRol roles={ROLES_INVENTARIO_GESTION} />}>
                <Route path="kardex" element={<Kardex />} />
                <Route path="ajustes" element={<Ajustes />} />
              </Route>
            </Route>
          </Route>

          <Route element={<RutaPorRol roles={ROLES_LECTURA_CATALOGO} />}>
            <Route path="catalogo" element={<CatalogoLayout />}>
              <Route index element={<Navigate to="categorias" replace />} />
              <Route path="categorias" element={<CatalogoSimple recurso="categorias" />} />
              <Route path="marcas" element={<CatalogoSimple recurso="marcas" />} />
              <Route path="unidades" element={<CatalogoSimple recurso="unidades" />} />
              <Route path="colores" element={<CatalogoSimple recurso="colores" />} />
              <Route path="acabados" element={<CatalogoSimple recurso="acabados" />} />
              <Route path="formatos" element={<CatalogoSimple recurso="formatos" />} />
              <Route path="productos" element={<Productos />} />
              <Route path="presentaciones" element={<Presentaciones />} />
            </Route>
          </Route>

          <Route element={<RutaPorRol roles={[ADMINISTRADOR, ALMACENISTA]} />}>
            <Route
              path="compras"
              element={<Compras />}
            />
          </Route>

          <Route element={<RutaPorRol roles={[ADMINISTRADOR]} />}>
            <Route
              path="usuarios"
              element={<Usuarios />}
            />
            <Route
              path="configuracion"
              element={<Configuracion />}
            />
          </Route>
        </Route>
      </Route>

      <Route path="/panel" element={<Navigate to="/" replace />} />
      <Route path="*" element={<NoEncontrado />} />
    </Routes>
  )
}

export default App
