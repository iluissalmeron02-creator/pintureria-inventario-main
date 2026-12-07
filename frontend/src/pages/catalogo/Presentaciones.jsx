import ListadoCatalogo from '../../components/catalogo/ListadoCatalogo.jsx'
import { useAuth } from '../../auth/contexto.js'
import { puedeEditarCatalogo, puedeVerCostos as puedeVerCostosUsuario } from '../../utils/roles.js'
import { formatearDecimal } from '../../utils/formato.js'
import { CAMPOS_PRESENTACION } from './recursos.js'

function columnasDe(puedeVerCostos) {
  return [
    { etiqueta: 'Producto', render: (item) => item.producto_nombre },
    { etiqueta: 'Formato', render: (item) => item.formato_presentacion_nombre },
    { etiqueta: 'SKU', render: (item) => item.sku },
    { etiqueta: 'Código de barras', render: (item) => item.codigo_barras || '—' },
    {
      etiqueta: 'Precio (USD)',
      render: (item) => formatearDecimal(item.precio_venta, 2),
    },
    ...(puedeVerCostos
      ? [
          {
            etiqueta: 'Costo promedio (USD)',
            render: (item) => formatearDecimal(item.costo_promedio, 4),
          },
        ]
      : []),
    {
      etiqueta: 'Existencia',
      render: (item) => formatearDecimal(item.existencia_actual, 3),
    },
    {
      etiqueta: 'Stock mínimo',
      render: (item) => formatearDecimal(item.stock_minimo, 3),
    },
    {
      etiqueta: 'Bajo stock',
      render: (item) => (item.activo ? (item.bajo_stock ? 'Sí' : 'No') : '—'),
    },
  ]
}

function Presentaciones() {
  const { usuario } = useAuth()
  const puedeEditar = puedeEditarCatalogo(usuario)
  const puedeVerCostos = puedeVerCostosUsuario(usuario)

  return (
    <ListadoCatalogo
      recurso="presentaciones"
      titulo="Presentaciones"
      singular="presentación"
      descripcion="Cada presentación tiene su SKU, código de barras, precio de venta, costo promedio y stock mínimo."
      textoNuevo="Nueva presentación"
      placeholderBusqueda="Buscar por producto, SKU, código de barras, categoría o marca…"
      columnas={columnasDe(puedeVerCostos)}
      campos={CAMPOS_PRESENTACION}
      puedeEditar={puedeEditar}
    />
  )
}

export default Presentaciones
