import { useState } from 'react'
import { Navigate, useLocation, useNavigate } from 'react-router-dom'

import { useAuth } from '../auth/contexto.js'
import Cargando from '../components/Cargando.jsx'
import { mensajeDeError } from '../utils/errores.js'
import estilos from './Login.module.css'

function Login() {
  const { usuario, cargando, login } = useAuth()
  const ubicacion = useLocation()
  const navigate = useNavigate()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState(null)
  const [enviando, setEnviando] = useState(false)

  const destino = ubicacion.state?.desde || '/'

  if (cargando) {
    return <Cargando mensaje="Restaurando sesión…" />
  }

  if (usuario) {
    return <Navigate to={destino} replace />
  }

  async function manejarEnvio(evento) {
    evento.preventDefault()
    setError(null)
    setEnviando(true)

    try {
      await login(username.trim(), password)
      navigate(destino, { replace: true })
    } catch (fallo) {
      setError(mensajeDeError(fallo, 'No se pudo iniciar sesión. Inténtalo de nuevo.'))
    } finally {
      setEnviando(false)
    }
  }

  return (
    <main className={estilos.pagina}>
      <section className={estilos.tarjeta}>
        <p className={estilos.marca}>ColorMax</p>
        <h1 className={estilos.titulo}>Iniciar sesión</h1>
        <p className={estilos.subtitulo}>Accede con el usuario y la contraseña asignados.</p>

        <form className={estilos.formulario} onSubmit={manejarEnvio}>
          <label className={estilos.campo}>
            <span>Usuario</span>
            <input
              name="username"
              autoComplete="username"
              value={username}
              onChange={(evento) => setUsername(evento.target.value)}
              required
              autoFocus
            />
          </label>
          <label className={estilos.campo}>
            <span>Contraseña</span>
            <input
              name="password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(evento) => setPassword(evento.target.value)}
              required
            />
          </label>

          {error ? (
            <p className={estilos.error} role="alert">
              {error}
            </p>
          ) : null}

          <button type="submit" className={estilos.boton} disabled={enviando}>
            {enviando ? 'Entrando…' : 'Entrar'}
          </button>
        </form>

        <p className={estilos.nota}>
          Si no tienes acceso, solicita al Administrador que cree tu usuario.
        </p>
      </section>
    </main>
  )
}

export default Login
