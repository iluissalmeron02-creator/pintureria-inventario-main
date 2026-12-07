import { Link } from 'react-router-dom'
import estilos from './NoEncontrado.module.css'

function NoEncontrado() {
  return (
    <main className={estilos.pagina}>
      <p className={estilos.codigo}>404</p>
      <h1 className={estilos.titulo}>Página no encontrada</h1>
      <p className={estilos.detalle}>La ruta que buscas no existe en ColorMax Gestión Web.</p>
      <Link to="/">Volver al panel</Link>
    </main>
  )
}

export default NoEncontrado
