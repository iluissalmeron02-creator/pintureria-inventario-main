import { useId, useState } from 'react'

import { actualizarCatalogo, crearCatalogo } from '../../api/catalogo.js'
import { listaDeErrores } from '../../utils/errores.js'
import SelectorCatalogo from './SelectorCatalogo.jsx'
import estilos from './catalogo.module.css'

function valorInicial(campo, registro) {
  const valor = registro?.[campo.name]
  if (valor !== null && valor !== undefined) {
    return String(valor)
  }
  if (campo.valorPorDefecto !== undefined) {
    return String(campo.valorPorDefecto)
  }
  return ''
}

function valoresIniciales(campos, registro) {
  return Object.fromEntries(campos.map((campo) => [campo.name, valorInicial(campo, registro)]))
}

function construirPayload(campos, valores) {
  const datos = {}

  for (const campo of campos) {
    const valor = valores[campo.name]

    if (campo.tipo === 'selector') {
      datos[campo.name] =
        valor === '' || valor === null ? (campo.requerido ? '' : null) : Number(valor)
      continue
    }

    if (campo.tipo === 'number') {
      datos[campo.name] = valor === '' ? undefined : valor
      continue
    }

    datos[campo.name] = valor.trim()
  }

  return datos
}

function normalizar(campo, valor) {
  if (valor === null || valor === undefined || valor === '') {
    return null
  }
  if (campo.tipo === 'number' || campo.tipo === 'selector') {
    return String(Number(valor))
  }
  return String(valor).trim()
}

function calcularCambios(campos, valores, registro) {
  const iniciales = construirPayload(campos, valoresIniciales(campos, registro))
  const actuales = construirPayload(campos, valores)
  const cambios = {}

  for (const campo of campos) {
    if (normalizar(campo, actuales[campo.name]) !== normalizar(campo, iniciales[campo.name])) {
      cambios[campo.name] = actuales[campo.name]
    }
  }

  return cambios
}

function FormularioCatalogo({ recurso, campos, registro, onGuardado, onCancelar }) {
  const idBase = useId()
  const [valores, setValores] = useState(() => valoresIniciales(campos, registro))
  const [error, setError] = useState(null)
  const [guardando, setGuardando] = useState(false)

  function actualizar(campo, valor) {
    setValores((previos) => ({ ...previos, [campo]: valor }))
  }

  async function manejarEnvio(evento) {
    evento.preventDefault()
    setError(null)

    const seleccionesFaltantes = campos
      .filter(
        (campo) =>
          campo.requerido &&
          campo.tipo === 'selector' &&
          (valores[campo.name] === '' || valores[campo.name] === null),
      )
      .map((campo) => campo.label)

    if (seleccionesFaltantes.length > 0) {
      setError(`Selecciona: ${seleccionesFaltantes.join(', ')}.`)
      return
    }

    setGuardando(true)
    try {
      if (registro) {
        const cambios = calcularCambios(campos, valores, registro)
        if (Object.keys(cambios).length > 0) {
          await actualizarCatalogo(recurso, registro.id, cambios)
        }
      } else {
        await crearCatalogo(recurso, construirPayload(campos, valores))
      }
      onGuardado()
    } catch (fallo) {
      setError(fallo)
    } finally {
      setGuardando(false)
    }
  }

  return (
    <form className={estilos.formulario} onSubmit={manejarEnvio}>
      {campos.map((campo) => {
        const idCampo = `${idBase}-${campo.name}`
        const valor = valores[campo.name]

        if (campo.tipo === 'selector') {
          const valorRegistro = registro?.[campo.name]
          return (
            <SelectorCatalogo
              key={campo.name}
              id={idCampo}
              etiqueta={campo.label}
              recurso={campo.recurso}
              value={valor}
              onChange={(nuevoValor) => actualizar(campo.name, nuevoValor ?? '')}
              requerido={campo.requerido}
              permitirVacio={campo.permitirVacio}
              etiquetaInicial={registro?.[campo.campoEtiqueta] ?? ''}
              valorInicial={
                valorRegistro === null || valorRegistro === undefined ? '' : String(valorRegistro)
              }
              placeholder={campo.placeholder}
            />
          )
        }

        return (
          <div key={campo.name} className={estilos.campo}>
            <label className={estilos.etiquetaCampo} htmlFor={idCampo}>
              {campo.label}
              {campo.requerido && <span aria-hidden="true"> *</span>}
            </label>
            <input
              id={idCampo}
              className={estilos.entrada}
              type={campo.tipo === 'number' ? 'number' : 'text'}
              value={valor}
              onChange={(evento) => actualizar(campo.name, evento.target.value)}
              required={campo.requerido}
              maxLength={campo.maxLength}
              min={campo.min}
              step={campo.step}
              placeholder={campo.placeholder}
            />
            {campo.ayuda && <p className={estilos.ayudaCampo}>{campo.ayuda}</p>}
          </div>
        )
      })}

      {error && (
        <div className={estilos.errorFormulario} role="alert">
          {listaDeErrores(error).map((mensaje) => (
            <p key={mensaje}>{mensaje}</p>
          ))}
        </div>
      )}

      <footer className={estilos.accionesFormulario}>
        <button
          type="button"
          className={estilos.botonSecundario}
          onClick={onCancelar}
          disabled={guardando}
        >
          Cancelar
        </button>
        <button type="submit" className={estilos.botonPrimario} disabled={guardando}>
          {guardando ? 'Guardando…' : registro ? 'Guardar cambios' : 'Crear'}
        </button>
      </footer>
    </form>
  )
}

export default FormularioCatalogo
