import { useMemo, useState } from 'react'

import { cambiarActivoUsuario, listarUsuarios } from '../../api/usuarios.js'
import { useListaPaginada } from '../../hooks/useListaPaginada.js'
import estilos from '../../components/catalogo/catalogo.module.css'
import Modal from '../../components/catalogo/Modal.jsx'
import Paginacion from '../../components/catalogo/Paginacion.jsx'
import { listaDeErrores } from '../../utils/errores.js'
import FormularioUsuarios from './FormularioUsuarios.jsx'

function Usuarios() {
  const [filtroActivo, setFiltroActivo] = useState('true')
  const [modalAbierto, setModalAbierto] = useState(false)
  const [usuarioEditar, setUsuarioEditar] = useState(null)
  const [errorAccion, setErrorAccion] = useState(null)
  const [procesandoId, setProcesandoId] = useState(null)

  const filtros = useMemo(() => {
    if (filtroActivo === 'todos') return {}
    return { activo: filtroActivo }
  }, [filtroActivo])

  const lista = useListaPaginada({
    recurso: 'usuarios',
    filtros,
    listar: (_recurso, parametros) => listarUsuarios(parametros),
  })

  function abrirNuevo() {
    setUsuarioEditar(null)
    setModalAbierto(true)
  }

  function abrirEditar(usuario) {
    setUsuarioEditar(usuario)
    setModalAbierto(true)
  }

  async function alternarActivo(usuario) {
    setErrorAccion(null)
    setProcesandoId(usuario.id)
    try {
      await cambiarActivoUsuario(usuario.id, !usuario.is_active)
      lista.recargar()
    } catch (fallo) {
      setErrorAccion(fallo)
    } finally {
      setProcesandoId(null)
    }
  }

  return (
    <section>
      <div className={estilos.cabecera}>
        <div>
          <h2 className={estilos.titulo}>Usuarios</h2>
          <p className={estilos.descripcion}>Crea usuarios, asigna roles y controla su acceso al sistema.</p>
        </div>
        <button type="button" className={estilos.botonPrimario} onClick={abrirNuevo}>Nuevo usuario</button>
      </div>

      <div className={estilos.filtros}>
        <label className={estilos.campoFiltro}>
          <span>Buscar</span>
          <input
            type="search"
            className={estilos.entrada}
            value={lista.buscar}
            onChange={(evento) => lista.cambiarBusqueda(evento.target.value)}
            placeholder="Buscar por usuario, nombre o correo…"
          />
        </label>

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
      </div>

      {(lista.error || errorAccion) && (
        <div className={estilos.errorListado} role="alert">
          {listaDeErrores(errorAccion ?? lista.error).map((mensaje) => <p key={mensaje}>{mensaje}</p>)}
        </div>
      )}

      <div className={estilos.tablaContenedor}>
        <table className={estilos.tabla}>
          <thead>
            <tr>
              <th>Usuario</th>
              <th>Nombre</th>
              <th>Correo</th>
              <th>Rol</th>
              <th>Estado</th>
              <th>Acciones</th>
            </tr>
          </thead>
          <tbody>
            {lista.resultados.map((usuario) => (
              <tr key={usuario.id}>
                <td>{usuario.username}</td>
                <td>{usuario.nombre || '—'}</td>
                <td>{usuario.email || '—'}</td>
                <td>{usuario.roles?.join(', ') || 'Sin rol'}</td>
                <td>
                  <span className={usuario.is_active ? estilos.badgeActivo : estilos.badgeInactivo}>
                    {usuario.is_active ? 'Activo' : 'Inactivo'}
                  </span>
                </td>
                <td>
                  <div className={estilos.acciones}>
                    <button type="button" className={estilos.botonSecundario} onClick={() => abrirEditar(usuario)}>Editar</button>
                    <button
                      type="button"
                      className={estilos.botonSecundario}
                      onClick={() => alternarActivo(usuario)}
                      disabled={procesandoId === usuario.id}
                    >
                      {usuario.is_active ? 'Desactivar' : 'Reactivar'}
                    </button>
                  </div>
                </td>
              </tr>
            ))}

            {lista.resultados.length === 0 && (
              <tr>
                <td className={estilos.vacio} colSpan="6">
                  {lista.cargando ? 'Cargando…' : lista.error ? 'No se pudieron cargar los usuarios.' : 'No hay usuarios para mostrar.'}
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

      <Modal abierto={modalAbierto} titulo={usuarioEditar ? 'Editar usuario' : 'Nuevo usuario'} onCerrar={() => setModalAbierto(false)}>
        <FormularioUsuarios
          key={usuarioEditar?.id ?? 'nuevo'}
          usuario={usuarioEditar}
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

export default Usuarios
