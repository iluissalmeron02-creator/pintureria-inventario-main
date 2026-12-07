import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'

import FormularioAjuste from '../../components/inventario/FormularioAjuste.jsx'
import ListadoAjustes from '../../components/inventario/ListadoAjustes.jsx'
import Modal from '../../components/catalogo/Modal.jsx'

function Ajustes() {
  const [parametros, setParametros] = useSearchParams()
  const presentacionInicial = parametros.get('presentacion') ?? ''
  const [modalAbierto, setModalAbierto] = useState(Boolean(presentacionInicial))
  const [version, setVersion] = useState(0)

  function cerrarModal() {
    setModalAbierto(false)
    if (presentacionInicial) {
      setParametros({}, { replace: true })
    }
  }

  return (
    <section>
      <h2>Ajustes y mermas</h2>
      <p>Registra correcciones de inventario con motivo obligatorio.</p>
      <ListadoAjustes key={version} onNuevoAjuste={() => setModalAbierto(true)} />

      <Modal abierto={modalAbierto} titulo="Nuevo ajuste de inventario" onCerrar={cerrarModal}>
        <FormularioAjuste
          key={`${presentacionInicial}-${version}`}
          presentacionInicial={presentacionInicial}
          onCancelar={cerrarModal}
          onGuardado={() => {
            cerrarModal()
            setVersion((actual) => actual + 1)
          }}
        />
      </Modal>
    </section>
  )
}

export default Ajustes
