# ColorMax Gestión Web — Frontend

Interfaz web en React 18 + Vite para el MVP de Pinturería ColorMax C.A.

## Comandos

```bash
npm install
npm run dev        # http://localhost:5173
npm test           # Vitest una sola vez
npm run test:watch # Vitest en modo interactivo
npm run lint
npm run format
npm run build
```

En desarrollo, Vite hace proxy de `/api` hacia `http://localhost:8000`, por lo que no hace falta
configurar CORS. La URL del API se puede cambiar con `VITE_API_URL` (ver `.env.example`). El
cliente HTTP centralizado vive en `src/api/client.js` y adjunta el token, refresca la sesión y
reintenta las peticiones ante un `401`.

## Autenticación

- `src/auth/AuthProvider.jsx` restaura la sesión con `/api/auth/me/` y, al cerrar sesión, intenta
  revocar el refresh token en `/api/auth/logout/` sin bloquear el cierre local.
- `src/auth/guards.jsx` contiene `RutaProtegida` y `RutaPorRol`.
- Los tokens se guardan en `localStorage`. Es una limitación conocida del MVP; la mejora futura
  es usar cookies `httpOnly`. Ver `docs/api-fase-1.md`.

## Estructura

- `src/api/`: llamadas HTTP centralizadas y manejo de tokens.
- `src/auth/`: contexto de sesión y guardas de rutas.
- `src/pages/`: pantallas de la aplicación.
- `src/components/`: componentes reutilizables.
- `src/hooks/`: hooks personalizados.
- `src/utils/`: utilidades de roles, errores y formatos.
- `src/test/`: configuración de Vitest.

Los estilos usan **CSS Modules** (`*.module.css`).
