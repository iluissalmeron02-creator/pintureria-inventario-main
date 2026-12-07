export function formatearDecimal(valor, decimales = 2) {
  if (valor === null || valor === undefined || valor === '') {
    return '—'
  }

  const numero = Number(valor)
  if (Number.isNaN(numero)) {
    return String(valor)
  }

  return numero.toLocaleString('es-VE', {
    minimumFractionDigits: decimales,
    maximumFractionDigits: decimales,
  })
}

function fechaValida(valor) {
  if (valor instanceof Date) {
    return Number.isNaN(valor.getTime()) ? null : valor
  }
  if (typeof valor !== 'string' || !valor) {
    return null
  }
  const fecha = /^\d{4}-\d{2}-\d{2}$/.test(valor)
    ? new Date(`${valor}T12:00:00-04:00`)
    : new Date(valor)
  return Number.isNaN(fecha.getTime()) ? null : fecha
}

export function formatearFecha(valor) {
  const fecha = fechaValida(valor)
  if (!fecha) {
    return '—'
  }
  return new Intl.DateTimeFormat('es-VE', {
    timeZone: 'America/Caracas',
    dateStyle: 'medium',
  }).format(fecha)
}

export function formatearFechaHora(valor) {
  const fecha = fechaValida(valor)
  if (!fecha) {
    return '—'
  }
  return new Intl.DateTimeFormat('es-VE', {
    timeZone: 'America/Caracas',
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(fecha)
}
