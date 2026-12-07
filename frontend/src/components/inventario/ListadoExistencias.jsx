import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { listarInventario } from '../../api/inventario.js'
import { useAuth } from '../../auth/contexto.js'
import { useListaPaginada } from '../../hooks/useListaPaginada.js'
import { listaDeErrores } from '../../utils/errores.js'
import { formatearDecimal } from '../../utils/formato.js'
import { puedeAjustarInventario, puedeVerCostos, puedeVerKardex } from '../../utils/roles.js'
import Modal from '../catalogo/Modal.jsx'
import Paginacion from '../catalogo/Paginacion.jsx'
import SelectorCatalogo from '../catalogo/SelectorCatalogo.jsx'
import FormularioAjuste from './FormularioAjuste.jsx'
import estilos from './inventario.module.css'

function ListadoExistencias({ soloBajoStock = false }) {
  const { usuario } = useAuth()
  const [categoria, setCategoria] = useState('')
  const [marca, setMarca] = useState('')
  const [estado, setEstado] = useState('true')
  const [presentacionAjustar, setPresentacionAjustar] = useState(null)
  const filtros = useMemo(
    () => ({
      activo: soloBajoStock ? true : estado === 'todos' ? undefined : estado === 'true',
      bajo_stock: soloBajoStock ? true : undefined,
      categoria: categoria || undefined,
      marca: marca || undefined,
    }),
    [categoria, estado, marca, soloBajoStock],
  )
  const lista = useListaPaginada({
    recurso: 'existencias',
    filtros,
    listar: listarInventario,
  })
  const costos = puedeVerCostos(usuario)
  const ajustar = puedeAjustarInventario(usuario)
  const verKardex = puedeVerKardex(usuario)
  const columnas = [
    'Producto',
    'Formato',
    'SKU',
    'Código de barras',
    'Precio (USD)',
    ...(costos ? ['Costo promedio (USD)'] : []),
    'Existencia',
    'Stock mínimo',
    'Alerta',
    ...(ajustar || verKardex ? ['Acciones'] : []),
  ]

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
            placeholder="Producto, SKU, código de barras…"
          />
        </label>
        {!soloBajoStock && (
          <>
            <SelectorCatalogo
              etiqueta="Categoría"
              recurso="categorias"
              value={categoria}
              onChange={(valor) => setCategoria(valor ?? '')}
              permitirVacio
            />
            <SelectorCatalogo
              etiqueta="Marca"
              recurso="marcas"
              value={marca}
              onChange={(valor) => setMarca(valor ?? '')}
              permitirVacio
            />
            <label className={estilos.campo}>
              <span>Estado</span>
              <select
                className={estilos.entrada}
                value={estado}
                onChange={(evento) => setEstado(evento.target.value)}
              >
                <option value="true">Activas</option>
                <option value="false">Inactivas</option>
                <option value="todos">Todas</option>
              </select>
            </label>
          </>
        )}
      </div>

      {lista.error && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(lista.error).map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      {soloBajoStock && (
        <p className={estilos.resumen}>
          {lista.total} {lista.total === 1 ? 'presentación requiere' : 'presentaciones requieren'}{' '}
          reposición.
        </p>
      )}

      {soloBajoStock && !lista.cargando && !lista.error && lista.total === 0 && (
        <p className={estilos.vacioAlerta}>No hay presentaciones bajo el stock mínimo.</p>
      )}

      <div className={estilos.tablaContenedor}>
        <table className={estilos.tabla}>
          <thead>
            <tr>
              {columnas.map((columna) => (
                <th key={columna}>{columna}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {lista.resultados.map((item) => (
              <tr key={item.id}>
                <td>{item.producto_nombre}</td>
                <td>{item.formato_presentacion_nombre}</td>
                <td>{item.sku}</td>
                <td>{item.codigo_barras || '—'}</td>
                <td>{formatearDecimal(item.precio_venta, 2)}</td>
                {costos && <td>{formatearDecimal(item.costo_promedio, 4)}</td>}
                <td>{formatearDecimal(item.existencia_actual, 3)}</td>
                <td>{formatearDecimal(item.stock_minimo, 3)}</td>
                <td>{item.activo && item.bajo_stock ? 'Sí' : 'No'}</td>
                {(ajustar || verKardex) && (
                  <td>
                    <div className={estilos.acciones}>
                      {ajustar && (
                        <button
                          type="button"
                          className={estilos.boton}
                          onClick={() => setPresentacionAjustar(item.id)}
                        >
                          Ajustar
                        </button>
                      )}
                      {verKardex && (
                        <Link
                          className={estilos.boton}
                          to={`/inventario/kardex?presentacion=${item.id}`}
                        >
                          Ver Kardex
                        </Link>
                      )}
                    </div>
                  </td>
                )}
              </tr>
            ))}
            {lista.resultados.length === 0 && (
              <tr>
                <td className={estilos.vacio} colSpan={columnas.length}>
                  {lista.cargando
                    ? 'Cargando…'
                    : lista.error
                      ? 'No se pudieron cargar las existencias.'
                      : 'No hay presentaciones para mostrar.'}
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

      <Modal
        abierto={presentacionAjustar !== null}
        titulo="Registrar ajuste de inventario"
        onCerrar={() => setPresentacionAjustar(null)}
      >
        {presentacionAjustar !== null && (
          <FormularioAjuste
            key={presentacionAjustar}
            presentacionInicial={presentacionAjustar}
            onCancelar={() => setPresentacionAjustar(null)}
            onGuardado={() => {
              setPresentacionAjustar(null)
              lista.recargar()
            }}
          />
        )}
      </Modal>
    </div>
  )
}

export default ListadoExistencias
