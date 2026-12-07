import estilos from './Cargando.module.css'

function Cargando({ mensaje = 'Cargando…' }) {
  return (
    <div className={estilos.pantalla} role="status" aria-live="polite">
      <span className={estilos.indicador} aria-hidden="true" />
      <span>{mensaje}</span>
    </div>
  )
}

export default Cargando
