import ListadoCatalogo from '../../components/catalogo/ListadoCatalogo.jsx'
import { useAuth } from '../../auth/contexto.js'
import { puedeEditarCatalogo } from '../../utils/roles.js'
import { RECURSOS_SIMPLES } from './recursos.js'

function CatalogoSimple({ recurso }) {
  const config = RECURSOS_SIMPLES[recurso]
  const { usuario } = useAuth()
  const puedeEditar = puedeEditarCatalogo(usuario)

  if (!config) {
    return null
  }

  return (
    <ListadoCatalogo
      recurso={recurso}
      titulo={config.titulo}
      singular={config.singular}
      descripcion={config.descripcion}
      textoNuevo={config.textoNuevo}
      placeholderBusqueda={config.placeholderBusqueda}
      columnas={config.columnas}
      campos={config.campos}
      puedeEditar={puedeEditar}
    />
  )
}

export default CatalogoSimple
