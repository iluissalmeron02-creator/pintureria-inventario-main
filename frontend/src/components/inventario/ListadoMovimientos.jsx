import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import { listarInventario } from '../../api/inventario.js'
import { useListaPaginada } from '../../hooks/useListaPaginada.js'
import { listaDeErrores } from '../../utils/errores.js'
import { formatearDecimal, formatearFechaHora } from '../../utils/formato.js'
import Paginacion from '../catalogo/Paginacion.jsx'
import SelectorCatalogo from '../catalogo/SelectorCatalogo.jsx'
import estilos from './inventario.module.css'

const TIPOS = [
  ['', 'Todos los tipos'],
  ['entrada_compra', 'Entrada por compra'],
  ['salida_venta', 'Salida por venta'],
  ['anulacion_venta', 'Anulación de venta'],
  ['ajuste_positivo', 'Ajuste positivo'],
  ['ajuste_negativo', 'Ajuste negativo'],
  ['merma', 'Merma'],
]

function etiquetaPresentacion(item) {
  return `${item.producto_nombre} — ${item.formato_presentacion_nombre} (${item.sku})`
}

function ListadoMovimientos() {
  const [parametros] = useSearchParams()
  const [presentacion, setPresentacion] = useState(parametros.get('presentacion') ?? '')
  const [tipo, setTipo] = useState('')
  const [fechaDesde, setFechaDesde] = useState('')
  const [fechaHasta, setFechaHasta] = useState('')
  const filtros = useMemo(
    () => ({
      presentacion: presentacion || undefined,
      tipo: tipo || undefined,
      fecha_desde: fechaDesde || undefined,
      fecha_hasta: fechaHasta || undefined,
    }),
    [fechaDesde, fechaHasta, presentacion, tipo],
  )
  const lista = useListaPaginada({
    recurso: 'movimientos',
    filtros,
    listar: listarInventario,
  })

  return (
    <div className={estilos.pagina}>
      <div className={estilos.filtros}>
        <label className={estilos.campo}>
          <span>Buscar</span>
          <input
            className={estilos.entrada}
            type="search"
            value={lista.buscar}
            onChange={(evento) => lista.cambiarBusqueda(evento.target.value)}
            placeholder="Producto, SKU, origen…"
          />
        </label>
        <SelectorCatalogo
          etiqueta="Presentación"
          recurso="presentaciones"
          value={presentacion}
          onChange={(valor) => setPresentacion(valor ?? '')}
          etiquetaItem={etiquetaPresentacion}
          soloActivos={false}
          permitirVacio
        />
        <label className={estilos.campo}>
          <span>Tipo</span>
          <select
            className={estilos.entrada}
            value={tipo}
            onChange={(evento) => setTipo(evento.target.value)}
          >
            {TIPOS.map(([valor, etiqueta]) => (
              <option key={valor || 'todos'} value={valor}>
                {etiqueta}
              </option>
            ))}
          </select>
        </label>
        <label className={estilos.campo}>
          <span>Desde</span>
          <input
            className={estilos.entrada}
            type="date"
            value={fechaDesde}
            onChange={(evento) => setFechaDesde(evento.target.value)}
          />
        </label>
        <label className={estilos.campo}>
          <span>Hasta</span>
          <input
            className={estilos.entrada}
            type="date"
            value={fechaHasta}
            onChange={(evento) => setFechaHasta(evento.target.value)}
          />
        </label>
      </div>

      {lista.error && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(lista.error).map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      <div className={estilos.tablaContenedor}>
        <table className={estilos.tabla}>
          <thead>
            <tr>
              <th>Fecha y hora</th>
              <th>Producto / presentación</th>
              <th>Tipo</th>
              <th>Cantidad</th>
              <th>Saldo anterior</th>
              <th>Saldo resultante</th>
              <th>Origen</th>
              <th>Usuario</th>
            </tr>
          </thead>
          <tbody>
            {lista.resultados.map((item) => (
              <tr key={item.id}>
                <td>{formatearFechaHora(item.creado_en)}</td>
                <td>
                  {item.producto_nombre} — {item.formato_presentacion_nombre}
                </td>
                <td>{item.tipo_display}</td>
                <td className={item.signo > 0 ? estilos.signoEntrada : estilos.signoSalida}>
                  {item.signo > 0 ? '+' : '−'}
                  {formatearDecimal(item.cantidad, 3)}
                </td>
                <td>{formatearDecimal(item.saldo_anterior, 3)}</td>
                <td>{formatearDecimal(item.saldo_resultante, 3)}</td>
                <td>
                  {item.origen.referencia}
                  {item.origen.motivo ? ` — ${item.origen.motivo}` : ''}
                </td>
                <td>{item.creado_por_nombre}</td>
              </tr>
            ))}
            {lista.resultados.length === 0 && (
              <tr>
                <td className={estilos.vacio} colSpan={8}>
                  {lista.cargando
                    ? 'Cargando…'
                    : lista.error
                      ? 'No se pudo cargar el Kardex.'
                      : 'No hay movimientos para mostrar.'}
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      <Paginacion
        pagina={lista.pagina}
        total={lista.total}
        haySiguiente={Boolean(lista.datos.next)}
        hayAnterior={Boolean(lista.datos.previous)}
        onAnterior={() => lista.irAPagina(Math.max(1, lista.pagina - 1))}
        onSiguiente={() => lista.irAPagina(lista.pagina + 1)}
        deshabilitado={lista.cargando}
      />
    </div>
  )
}

export default ListadoMovimientos
