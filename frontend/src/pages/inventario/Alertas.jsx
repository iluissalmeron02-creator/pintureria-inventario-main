import ListadoExistencias from '../../components/inventario/ListadoExistencias.jsx'

function Alertas() {
  return (
    <section>
      <h2>Alertas de stock mínimo</h2>
      <p>Presentaciones activas cuya existencia alcanzó o está por debajo del mínimo.</p>
      <ListadoExistencias soloBajoStock />
    </section>
  )
}

export default Alertas
