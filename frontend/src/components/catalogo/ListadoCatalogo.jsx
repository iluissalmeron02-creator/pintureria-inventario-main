import { useMemo, useState } from 'react'

import { cambiarActivoCatalogo } from '../../api/catalogo.js'
import { useListaPaginada } from '../../hooks/useListaPaginada.js'
import { listaDeErrores } from '../../utils/errores.js'
import FormularioCatalogo from './FormularioCatalogo.jsx'
import Modal from './Modal.jsx'
import Paginacion from './Paginacion.jsx'
import estilos from './catalogo.module.css'

function ListadoCatalogo({
  recurso,
  titulo,
  singular,
  descripcion,
  textoNuevo,
  placeholderBusqueda = 'Buscar…',
  columnas,
  campos,
  puedeEditar,
}) {
  const [filtroActivo, setFiltroActivo] = useState('true')
  const [modalAbierto, setModalAbierto] = useState(false)
  const [registroEditar, setRegistroEditar] = useState(null)
  const [errorAccion, setErrorAccion] = useState(null)
  const [procesandoId, setProcesandoId] = useState(null)

  const filtros = useMemo(() => {
    if (!puedeEditar || filtroActivo === 'todos') {
      return puedeEditar ? {} : { activo: true }
    }
    return { activo: filtroActivo === 'true' }
  }, [puedeEditar, filtroActivo])

  const lista = useListaPaginada({ recurso, filtros })

  function abrirNuevo() {
    setRegistroEditar(null)
    setModalAbierto(true)
  }

  function abrirEditar(registro) {
    setRegistroEditar(registro)
    setModalAbierto(true)
  }

  async function alternarActivo(registro) {
    setErrorAccion(null)
    setProcesandoId(registro.id)
    try {
      await cambiarActivoCatalogo(recurso, registro.id, !registro.activo)
      lista.recargar()
    } catch (fallo) {
      setErrorAccion(fallo)
    } finally {
      setProcesandoId(null)
    }
  }

  const totalColumnas = puedeEditar ? columnas.length + 2 : columnas.length + 1
  const tituloModal = registroEditar ? `Editar ${singular}` : textoNuevo

  return (
    <section>
      <div className={estilos.cabecera}>
        <div>
          <h2 className={estilos.titulo}>{titulo}</h2>
          <p className={estilos.descripcion}>{descripcion}</p>
        </div>
        {puedeEditar && (
          <button type="button" className={estilos.botonPrimario} onClick={abrirNuevo}>
            {textoNuevo}
          </button>
        )}
      </div>

      <div className={estilos.filtros}>
        <label className={estilos.campoFiltro}>
          <span>Buscar</span>
          <input
            type="search"
            className={estilos.entrada}
            value={lista.buscar}
            onChange={(evento) => lista.cambiarBusqueda(evento.target.value)}
            placeholder={placeholderBusqueda}
          />
        </label>

        {puedeEditar && (
          <label className={estilos.campoFiltro}>
            <span>Estado</span>
            <select
              className={estilos.entrada}
              value={filtroActivo}
              onChange={(evento) => setFiltroActivo(evento.target.value)}
            >
              <option value="true">Activos</option>
              <option value="false">Inactivos</option>
              <option value="todos">Todos</option>
            </select>
          </label>
        )}
      </div>

      {(lista.error || errorAccion) && (
        <div className={estilos.errorListado} role="alert">
          {listaDeErrores(errorAccion ?? lista.error).map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      <div className={estilos.tablaContenedor}>
        <table className={estilos.tabla}>
          <thead>
            <tr>
              {columnas.map((columna) => (
                <th key={columna.etiqueta}>{columna.etiqueta}</th>
              ))}
              <th>Estado</th>
              {puedeEditar && <th>Acciones</th>}
            </tr>
          </thead>
          <tbody>
            {lista.resultados.map((registro) => (
              <tr key={registro.id}>
                {columnas.map((columna) => (
                  <td key={columna.etiqueta}>{columna.render(registro)}</td>
                ))}
                <td>
                  <span className={registro.activo ? estilos.badgeActivo : estilos.badgeInactivo}>
                    {registro.activo ? 'Activo' : 'Inactivo'}
                  </span>
                </td>
                {puedeEditar && (
                  <td>
                    <div className={estilos.acciones}>
                      <button
                        type="button"
                        className={estilos.botonSecundario}
                        onClick={() => abrirEditar(registro)}
                      >
                        Editar
                      </button>
                      <button
                        type="button"
                        className={estilos.botonSecundario}
                        onClick={() => alternarActivo(registro)}
                        disabled={procesandoId === registro.id}
                      >
                        {registro.activo ? 'Desactivar' : 'Reactivar'}
                      </button>
                    </div>
                  </td>
                )}
              </tr>
            ))}

            {lista.resultados.length === 0 && (
              <tr>
                <td className={estilos.vacio} colSpan={totalColumnas}>
                  {lista.cargando
                    ? 'Cargando…'
                    : lista.error
                      ? 'No se pudieron cargar los registros.'
                      : 'No hay registros para mostrar.'}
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

      <Modal abierto={modalAbierto} titulo={tituloModal} onCerrar={() => setModalAbierto(false)}>
        <FormularioCatalogo
          key={registroEditar?.id ?? 'nuevo'}
          recurso={recurso}
          campos={campos}
          registro={registroEditar}
          onGuardado={() => {
            setModalAbierto(false)
            lista.recargar()
          }}
          onCancelar={() => setModalAbierto(false)}
        />
      </Modal>
    </section>
  )
}

export default ListadoCatalogo
