import { useEffect, useMemo, useState } from 'react'

import { listarCatalogoActivo } from '../../api/catalogo.js'
import {
  crearVenta,
  listarMetodosPago,
  obtenerConfiguracionVentas,
  obtenerTasaDia,
} from '../../api/ventas.js'
import { useAuth } from '../../auth/contexto.js'
import { esAdministrador } from '../../utils/roles.js'
import { listaDeErrores } from '../../utils/errores.js'
import estilos from './Ventas.module.css'

function numero(valor) {
  const convertido = Number(valor ?? 0)
  return Number.isFinite(convertido) ? convertido : 0
}

function moneda(valor) {
  return numero(valor).toLocaleString('es-VE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

function Ventas() {
  const { usuario } = useAuth()
  const administrador = esAdministrador(usuario)
  const [buscar, setBuscar] = useState('')
  const [presentaciones, setPresentaciones] = useState([])
  const [carrito, setCarrito] = useState([])
  const [metodos, setMetodos] = useState([])
  const [metodoPago, setMetodoPago] = useState('')
  const [tasa, setTasa] = useState(null)
  const [limiteDescuento, setLimiteDescuento] = useState('5.00')
  const [descuento, setDescuento] = useState('0')
  const [error, setError] = useState(null)
  const [procesando, setProcesando] = useState(false)
  const [ventaCreada, setVentaCreada] = useState(null)

  useEffect(() => {
    let activo = true

    Promise.all([
      listarMetodosPago(),
      obtenerTasaDia(),
      obtenerConfiguracionVentas(),
    ]).then(([metodosDatos, tasaDatos, configDatos]) => {
      if (!activo) return
      setMetodos(metodosDatos)
      setTasa(tasaDatos)
      setLimiteDescuento(configDatos.descuento_maximo_vendedor)
      setMetodoPago(metodosDatos[0]?.id ? String(metodosDatos[0].id) : '')
    }).catch((fallo) => {
      if (activo) setError(fallo)
    })

    return () => {
      activo = false
    }
  }, [])

  useEffect(() => {
    let activo = true

    if (!buscar.trim()) {
      return () => {
        activo = false
      }
    }

    const temporizador = window.setTimeout(() => {
      listarCatalogoActivo('presentaciones', { buscar: buscar.trim(), page: 1 })
        .then((datos) => {
          if (activo) setPresentaciones(datos.results ?? [])
        })
        .catch((fallo) => {
          if (activo) setError(fallo)
        })
    }, 300)

    return () => {
      activo = false
      window.clearTimeout(temporizador)
    }
  }, [buscar])

  const subtotal = useMemo(
    () => carrito.reduce((total, linea) => total + numero(linea.precio_venta) * numero(linea.cantidad), 0),
    [carrito],
  )
  const montoDescuento = subtotal * numero(descuento) / 100
  const totalUsd = subtotal - montoDescuento
  const totalVes = totalUsd * numero(tasa?.valor)

  function agregar(presentacion) {
    setVentaCreada(null)
    setCarrito((actual) => {
      const existente = actual.find((linea) => linea.id === presentacion.id)
      if (existente) {
        return actual.map((linea) =>
          linea.id === presentacion.id
            ? { ...linea, cantidad: numero(linea.cantidad) + 1 }
            : linea,
        )
      }
      return [...actual, { ...presentacion, cantidad: 1 }]
    })
  }

  function cambiarCantidad(id, cantidad) {
    setCarrito((actual) =>
      actual.map((linea) =>
        linea.id === id ? { ...linea, cantidad } : linea,
      ),
    )
  }

  function quitar(id) {
    setCarrito((actual) => actual.filter((linea) => linea.id !== id))
  }

  async function confirmarVenta() {
    setError(null)

    if (!carrito.length) {
      setError('Agrega al menos una presentación a la venta.')
      return
    }

    const lineasInvalidas = carrito.filter((linea) => numero(linea.cantidad) <= 0)
    if (lineasInvalidas.length) {
      setError('Todas las cantidades deben ser mayores que cero.')
      return
    }

    const porcentaje = numero(descuento)
    if (!administrador && porcentaje > numero(limiteDescuento)) {
      setError(`El máximo de descuento permitido es ${limiteDescuento} %.`)
      return
    }

    setProcesando(true)
    try {
      const venta = await crearVenta({
        metodo_pago: Number(metodoPago),
        descuento_porcentaje: porcentaje.toFixed(2),
        lineas: carrito.map((linea) => ({
          presentacion: linea.id,
          cantidad: numero(linea.cantidad).toFixed(3),
        })),
      })
      setVentaCreada(venta)
      setCarrito([])
      setDescuento('0')
      setBuscar('')
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesando(false)
    }
  }

  return (
    <section className={estilos.contenedor}>
      <header className={estilos.cabecera}>
        <div>
          <h2 className={estilos.titulo}>Ventas</h2>
          <p className={estilos.descripcion}>Registra una venta a consumidor final y genera su nota de entrega.</p>
        </div>
      </header>

      {error && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(error).map((mensaje) => <p key={mensaje}>{mensaje}</p>)}
        </div>
      )}

      {ventaCreada && (
        <article className={`${estilos.panel} ${estilos.notaEntrega}`}>
          <h3>Nota de entrega Nº {ventaCreada.numero}</h3>
          <p>UUID: {ventaCreada.uuid}</p>
          <p>Método de pago: {ventaCreada.metodo_pago_nombre}</p>
          <p>Tasa usada: {moneda(ventaCreada.tasa_cambio)} Bs por USD</p>
          <table className={estilos.tabla}>
            <thead>
              <tr><th>Producto</th><th>Cantidad</th><th>Precio</th><th>Subtotal</th></tr>
            </thead>
            <tbody>
              {ventaCreada.detalles.map((detalle) => (
                <tr key={detalle.id}>
                  <td>{detalle.presentacion_nombre} — {detalle.presentacion_formato}</td>
                  <td>{detalle.cantidad}</td>
                  <td>$ {moneda(detalle.precio_unitario)}</td>
                  <td>$ {moneda(detalle.subtotal)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <p><strong>Descuento:</strong> {moneda(ventaCreada.descuento_monto)} USD ({ventaCreada.descuento_porcentaje} %)</p>
          <p><strong>Total:</strong> $ {moneda(ventaCreada.total_usd)} / Bs. {moneda(ventaCreada.total_ves)}</p>
          <button type="button" className={estilos.boton} onClick={() => window.print()}>Imprimir nota</button>
        </article>
      )}

      <div className={estilos.grid}>
        <section className={estilos.panel}>
          <h3>Buscar producto</h3>
          <label className={estilos.busqueda}>
            <span>Nombre, SKU o código de barras</span>
            <input
              className={estilos.entrada}
              value={buscar}
              onChange={(evento) => {
                setBuscar(evento.target.value)
                if (!evento.target.value.trim()) setPresentaciones([])
              }}
              placeholder="Escanea o escribe para buscar…"
              autoFocus
            />
          </label>

          <div className={estilos.resultados}>
            {presentaciones.map((presentacion) => (
              <article className={estilos.presentacion} key={presentacion.id}>
                <div>
                  <div className={estilos.nombre}>{presentacion.producto_nombre}</div>
                  <div className={estilos.detalle}>
                    {presentacion.formato_presentacion_nombre} · SKU {presentacion.sku} ·
                    {' '}Stock {presentacion.existencia_actual} · $ {moneda(presentacion.precio_venta)}
                  </div>
                </div>
                <button type="button" className={estilos.boton} onClick={() => agregar(presentacion)}>Agregar</button>
              </article>
            ))}
            {buscar && presentaciones.length === 0 && <p className={estilos.vacio}>No hay presentaciones coincidentes.</p>}
          </div>
        </section>

        <aside className={estilos.panel}>
          <h3>Venta actual</h3>

          {carrito.length === 0 ? (
            <p className={estilos.vacio}>El carrito está vacío.</p>
          ) : (
            <table className={estilos.tabla}>
              <thead>
                <tr><th>Producto</th><th>Cant.</th><th>Subtotal</th><th></th></tr>
              </thead>
              <tbody>
                {carrito.map((linea) => (
                  <tr key={linea.id}>
                    <td>{linea.producto_nombre}</td>
                    <td>
                      <input
                        className={estilos.cantidad}
                        type="number"
                        min="0.001"
                        step="0.001"
                        value={linea.cantidad}
                        onChange={(evento) => cambiarCantidad(linea.id, evento.target.value)}
                      />
                    </td>
                    <td>$ {moneda(numero(linea.cantidad) * numero(linea.precio_venta))}</td>
                    <td><button type="button" className={estilos.boton} onClick={() => quitar(linea.id)}>×</button></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}

          <div className={estilos.resumen}>
            <label className={estilos.campo}>
              <span className={estilos.etiqueta}>Método de pago</span>
              <select className={estilos.select} value={metodoPago} onChange={(evento) => setMetodoPago(evento.target.value)}>
                {metodos.map((metodo) => <option key={metodo.id} value={metodo.id}>{metodo.nombre}</option>)}
              </select>
            </label>

            <label className={estilos.campo}>
              <span className={estilos.etiqueta}>Descuento %</span>
              <input
                className={estilos.entrada}
                type="number"
                min="0"
                max={administrador ? '100' : limiteDescuento}
                step="0.01"
                value={descuento}
                onChange={(evento) => setDescuento(evento.target.value)}
              />
              {!administrador && <small>Máximo permitido: {limiteDescuento} %</small>}
            </label>

            <div className={estilos.lineaTotal}><span>Subtotal</span><strong>$ {moneda(subtotal)}</strong></div>
            <div className={estilos.lineaTotal}><span>Descuento</span><strong>$ {moneda(montoDescuento)}</strong></div>
            <div className={estilos.lineaTotal}><span>Total USD</span><strong className={estilos.total}>$ {moneda(totalUsd)}</strong></div>
            <div className={estilos.lineaTotal}><span>Total Bs</span><strong>Bs. {moneda(totalVes)}</strong></div>

            <button type="button" className={estilos.botonPrimario} onClick={confirmarVenta} disabled={procesando || !carrito.length}>
              {procesando ? 'Confirmando…' : 'Confirmar venta'}
            </button>
          </div>
        </aside>
      </div>
    </section>
  )
}

export default Ventas
