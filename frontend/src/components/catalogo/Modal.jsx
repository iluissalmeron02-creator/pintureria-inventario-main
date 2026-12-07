import { useEffect, useId } from 'react'

import estilos from './catalogo.module.css'

function Modal({ abierto, titulo, onCerrar, children }) {
  const idTitulo = useId()

  useEffect(() => {
    if (!abierto) {
      return undefined
    }

    function alPresionarTecla(evento) {
      if (evento.key === 'Escape') {
        onCerrar()
      }
    }

    document.addEventListener('keydown', alPresionarTecla)
    return () => document.removeEventListener('keydown', alPresionarTecla)
  }, [abierto, onCerrar])

  if (!abierto) {
    return null
  }

  return (
    <div
      className={estilos.modalFondo}
      onMouseDown={(evento) => {
        if (evento.target === evento.currentTarget) {
          onCerrar()
        }
      }}
    >
      <div className={estilos.modal} role="dialog" aria-modal="true" aria-labelledby={idTitulo}>
        <header className={estilos.modalCabecera}>
          <h2 id={idTitulo} className={estilos.modalTitulo}>
            {titulo}
          </h2>
          <button
            type="button"
            className={estilos.botonCerrar}
            onClick={onCerrar}
            aria-label="Cerrar"
          >
            ×
          </button>
        </header>
        {children}
      </div>
    </div>
  )
}

export default Modal
