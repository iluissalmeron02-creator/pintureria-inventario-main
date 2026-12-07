import estilos from './catalogo.module.css'

export const TAMANO_PAGINA = 50

function Paginacion({
  pagina,
  total,
  haySiguiente,
  hayAnterior,
  onAnterior,
  onSiguiente,
  deshabilitado = false,
}) {
  const totalPaginas = Math.max(1, Math.ceil(total / TAMANO_PAGINA))

  return (
    <div className={estilos.paginacion}>
      <span className={estilos.paginacionTotal}>
        {total} {total === 1 ? 'registro' : 'registros'}
      </span>

      <div className={estilos.paginacionControles}>
        <button
          type="button"
          className={estilos.boton}
          onClick={onAnterior}
          disabled={!hayAnterior || deshabilitado}
        >
          Anterior
        </button>
        <span className={estilos.paginacionEstado}>
          Página {pagina} de {totalPaginas}
        </span>
        <button
          type="button"
          className={estilos.boton}
          onClick={onSiguiente}
          disabled={!haySiguiente || deshabilitado}
        >
          Siguiente
        </button>
      </div>
    </div>
  )
}

export default Paginacion
