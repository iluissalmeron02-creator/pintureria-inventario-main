const MENSAJE_POR_DEFECTO = 'Ocurrió un error. Inténtalo de nuevo.'

export function codigoDeError(error) {
  return error?.response?.data?.error?.codigo ?? null
}

export function mensajeDeError(error, porDefecto = MENSAJE_POR_DEFECTO) {
  const datos = error?.response?.data
  return datos?.error?.mensaje || datos?.detail || error?.message || porDefecto
}

export function detallesDeError(error) {
  return error?.response?.data?.error?.detalles ?? null
}

export function listaDeErrores(error) {
  if (typeof error === 'string') {
    return [error]
  }

  const detalles = detallesDeError(error)
  if (!detalles) {
    return [mensajeDeError(error)]
  }

  const mensajes = []

  function recorrer(valor, campo = null) {
    if (Array.isArray(valor)) {
      valor.forEach((contenido) => recorrer(contenido, campo))
      return
    }

    if (valor && typeof valor === 'object') {
      Object.entries(valor).forEach(([clave, contenido]) => recorrer(contenido, clave))
      return
    }

    if (valor === null || valor === undefined || !String(valor).trim()) {
      return
    }

    mensajes.push(campo && campo !== 'general' ? `${campo}: ${valor}` : String(valor))
  }

  recorrer(detalles)

  return mensajes.length > 0 ? mensajes : [mensajeDeError(error)]
}
