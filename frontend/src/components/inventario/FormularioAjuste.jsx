import { useEffect, useMemo, useState } from 'react'

import { crearAjuste, obtenerInventario } from '../../api/inventario.js'
import { listaDeErrores } from '../../utils/errores.js'
import { formatearDecimal } from '../../utils/formato.js'
import SelectorCatalogo from '../catalogo/SelectorCatalogo.jsx'
import estilos from './inventario.module.css'

function etiquetaPresentacion(item) {
  return `${item.producto_nombre} — ${item.formato_presentacion_nombre} (${item.sku})`
}

function FormularioAjuste({
  presentacionInicial = '',
  onGuardado = () => {},
  onCancelar = () => {},
}) {
  const [presentacion, setPresentacion] = useState(
    presentacionInicial ? String(presentacionInicial) : '',
  )
  const [consultaPresentacion, setConsultaPresentacion] = useState({
    id: null,
    datos: null,
    error: null,
  })
  const [tipo, setTipo] = useState('ajuste_positivo')
  const [cantidad, setCantidad] = useState('')
  const [motivo, setMotivo] = useState('')
  const [error, setError] = useState(null)
  const [guardando, setGuardando] = useState(false)

  useEffect(() => {
    if (!presentacion) {
      return undefined
    }

    let vigente = true
    obtenerInventario('existencias', presentacion)
      .then((datos) => {
        if (vigente) {
          setConsultaPresentacion({ id: presentacion, datos, error: null })
        }
      })
      .catch((fallo) => {
        if (vigente) {
          setConsultaPresentacion({ id: presentacion, datos: null, error: fallo })
        }
      })

    return () => {
      vigente = false
    }
  }, [presentacion])

  const datosPresentacion =
    consultaPresentacion.id === presentacion ? consultaPresentacion.datos : null
  const errorConsulta = consultaPresentacion.id === presentacion ? consultaPresentacion.error : null
  const cargandoPresentacion = Boolean(presentacion && consultaPresentacion.id !== presentacion)
  const saldoPrevio = Number(datosPresentacion?.existencia_actual ?? 0)
  const cantidadNumero = Number(cantidad)
  const saldoPrevioCalculado = useMemo(() => {
    if (!cantidad || !Number.isFinite(cantidadNumero)) {
      return saldoPrevio
    }
    return tipo === 'ajuste_positivo' ? saldoPrevio + cantidadNumero : saldoPrevio - cantidadNumero
  }, [cantidad, cantidadNumero, saldoPrevio, tipo])

  async function enviar(evento) {
    evento.preventDefault()
    setError(null)

    if (
      !presentacion ||
      !datosPresentacion ||
      !Number.isFinite(cantidadNumero) ||
      cantidadNumero <= 0 ||
      !motivo.trim()
    ) {
      setError('Selecciona una presentación e indica una cantidad mayor que cero y un motivo.')
      return
    }
    if (saldoPrevioCalculado < 0) {
      setError('El ajuste dejaría la existencia en negativo.')
      return
    }

    setGuardando(true)
    try {
      await crearAjuste({
        presentacion,
        tipo,
        cantidad,
        motivo: motivo.trim(),
      })
      onGuardado()
    } catch (fallo) {
      setError(fallo)
    } finally {
      setGuardando(false)
    }
  }

  const mensajesError = typeof error === 'string' ? [error] : error ? listaDeErrores(error) : []

  return (
    <form className={estilos.formulario} onSubmit={enviar}>
      <SelectorCatalogo
        etiqueta="Presentación"
        recurso="presentaciones"
        value={presentacion}
        etiquetaItem={etiquetaPresentacion}
        soloActivos={false}
        requerido
        onChange={(valor) => {
          setPresentacion(valor ?? '')
          setError(null)
        }}
      />

      {datosPresentacion && (
        <p className={estilos.datoStock}>
          Existencia actual:{' '}
          <strong>{formatearDecimal(datosPresentacion.existencia_actual, 3)}</strong>
        </p>
      )}
      {cargandoPresentacion && <p role="status">Consultando existencia…</p>}
      {errorConsulta && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(errorConsulta).map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      <label className={estilos.campo}>
        <span>Tipo de movimiento</span>
        <select
          className={estilos.entrada}
          value={tipo}
          onChange={(evento) => setTipo(evento.target.value)}
        >
          <option value="ajuste_positivo">Ajuste positivo</option>
          <option value="ajuste_negativo">Ajuste negativo</option>
          <option value="merma">Merma</option>
        </select>
      </label>

      <label className={estilos.campo}>
        <span>Cantidad</span>
        <input
          className={estilos.entrada}
          type="number"
          min="0.001"
          step="0.001"
          required
          value={cantidad}
          onChange={(evento) => setCantidad(evento.target.value)}
        />
      </label>

      <label className={estilos.campo}>
        <span>Motivo</span>
        <textarea
          className={estilos.entrada}
          required
          rows="3"
          value={motivo}
          onChange={(evento) => setMotivo(evento.target.value)}
        />
      </label>

      {presentacion && !cargandoPresentacion && (
        <p className={estilos.datoStock}>
          Saldo resultante estimado: <strong>{formatearDecimal(saldoPrevioCalculado, 3)}</strong>
        </p>
      )}

      {mensajesError.length > 0 && (
        <div className={estilos.error} role="alert">
          {mensajesError.map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      <div className={estilos.accionesFormulario}>
        <button type="button" className={estilos.boton} onClick={onCancelar}>
          Cancelar
        </button>
        <button type="submit" className={estilos.botonPrimario} disabled={guardando}>
          {guardando ? 'Guardando…' : 'Registrar ajuste'}
        </button>
      </div>
    </form>
  )
}

export default FormularioAjuste
