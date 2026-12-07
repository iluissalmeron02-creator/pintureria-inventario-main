import { useEffect, useMemo, useState } from 'react'

import { listarCatalogoActivo } from '../../api/catalogo.js'
import {
  actualizarProveedor,
  confirmarCompra,
  crearCompra,
  crearProveedor,
  listarCompras,
  listarProveedores,
} from '../../api/compras.js'
import { listaDeErrores } from '../../utils/errores.js'
import estilos from './Compras.module.css'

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

const proveedorInicial = {
  nombre: '',
  rif: '',
  contacto_nombre: '',
  telefono: '',
  email: '',
  condiciones_pago: '',
}

function Compras() {
  const [vista, setVista] = useState('compras')
  const [proveedores, setProveedores] = useState([])
  const [compras, setCompras] = useState([])
  const [presentaciones, setPresentaciones] = useState([])
  const [buscarPresentacion, setBuscarPresentacion] = useState('')
  const [buscar, setBuscar] = useState('')
  const [proveedor, setProveedor] = useState('')
  const [numeroFactura, setNumeroFactura] = useState('')
  const [fechaDocumento, setFechaDocumento] = useState(() => new Date().toISOString().slice(0, 10))
  const [lineas, setLineas] = useState([])
  const [proveedorFormulario, setProveedorFormulario] = useState(proveedorInicial)
  const [proveedorEditar, setProveedorEditar] = useState(null)
  const [error, setError] = useState(null)
  const [procesando, setProcesando] = useState(false)

  useEffect(() => {
    let activo = true

    Promise.all([
      listarProveedores({ activo: true }),
      listarCompras(),
    ]).then(([proveedoresDatos, comprasDatos]) => {
      if (!activo) return
      setProveedores(proveedoresDatos.results ?? proveedoresDatos)
      setCompras(comprasDatos.results ?? comprasDatos)
    }).catch((fallo) => {
      if (activo) setError(fallo)
    })

    return () => {
      activo = false
    }
  }, [])

  useEffect(() => {
    let activo = true

    if (!buscarPresentacion.trim()) {
      return () => {
        activo = false
      }
    }

    const temporizador = window.setTimeout(() => {
      listarCatalogoActivo('presentaciones', { buscar: buscarPresentacion.trim(), page: 1 })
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
  }, [buscarPresentacion])

  const totalCompra = useMemo(
    () => lineas.reduce(
      (total, linea) => total + numero(linea.cantidad) * numero(linea.costo_unitario),
      0,
    ),
    [lineas],
  )

  function agregarLinea(presentacion) {
    setLineas((actuales) => {
      if (actuales.some((linea) => linea.presentacion === presentacion.id)) return actuales
      return [...actuales, {
        presentacion: presentacion.id,
        presentacion_nombre: presentacion.producto_nombre,
        presentacion_sku: presentacion.sku,
        presentacion_formato: presentacion.formato_presentacion_nombre,
        cantidad: '1.000',
        costo_unitario: '',
      }]
    })
  }

  function cambiarLinea(presentacion, campo, valor) {
    setLineas((actuales) => actuales.map((linea) =>
      linea.presentacion === presentacion
        ? { ...linea, [campo]: valor }
        : linea,
    ))
  }

  function quitarLinea(presentacion) {
    setLineas((actuales) => actuales.filter((linea) => linea.presentacion !== presentacion))
  }

  async function confirmarNuevaCompra() {
    setError(null)

    if (!proveedor) {
      setError('Selecciona un proveedor.')
      return
    }
    if (!numeroFactura.trim()) {
      setError('La factura del proveedor es obligatoria.')
      return
    }
    if (!lineas.length) {
      setError('Agrega al menos una presentación.')
      return
    }

    const invalidas = lineas.filter((linea) =>
      numero(linea.cantidad) <= 0 || numero(linea.costo_unitario) < 0,
    )
    if (invalidas.length) {
      setError('Todas las líneas deben tener cantidad mayor que cero y costo válido.')
      return
    }

    setProcesando(true)
    try {
      await crearCompra({
        proveedor: Number(proveedor),
        numero_factura_proveedor: numeroFactura.trim(),
        fecha_documento: fechaDocumento,
        lineas: lineas.map((linea) => ({
          presentacion: linea.presentacion,
          cantidad: numero(linea.cantidad).toFixed(3),
          costo_unitario: numero(linea.costo_unitario).toFixed(4),
        })),
      })
      setProveedor('')
      setNumeroFactura('')
      setLineas([])
      setBuscarPresentacion('')
      setPresentaciones([])
      const datos = await listarCompras()
      setCompras(datos.results ?? datos)
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesando(false)
    }
  }

  async function confirmarRecepcion(compra) {
    setError(null)
    setProcesando(true)
    try {
      await confirmarCompra(compra.id)
      const datos = await listarCompras()
      setCompras(datos.results ?? datos)
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesando(false)
    }
  }

  function editarProveedor(proveedorRegistro) {
    setProveedorEditar(proveedorRegistro)
    setProveedorFormulario({
      nombre: proveedorRegistro.nombre,
      rif: proveedorRegistro.rif,
      contacto_nombre: proveedorRegistro.contacto_nombre ?? '',
      telefono: proveedorRegistro.telefono ?? '',
      email: proveedorRegistro.email ?? '',
      condiciones_pago: proveedorRegistro.condiciones_pago ?? '',
    })
  }

  async function guardarProveedor(evento) {
    evento.preventDefault()
    setError(null)
    setProcesando(true)
    try {
      if (proveedorEditar) {
        await actualizarProveedor(proveedorEditar.id, proveedorFormulario)
      } else {
        await crearProveedor(proveedorFormulario)
      }
      setProveedorEditar(null)
      setProveedorFormulario(proveedorInicial)
      const datos = await listarProveedores({ activo: true })
      setProveedores(datos.results ?? datos)
    } catch (fallo) {
      setError(fallo)
    } finally {
      setProcesando(false)
    }
  }

  async function alternarProveedor(proveedorRegistro) {
    setError(null)
    setProcesando(true)
    try {
      await actualizarProveedor(proveedorRegistro.id, { activo: !proveedorRegistro.activo })
      const datos = await listarProveedores()
      setProveedores(datos.results ?? datos)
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
          <h2 className={estilos.titulo}>Compras</h2>
          <p className={estilos.descripcion}>Gestiona proveedores y registra compras con recepción de mercancía.</p>
        </div>
      </header>

      <div className={estilos.pestanas}>
        <button
          type="button"
          className={`${estilos.pestana} ${vista === 'compras' ? estilos.pestanaActiva : ''}`}
          onClick={() => setVista('compras')}
        >Compras</button>
        <button
          type="button"
          className={`${estilos.pestana} ${vista === 'proveedores' ? estilos.pestanaActiva : ''}`}
          onClick={() => setVista('proveedores')}
        >Proveedores</button>
      </div>

      {error && (
        <div className={estilos.error} role="alert">
          {listaDeErrores(error).map((mensaje) => <p key={mensaje}>{mensaje}</p>)}
        </div>
      )}

      {vista === 'compras' && (
        <div className={estilos.grid}>
          <section className={estilos.panel}>
            <h3>Compras registradas</h3>
            <div className={estilos.filtros}>
              <label className={estilos.campoFiltro}>
                <span>Buscar</span>
                <input
                  className={estilos.entrada}
                  type="search"
                  value={buscar}
                  onChange={(evento) => setBuscar(evento.target.value)}
                  placeholder="Factura o proveedor…"
                />
              </label>
            </div>

            <div className={estilos.tablaContenedor}>
              <table className={estilos.tabla}>
                <thead>
                  <tr>
                    <th>Factura</th>
                    <th>Proveedor</th>
                    <th>Fecha</th>
                    <th>Total</th>
                    <th>Estado</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {compras
                    .filter((compra) => {
                      const texto = `${compra.numero_factura_proveedor} ${compra.proveedor_nombre}`.toLowerCase()
                      return texto.includes(buscar.trim().toLowerCase())
                    })
                    .map((compra) => (
                      <tr key={compra.id}>
                        <td>{compra.numero_factura_proveedor}</td>
                        <td>{compra.proveedor_nombre}</td>
                        <td>{compra.fecha_documento}</td>
                        <td>$ {moneda(compra.total)}</td>
                        <td>
                          <span className={compra.esta_confirmada ? estilos.badgeConfirmada : estilos.badgeBorrador}>
                            {compra.esta_confirmada ? 'Confirmada' : 'Borrador'}
                          </span>
                        </td>
                        <td>
                          {!compra.esta_confirmada && (
                            <button
                              type="button"
                              className={estilos.botonPrimario}
                              onClick={() => confirmarRecepcion(compra)}
                              disabled={procesando || !compra.detalles?.length}
                            >Confirmar recepción</button>
                          )}
                        </td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </section>

          <aside className={estilos.panel}>
            <h3>Nueva compra</h3>
            <div className={estilos.formulario}>
              <label className={estilos.campo}>
                <span>Proveedor</span>
                <select className={estilos.select} value={proveedor} onChange={(evento) => setProveedor(evento.target.value)}>
                  <option value="">Selecciona un proveedor</option>
                  {proveedores.map((registro) => (
                    <option key={registro.id} value={registro.id}>{registro.nombre}</option>
                  ))}
                </select>
              </label>

              <label className={estilos.campo}>
                <span>Número de factura</span>
                <input
                  className={estilos.entrada}
                  value={numeroFactura}
                  onChange={(evento) => setNumeroFactura(evento.target.value)}
                  maxLength={50}
                />
              </label>

              <label className={estilos.campo}>
                <span>Fecha del documento</span>
                <input
                  className={estilos.entrada}
                  type="date"
                  value={fechaDocumento}
                  onChange={(evento) => setFechaDocumento(evento.target.value)}
                />
              </label>

              <label className={estilos.campo}>
                <span>Buscar presentación</span>
                <input
                  className={estilos.entrada}
                  value={buscarPresentacion}
                  onChange={(evento) => {
                    setBuscarPresentacion(evento.target.value)
                    if (!evento.target.value.trim()) setPresentaciones([])
                  }}
                  placeholder="Nombre, SKU o código de barras…"
                />
              </label>

              {presentaciones.map((presentacion) => (
                <button
                  key={presentacion.id}
                  type="button"
                  className={estilos.botonSecundario}
                  onClick={() => agregarLinea(presentacion)}
                >
                  + {presentacion.producto_nombre} · {presentacion.formato_presentacion_nombre} · {presentacion.sku}
                </button>
              ))}

              {lineas.length > 0 && (
                <div className={estilos.lineas}>
                  {lineas.map((linea) => (
                    <div className={estilos.linea} key={linea.presentacion}>
                      <div>
                        <strong>{linea.presentacion_nombre}</strong>
                        <div>{linea.presentacion_formato} · {linea.presentacion_sku}</div>
                      </div>
                      <label className={estilos.campo}>
                        <span>Cantidad</span>
                        <input
                          className={estilos.entrada}
                          type="number"
                          min="0.001"
                          step="0.001"
                          value={linea.cantidad}
                          onChange={(evento) => cambiarLinea(linea.presentacion, 'cantidad', evento.target.value)}
                        />
                      </label>
                      <label className={estilos.campo}>
                        <span>Costo USD</span>
                        <input
                          className={estilos.entrada}
                          type="number"
                          min="0"
                          step="0.0001"
                          value={linea.costo_unitario}
                          onChange={(evento) => cambiarLinea(linea.presentacion, 'costo_unitario', evento.target.value)}
                        />
                      </label>
                      <button type="button" className={estilos.boton} onClick={() => quitarLinea(linea.presentacion)}>×</button>
                    </div>
                  ))}
                </div>
              )}

              <strong>Total: $ {moneda(totalCompra)}</strong>
              <button
                type="button"
                className={estilos.botonPrimario}
                onClick={confirmarNuevaCompra}
                disabled={procesando}
              >Crear compra en borrador</button>
            </div>
          </aside>
        </div>
      )}

      {vista === 'proveedores' && (
        <div className={estilos.grid}>
          <section className={estilos.panel}>
            <h3>Proveedores</h3>
            <div className={estilos.tablaContenedor}>
              <table className={estilos.tabla}>
                <thead>
                  <tr><th>Nombre</th><th>RIF</th><th>Contacto</th><th>Estado</th><th>Acciones</th></tr>
                </thead>
                <tbody>
                  {proveedores.map((registro) => (
                    <tr key={registro.id}>
                      <td>{registro.nombre}</td>
                      <td>{registro.rif}</td>
                      <td>{registro.contacto_nombre || '—'}</td>
                      <td>
                        <span className={registro.activo ? estilos.badgeActivo : estilos.badgeInactivo}>
                          {registro.activo ? 'Activo' : 'Inactivo'}
                        </span>
                      </td>
                      <td>
                        <div className={estilos.acciones}>
                          <button type="button" className={estilos.boton} onClick={() => editarProveedor(registro)}>Editar</button>
                          <button
                            type="button"
                            className={estilos.boton}
                            onClick={() => alternarProveedor(registro)}
                            disabled={procesando}
                          >{registro.activo ? 'Desactivar' : 'Reactivar'}</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <aside className={estilos.panel}>
            <h3>{proveedorEditar ? 'Editar proveedor' : 'Nuevo proveedor'}</h3>
            <form className={estilos.formulario} onSubmit={guardarProveedor}>
              {[
                ['nombre', 'Nombre', 'text'],
                ['rif', 'RIF', 'text'],
                ['contacto_nombre', 'Contacto', 'text'],
                ['telefono', 'Teléfono', 'text'],
                ['email', 'Correo', 'email'],
              ].map(([campo, etiqueta, tipo]) => (
                <label className={estilos.campo} key={campo}>
                  <span>{etiqueta}</span>
                  <input
                    className={estilos.entrada}
                    type={tipo}
                    value={proveedorFormulario[campo]}
                    onChange={(evento) => setProveedorFormulario((actual) => ({
                      ...actual,
                      [campo]: evento.target.value,
                    }))}
                    required={campo === 'nombre' || campo === 'rif'}
                  />
                </label>
              ))}

              <label className={estilos.campo}>
                <span>Condiciones de pago</span>
                <textarea
                  className={estilos.textarea}
                  value={proveedorFormulario.condiciones_pago}
                  onChange={(evento) => setProveedorFormulario((actual) => ({
                    ...actual,
                    condiciones_pago: evento.target.value,
                  }))}
                />
              </label>

              <button type="submit" className={estilos.botonPrimario} disabled={procesando}>
                {procesando ? 'Guardando…' : proveedorEditar ? 'Guardar cambios' : 'Crear proveedor'}
              </button>
              {proveedorEditar && (
                <button
                  type="button"
                  className={estilos.boton}
                  onClick={() => {
                    setProveedorEditar(null)
                    setProveedorFormulario(proveedorInicial)
                  }}
                >Cancelar edición</button>
              )}
            </form>
          </aside>
        </div>
      )}
    </section>
  )
}

export default Compras
