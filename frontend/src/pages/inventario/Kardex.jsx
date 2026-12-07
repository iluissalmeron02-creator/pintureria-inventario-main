import ListadoMovimientos from '../../components/inventario/ListadoMovimientos.jsx'

function Kardex() {
  return (
    <section>
      <h2>Kardex</h2>
      <p>Consulta cronológica e inmutable de los movimientos de inventario.</p>
      <ListadoMovimientos />
    </section>
  )
}

export default Kardex
