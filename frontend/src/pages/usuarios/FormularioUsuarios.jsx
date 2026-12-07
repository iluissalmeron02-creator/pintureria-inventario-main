import { useEffect, useId, useState } from 'react'

import { actualizarUsuario, crearUsuario, listarRolesUsuario } from '../../api/usuarios.js'
import estilos from '../../components/catalogo/catalogo.module.css'
import { listaDeErrores } from '../../utils/errores.js'

function FormularioUsuarios({ usuario, onGuardado, onCancelar }) {
  const idBase = useId()
  const [rolesDisponibles, setRolesDisponibles] = useState([])
  const [valores, setValores] = useState(() => ({
    username: usuario?.username ?? '',
    first_name: usuario?.first_name ?? '',
    last_name: usuario?.last_name ?? '',
    email: usuario?.email ?? '',
    password: '',
    rol: usuario?.roles?.[0] ?? '',
  }))
  const [error, setError] = useState(null)
  const [guardando, setGuardando] = useState(false)

  useEffect(() => {
    let activo = true
    listarRolesUsuario()
      .then((roles) => {
        if (activo) setRolesDisponibles(roles)
      })
      .catch((fallo) => {
        if (activo) setError(fallo)
      })
    return () => {
      activo = false
    }
  }, [])

  function actualizar(campo, valor) {
    setValores((anteriores) => ({ ...anteriores, [campo]: valor }))
  }

  async function manejarEnvio(evento) {
    evento.preventDefault()
    setError(null)

    if (!usuario && valores.password.length < 8) {
      setError('La contraseña debe tener al menos 8 caracteres.')
      return
    }

    if (!valores.rol) {
      setError('Selecciona un rol.')
      return
    }

    setGuardando(true)
    try {
      const datos = {
        username: valores.username.trim(),
        first_name: valores.first_name.trim(),
        last_name: valores.last_name.trim(),
        email: valores.email.trim(),
        roles: [valores.rol],
      }

      if (!usuario || valores.password) {
        datos.password = valores.password
      }

      if (usuario) {
        await actualizarUsuario(usuario.id, datos)
      } else {
        await crearUsuario(datos)
      }
      onGuardado()
    } catch (fallo) {
      setError(fallo)
    } finally {
      setGuardando(false)
    }
  }

  return (
    <form className={estilos.formulario} onSubmit={manejarEnvio}>
      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-username`}>Usuario *</label>
        <input
          id={`${idBase}-username`}
          className={estilos.entrada}
          value={valores.username}
          onChange={(evento) => actualizar('username', evento.target.value)}
          maxLength={150}
          required
          autoComplete="username"
        />
      </div>

      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-first-name`}>Nombre</label>
        <input
          id={`${idBase}-first-name`}
          className={estilos.entrada}
          value={valores.first_name}
          onChange={(evento) => actualizar('first_name', evento.target.value)}
          maxLength={150}
        />
      </div>

      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-last-name`}>Apellido</label>
        <input
          id={`${idBase}-last-name`}
          className={estilos.entrada}
          value={valores.last_name}
          onChange={(evento) => actualizar('last_name', evento.target.value)}
          maxLength={150}
        />
      </div>

      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-email`}>Correo electrónico</label>
        <input
          id={`${idBase}-email`}
          className={estilos.entrada}
          type="email"
          value={valores.email}
          onChange={(evento) => actualizar('email', evento.target.value)}
          maxLength={254}
          autoComplete="email"
        />
      </div>

      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-password`}>
          Contraseña {usuario ? '(dejar vacío para conservar)' : '*'}
        </label>
        <input
          id={`${idBase}-password`}
          className={estilos.entrada}
          type="password"
          value={valores.password}
          onChange={(evento) => actualizar('password', evento.target.value)}
          minLength={usuario ? 8 : 8}
          required={!usuario}
          autoComplete={usuario ? 'new-password' : 'new-password'}
        />
      </div>

      <div className={estilos.campo}>
        <label className={estilos.etiquetaCampo} htmlFor={`${idBase}-rol`}>Rol *</label>
        <select
          id={`${idBase}-rol`}
          className={estilos.entrada}
          value={valores.rol}
          onChange={(evento) => actualizar('rol', evento.target.value)}
          required
        >
          <option value="">Selecciona un rol</option>
          {rolesDisponibles.map((rol) => (
            <option key={rol.nombre} value={rol.nombre}>{rol.nombre}</option>
          ))}
        </select>
      </div>

      {error && (
        <div className={estilos.errorFormulario} role="alert">
          {listaDeErrores(error).map((mensaje) => <p key={mensaje}>{mensaje}</p>)}
        </div>
      )}

      <footer className={estilos.accionesFormulario}>
        <button type="button" className={estilos.botonSecundario} onClick={onCancelar} disabled={guardando}>
          Cancelar
        </button>
        <button type="submit" className={estilos.botonPrimario} disabled={guardando}>
          {guardando ? 'Guardando…' : usuario ? 'Guardar cambios' : 'Crear usuario'}
        </button>
      </footer>
    </form>
  )
}

export default FormularioUsuarios
