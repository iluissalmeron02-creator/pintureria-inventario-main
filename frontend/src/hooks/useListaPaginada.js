import { useCallback, useEffect, useState } from 'react'

import { listarCatalogo } from '../api/catalogo.js'
import { useDebounce } from './useDebounce.js'

const RESULTADO_VACIO = { count: 0, next: null, previous: null, results: [] }
const ESTADO_INICIAL = { solicitud: null, datos: RESULTADO_VACIO, error: null }

export function useListaPaginada({
  recurso,
  filtros = {},
  debounceMs = 300,
  listar = listarCatalogo,
} = {}) {
  const [buscar, setBuscar] = useState('')
  const busquedaDiferida = useDebounce(buscar, debounceMs)
  const [estadoPagina, setEstadoPagina] = useState({ clave: '', pagina: 1 })
  const [estado, setEstado] = useState(ESTADO_INICIAL)
  const [version, setVersion] = useState(0)

  const clave = JSON.stringify({ buscar: busquedaDiferida, ...filtros })
  const pagina = estadoPagina.clave === clave ? estadoPagina.pagina : 1
  const solicitud = `${version}|${recurso}|${clave}|${pagina}`
  const vigente = estado.solicitud === solicitud

  const irAPagina = useCallback(
    (nuevaPagina) => {
      setEstadoPagina({ clave, pagina: nuevaPagina })
    },
    [clave],
  )

  const recargar = useCallback(() => setVersion((actual) => actual + 1), [])

  useEffect(() => {
    let activo = true
    const parametros = JSON.parse(clave)
    if (!parametros.buscar) {
      delete parametros.buscar
    }

    listar(recurso, { ...parametros, page: pagina })
      .then((respuesta) => {
        if (activo) {
          setEstado({ solicitud, datos: respuesta, error: null })
        }
      })
      .catch((fallo) => {
        if (!activo) {
          return
        }

        // Si la página quedó fuera de rango (por ejemplo, al desactivar el
        // último registro), retrocede una página en lugar de mostrar un error.
        if (fallo?.response?.status === 404 && pagina > 1) {
          setEstadoPagina({ clave, pagina: pagina - 1 })
          return
        }

        setEstado({ solicitud, datos: RESULTADO_VACIO, error: fallo })
      })

    return () => {
      activo = false
    }
  }, [listar, recurso, clave, pagina, solicitud])

  return {
    buscar,
    cambiarBusqueda: setBuscar,
    pagina,
    irAPagina,
    datos: vigente ? estado.datos : RESULTADO_VACIO,
    cargando: !vigente,
    error: vigente ? estado.error : null,
    recargar,
    resultados: vigente ? estado.datos.results : RESULTADO_VACIO.results,
    total: vigente ? estado.datos.count : 0,
  }
}
