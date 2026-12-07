import ListadoCatalogo from '../../components/catalogo/ListadoCatalogo.jsx'
import { useAuth } from '../../auth/contexto.js'
import { puedeEditarCatalogo } from '../../utils/roles.js'
import { CAMPOS_PRODUCTO } from './recursos.js'

const COLUMNAS = [
  { etiqueta: 'Producto', render: (item) => item.nombre },
  { etiqueta: 'Categoría', render: (item) => item.categoria_nombre },
  { etiqueta: 'Marca', render: (item) => item.marca_nombre },
  { etiqueta: 'Color', render: (item) => item.color_nombre || '—' },
  { etiqueta: 'Acabado', render: (item) => item.acabado_nombre || '—' },
]

function Productos() {
  const { usuario } = useAuth()
  const puedeEditar = puedeEditarCatalogo(usuario)

  return (
    <ListadoCatalogo
      recurso="productos"
      titulo="Productos"
      singular="producto"
      descripcion="Registra los productos con su categoría, marca y, cuando aplique, color y acabado."
      textoNuevo="Nuevo producto"
      placeholderBusqueda="Buscar por producto, categoría o marca…"
      columnas={COLUMNAS}
      campos={CAMPOS_PRODUCTO}
      puedeEditar={puedeEditar}
    />
  )
}

export default Productos
