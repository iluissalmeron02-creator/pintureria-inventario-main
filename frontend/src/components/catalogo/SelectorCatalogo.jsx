import { useEffect, useId, useRef, useState } from 'react'

import { listarCatalogo, listarCatalogoActivo, obtenerCatalogo } from '../../api/catalogo.js'
import { useDebounce } from '../../hooks/useDebounce.js'
import { mensajeDeError } from '../../utils/errores.js'
import estilos from './catalogo.module.css'

const CONSULTA_INICIAL = {
  claveBusqueda: null,
  resultados: [],
  hayMas: false,
  pagina: 0,
  error: null,
}

function etiquetaPorDefecto(item) {
  if (item.abreviatura) {
    return `${item.nombre} (${item.abreviatura})`
  }
  if (item.unidad_medida_nombre && item.contenido) {
    return `${item.nombre} (${item.contenido} ${item.unidad_medida_nombre})`
  }
  return item.nombre ?? `#${item.id}`
}

function SelectorCatalogo({
  id,
  etiqueta,
  recurso,
  value,
  onChange,
  requerido = false,
  permitirVacio = false,
  etiquetaInicial = '',
  valorInicial = '',
  placeholder = 'Buscar…',
  etiquetaItem,
  soloActivos = true,
}) {
  const idGenerado = useId()
  const idControl = id ?? idGenerado
  const idLista = `${idControl}-lista`
  const contenedorRef = useRef(null)
  const [abierto, setAbierto] = useState(false)
  const [busqueda, setBusqueda] = useState('')
  const busquedaDiferida = useDebounce(busqueda, 300)
  const [paginaEstado, setPaginaEstado] = useState({ clave: '', pagina: 1 })
  const [consulta, setConsulta] = useState(CONSULTA_INICIAL)
  const [etiquetas, setEtiquetas] = useState({})

  const pagina = paginaEstado.clave === busquedaDiferida ? paginaEstado.pagina : 1
  const claveBusqueda = `${recurso}|${busquedaDiferida}`
  const consultaVigente = consulta.claveBusqueda === claveBusqueda
  const resultados = consultaVigente ? consulta.resultados : []
  const hayMas = consultaVigente ? consulta.hayMas : false
  const error = consultaVigente ? consulta.error : null
  const cargando = abierto && (!consultaVigente || consulta.pagina < pagina)
  const tieneValor = value !== null && value !== undefined && value !== ''
  const claveValor = tieneValor ? `${recurso}|${value}` : null
  const etiquetaSeleccionada = !tieneValor
    ? ''
    : etiquetaInicial && String(value) === String(valorInicial)
      ? etiquetaInicial
      : (etiquetas[claveValor] ?? '')
  const formatearEtiqueta = etiquetaItem ?? etiquetaPorDefecto

  useEffect(() => {
    if (!abierto) {
      return undefined
    }

    function alClicFuera(evento) {
      if (contenedorRef.current && !contenedorRef.current.contains(evento.target)) {
        setAbierto(false)
      }
    }

    document.addEventListener('mousedown', alClicFuera)
    return () => document.removeEventListener('mousedown', alClicFuera)
  }, [abierto])

  useEffect(() => {
    if (!tieneValor) {
      return undefined
    }
    if (etiquetaInicial && String(value) === String(valorInicial)) {
      return undefined
    }
    if (etiquetas[claveValor]) {
      return undefined
    }

    let vigente = true
    obtenerCatalogo(recurso, value)
      .then((item) => {
        if (vigente) {
          setEtiquetas((previas) => ({
            ...previas,
            [claveValor]: formatearEtiqueta(item),
          }))
        }
      })
      .catch(() => {})

    return () => {
      vigente = false
    }
  }, [
    tieneValor,
    value,
    recurso,
    etiquetaInicial,
    valorInicial,
    claveValor,
    etiquetas,
    formatearEtiqueta,
  ])

  useEffect(() => {
    if (!abierto) {
      return undefined
    }

    const yaCargado = consulta.claveBusqueda === claveBusqueda && consulta.pagina >= pagina
    if (yaCargado) {
      return undefined
    }

    let vigente = true
    const listar = soloActivos ? listarCatalogoActivo : listarCatalogo
    listar(recurso, {
      buscar: busquedaDiferida,
      page: pagina,
    })
      .then((respuesta) => {
        if (!vigente) {
          return
        }
        setConsulta((previa) => {
          const mismaBusqueda = previa.claveBusqueda === claveBusqueda
          return {
            claveBusqueda,
            resultados:
              pagina === 1 || !mismaBusqueda
                ? respuesta.results
                : [...previa.resultados, ...respuesta.results],
            hayMas: Boolean(respuesta.next),
            pagina,
            error: null,
          }
        })
      })
      .catch((fallo) => {
        if (!vigente) {
          return
        }
        setConsulta((previa) => ({
          claveBusqueda,
          resultados: previa.claveBusqueda === claveBusqueda ? previa.resultados : [],
          hayMas: false,
          pagina,
          error: fallo,
        }))
      })

    return () => {
      vigente = false
    }
  }, [abierto, recurso, busquedaDiferida, pagina, claveBusqueda, consulta, soloActivos])

  function abrirLista() {
    setAbierto(true)
    setPaginaEstado({ clave: busquedaDiferida, pagina: 1 })
    setConsulta(CONSULTA_INICIAL)
  }

  function seleccionar(item) {
    if (item === null) {
      onChange(null)
    } else {
      onChange(String(item.id))
      setEtiquetas((previas) => ({
        ...previas,
        [`${recurso}|${item.id}`]: formatearEtiqueta(item),
      }))
    }
    setAbierto(false)
    setBusqueda('')
  }

  function cargarMas() {
    setPaginaEstado({ clave: busquedaDiferida, pagina: pagina + 1 })
  }

  function quitarValor() {
    onChange(null)
    setAbierto(false)
    setBusqueda('')
  }

  return (
    <div className={estilos.selector} ref={contenedorRef}>
      {etiqueta && (
        <label className={estilos.etiquetaCampo} htmlFor={idControl}>
          {etiqueta}
          {requerido && <span aria-hidden="true"> *</span>}
        </label>
      )}

      <div className={estilos.selectorControl}>
        <input
          id={idControl}
          type="text"
          role="combobox"
          aria-expanded={abierto}
          aria-controls={idLista}
          aria-autocomplete="list"
          aria-required={requerido}
          autoComplete="off"
          className={estilos.entrada}
          placeholder={placeholder}
          value={abierto ? busqueda : etiquetaSeleccionada}
          onChange={(evento) => {
            setBusqueda(evento.target.value)
            setAbierto(true)
          }}
          onFocus={abrirLista}
          onKeyDown={(evento) => {
            if (evento.key === 'Escape') {
              setAbierto(false)
              setBusqueda('')
            }
          }}
        />

        {permitirVacio && tieneValor && (
          <button type="button" className={estilos.botonQuitar} onClick={quitarValor}>
            Quitar
          </button>
        )}
      </div>

      {abierto && (
        <div id={idLista} role="listbox" className={estilos.selectorLista}>
          {permitirVacio && (
            <button
              type="button"
              role="option"
              aria-selected={!tieneValor}
              className={estilos.opcion}
              onClick={() => seleccionar(null)}
            >
              Sin asignar
            </button>
          )}

          {resultados.map((item) => (
            <button
              key={item.id}
              type="button"
              role="option"
              aria-selected={String(item.id) === String(value)}
              className={
                String(item.id) === String(value)
                  ? `${estilos.opcion} ${estilos.opcionActiva}`
                  : estilos.opcion
              }
              onClick={() => seleccionar(item)}
            >
              {formatearEtiqueta(item)}
            </button>
          ))}

          {cargando && <p className={estilos.selectorMensaje}>Cargando…</p>}

          {!cargando && resultados.length === 0 && (
            <p className={estilos.selectorMensaje}>Sin resultados.</p>
          )}

          {error && (
            <p className={estilos.selectorError} role="alert">
              {mensajeDeError(error)}
            </p>
          )}

          {hayMas && !cargando && (
            <button type="button" className={estilos.botonCargarMas} onClick={cargarMas}>
              Cargar más
            </button>
          )}
        </div>
      )}
    </div>
  )
}

export default SelectorCatalogo
