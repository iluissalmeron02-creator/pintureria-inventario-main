import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import { listarInventario } from '../../api/inventario.js'
import { useAuth } from '../../auth/contexto.js'
import { puedeAccederInventario } from '../../utils/roles.js'
import estilos from './inventario.module.css'

function IndicadorStock() {
  const { usuario } = useAuth()
  const [estado, setEstado] = useState({ cargando: true, total: 0, error: false })
  const tieneAcceso = puedeAccederInventario(usuario)

  useEffect(() => {
    let vigente = true
    if (!tieneAcceso) {
      return () => {
        vigente = false
      }
    }

    listarInventario('existencias', { bajo_stock: true, activo: true, page: 1 })
      .then((respuesta) => {
        if (vigente) {
          setEstado({ cargando: false, total: respuesta.count, error: false })
        }
      })
      .catch(() => {
        if (vigente) {
          setEstado({ cargando: false, total: 0, error: true })
        }
      })

    return () => {
      vigente = false
    }
  }, [tieneAcceso])

  if (!tieneAcceso || estado.cargando || (!estado.error && estado.total === 0)) {
    return null
  }

  return (
    <p className={estilos.indicador} role={estado.error ? 'status' : 'alert'}>
      {estado.error ? (
        'No se pudieron consultar las alertas de stock en este momento.'
      ) : (
        <>
          Hay {estado.total}{' '}
          {estado.total === 1 ? 'presentación bajo el' : 'presentaciones bajo el'} stock mínimo.{' '}
          <Link to="/inventario/alertas">Ver alertas</Link>
        </>
      )}
    </p>
  )
}

export default IndicadorStock
