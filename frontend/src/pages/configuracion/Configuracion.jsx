import { useEffect, useState } from 'react'

import {
  actualizarConfiguracionVentas,
  listarTasasCambio,
  obtenerConfiguracionVentas,
  obtenerTasaDia,
  registrarTasaCambio,
  sincronizarTasaBcv,
} from '../../api/ventas.js'
import { listaDeErrores } from '../../utils/errores.js'
import estilos from './Configuracion.module.css'

function numero(valor) {
  const convertido = Number(valor ?? 0)
  return Number.isFinite(convertido) ? convertido : 0
}

function moneda(valor) {
  return numero(valor).toLocaleString('es-VE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 6,
  })
}

function Configuracion() {
  const hoy = new Date().toISOString().slice(0, 10)
  const [fecha, setFecha] = useState(hoy)
  const [tasa, setTasa] = useState('')
  const [descuento, setDescuento] = useState('5.00')
  const [tasas, setTasas] = useState([])
  const [error, setError] = useState(null)
  const [exito, setExito] = useState(null)
  const [procesandoTasa, setProcesandoTasa] = useState(false)
  const [procesandoDescuento, setProcesandoDescuento] = useState(false)
  const [sincronizandoBcv, setSincronizandoBcv] = useState(false)

  useEffect(() => {
    let activo = true

    Promise.all([
      obtenerTasaDia().catch(() => null),
      obtenerConfiguracionVentas(),
      listarTasasCambio(),
    ]).then(([tasaDia, configuracion, historial]) => {
      if (!activo) return
      setFecha(tasaDia?.fecha ?? hoy)
      setTasa(tasaDia?.valor ?? '')
      setDescuento(configuracion.descuento_maximo_vendedor)
      setTasas(historial)
    }).catch((fallo) => {
      if (activo) setError(fallo)
    })

    return () => {
      activo = false
    }
  }, [hoy])

  async function guardarTasa(evento) {
    evento.preventDefault()
    setError(null)
    setExito(null)

    if (!fecha) {
      setError('Selecciona la fecha de la tasa.')
      return
    }
    if (numero(tasa) <= 0) {
      setError('La tasa debe ser mayor que cero.')
      return
    }

    setProcesandoTasa(true)
    try {
      await registrarTasaCambio(fecha, numero(tasa).toFixed(6))
      const historial = await listarTasasCambio()
      setTasas(historial)
      setExito('La tasa de cambio fue guardada correctamente.')
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesandoTasa(false)
    }
  }

  async function guardarDescuento(evento) {
    evento.preventDefault()
    setError(null)
    setExito(null)

    const valor = numero(descuento)
    if (valor < 0 || valor > 100) {
      setError('El descuento debe estar entre 0 y 100 %.')
      return
    }

    setProcesandoDescuento(true)
    try {
      await actualizarConfiguracionVentas(valor.toFixed(2))
      setDescuento(valor.toFixed(2))
      setExito('El límite de descuento fue actualizado.')
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesandoDescuento(false)
    }
  }

  async function sincronizarBcv() {
    setError(null)
    setExito(null)
    setSincronizandoBcv(true)
    try {
      const resultado = await sincronizarTasaBcv()
      setFecha(resultado.fecha)
      setTasa(resultado.valor)
      const historial = await listarTasasCambio()
      setTasas(historial)
      setExito('Tasa oficial del BCV sincronizada correctamente.')
    } catch (fallo) {
      setError(fallo)
    } finally {
      setSincronizandoBcv(false)
    }
  }

  return (
    <section className={estilos.contenedor}>
      <header>
        <h2 className={estilos.titulo}>Configuración</h2>
        <p className={estilos.descripcion}>Define la tasa de cambio y el límite de descuento para el Vendedor.</p>
      </header>

      {error && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(error).map((mensaje) => <p key={mensaje}>{mensaje}</p>)}
        </div>
      )}

      {exito && <div className={estilos.exito} role="status">{exito}</div>}

      <div className={estilos.grid}>
        <article className={estilos.panel}>
          <h3>Tasa de cambio</h3>
          <p>Bolívares por 1 dólar estadounidense.</p>
          <form className={estilos.formulario} onSubmit={guardarTasa}>
            <label className={estilos.campo}>
              <span>Fecha</span>
              <input
                className={estilos.entrada}
                type="date"
                value={fecha}
                onChange={(evento) => setFecha(evento.target.value)}
              />
            </label>

            <label className={estilos.campo}>
              <span>Tasa Bs por USD</span>
              <input
                className={estilos.entrada}
                type="number"
                min="0.000001"
                step="0.000001"
                value={tasa}
                onChange={(evento) => setTasa(evento.target.value)}
                placeholder="Ej: 36.500000"
              />
            </label>

            <button type="submit" className={estilos.botonPrimario} disabled={procesandoTasa}>
              {procesandoTasa ? 'Guardando…' : 'Guardar tasa'}
            </button>

            <button
              type="button"
              className={estilos.botonSecundario}
              onClick={sincronizarBcv}
              disabled={sincronizandoBcv || procesandoTasa}
            >
              {sincronizandoBcv ? 'Consultando BCV…' : 'Sincronizar con BCV'}
            </button>
          </form>
        </article>

        <article className={estilos.panel}>
          <h3>Descuento máximo del Vendedor</h3>
          <p>Porcentaje máximo permitido sin aprobación del Administrador.</p>
          <form className={estilos.formulario} onSubmit={guardarDescuento}>
            <label className={estilos.campo}>
              <span>Porcentaje máximo</span>
              <input
                className={estilos.entrada}
                type="number"
                min="0"
                max="100"
                step="0.01"
                value={descuento}
                onChange={(evento) => setDescuento(evento.target.value)}
              />
            </label>

            <button type="submit" className={estilos.botonPrimario} disabled={procesandoDescuento}>
              {procesandoDescuento ? 'Guardando…' : 'Actualizar límite'}
            </button>
          </form>
        </article>
      </div>

      <article className={estilos.panel}>
        <h3>Historial de tasas</h3>
        {tasas.length === 0 ? (
          <p className={estilos.vacio}>No hay tasas registradas.</p>
        ) : (
          <div className={estilos.tablaContenedor}>
            <table className={estilos.tabla}>
              <thead>
                <tr><th>Fecha</th><th>Bs por USD</th></tr>
              </thead>
              <tbody>
                {tasas.map((registro) => (
                  <tr key={registro.fecha}>
                    <td>{registro.fecha}</td>
                    <td>{moneda(registro.valor)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </article>
    </section>
  )
}

export default Configuracion
