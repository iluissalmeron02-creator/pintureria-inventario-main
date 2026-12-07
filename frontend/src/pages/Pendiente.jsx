import estilos from './Pendiente.module.css'

function Pendiente({ titulo, descripcion }) {
  return (
    <section className={estilos.pagina}>
      <span className={estilos.etiqueta}>Próximamente</span>
      <h1 className={estilos.titulo}>{titulo}</h1>
      <p className={estilos.descripcion}>{descripcion}</p>
      <p className={estilos.nota}>
        La autenticación y la navegación por roles ya están activas. Este módulo se conectará al API
        en una fase posterior.
      </p>
    </section>
  )
}

export default Pendiente
