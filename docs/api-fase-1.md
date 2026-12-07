# API Fase 1: autenticación y base de permisos

Esta fase abre la API del MVP y conecta el frontend con autenticación JWT y navegación por roles.
Los módulos de catálogo, inventario, compras, ventas, usuarios y configuración quedan para las
siguientes fases.

## Endpoints

| Método | Ruta | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/salud/` | Público | Comprobación de disponibilidad. |
| `POST` | `/api/auth/token/` | Público | Login con `username` y `password`. Devuelve `access` y `refresh`. |
| `POST` | `/api/auth/token/refresh/` | Público | Renueva el access token. Rota el refresh token. |
| `GET` | `/api/auth/me/` | Autenticado | Datos del usuario y sus roles. |
| `POST` | `/api/auth/logout/` | Autenticado | Invalida el refresh token recibido. Responde `204`. |

Respuesta de `/api/auth/me/`:

```json
{
  "id": 7,
  "username": "ana",
  "nombre": "Ana Pérez",
  "email": "ana@colormax.test",
  "is_active": true,
  "is_superuser": false,
  "roles": ["Vendedor"]
}
```

## Formato de errores

Todos los errores de la API usan la misma estructura:

```json
{
  "error": {
    "codigo": "validacion",
    "mensaje": "Los datos enviados no son válidos.",
    "detalles": {
      "cantidad": ["La cantidad debe ser mayor que cero."]
    }
  }
}
```

`detalles` es opcional. Cuando está presente, cada valor es una lista de mensajes (nunca un texto
suelto) y los objetos anidados siguen la misma regla. El frontend debe usar `codigo` para decisiones
estables y `mensaje` para mostrar al usuario.

| Código | HTTP | Uso |
| :--- | :--- | :--- |
| `no_autenticado` | 401 | Falta el token o no se envió. |
| `credenciales_invalidas` | 401 | Login con usuario o contraseña incorrectos. |
| `token_invalido` | 401 | Access o refresh inválido, expirado o en lista negra. |
| `sin_permiso` | 403 | El rol del usuario no permite la operación. |
| `validacion` | 400 | Datos inválidos o regla de negocio incumplida. |
| `no_encontrado` | 404 | El recurso no existe. |
| `metodo_no_permitido` | 405 | Método HTTP no admitido. |
| `datos_invalidos` | 400 | Cuerpo de la solicitud mal formado. |
| `tipo_contenido_no_soportado` | 415 | `Content-Type` no admitido. |
| `demasiadas_solicitudes` | 429 | Límite de peticiones excedido. |
| `error_interno` | 500 | Error no controlado; no se exponen detalles internos. |

Los errores de negocio nuevos pueden usar `comun.errors.ErrorNegocio` con un `codigo` propio,
por ejemplo `stock_insuficiente` o `descuento_excedido`.

## Tokens y sesión

- El access token dura **20 minutos**.
- El refresh token dura **1 día** y **rota** en cada renovación.
- El refresh anterior queda en la lista negra (`rest_framework_simplejwt.token_blacklist`).
- El frontend guarda ambos tokens en `localStorage` y renueva de forma automática ante un `401`.
- Las peticiones concurrentes comparten una sola renovación para no generar tormentas de refresh.

## Cierre de sesión

`POST /api/auth/logout/` requiere un access token válido y recibe el refresh token en el cuerpo:

```json
{
  "refresh": "eyJhbGciOiJIUzI1NiIs..."
}
```

- El refresh se agrega a la lista negra; ya no puede usarse en `/api/auth/token/refresh/`.
- Es idempotente: si el token es inválido, expiró, ya fue revocado o no se envía, responde `204`.
- El frontend llama al endpoint en segundo plano y limpia los tokens locales siempre, incluso si la
  llamada falla o el backend no responde.
- La revocación en el servidor requiere que el access token siga vigente. Si ya expiró, el cierre
  local se completa igualmente y el refresh debe considerarse no confiable desde el cliente.

### Limitación conocida

Guardar tokens en `localStorage` los expone ante un XSS. Es una decisión aceptada para el MVP.
La mejora futura es mover la sesión a cookies `httpOnly`, `Secure` y `SameSite`, con el backend
emitiendo y rotando las cookies; el frontend dejaría de leer los tokens.

## Roles y permisos

Los permisos se validan en el backend con clases DRF reutilizables en `usuarios/permissions.py`:

- `EsAdministrador`
- `EsAdministradorOAlmacenista`
- `PuedeVender`

Reglas aplicadas en esta fase:

- El **Vendedor** no verá costos, Kardex ni reportes; solo catálogo/stock y sus ventas.
- El **Almacenista** no registra ventas.
- El **Administrador** y los superusuarios acceden a todo.

El frontend oculta navegación no permitida, pero la autoridad final es el backend.

## Integración del frontend

- En desarrollo, Vite hace proxy de `/api` hacia `http://localhost:8000`.
- `VITE_API_URL` permite apuntar a otro origen (ver `frontend/.env.example`).
- CORS se configura en el backend con `CORS_ALLOWED_ORIGINS`.

## Verificación

Backend (desde `backend/`):

```bash
pytest
ruff check . && ruff format --check .
python manage.py check
python manage.py makemigrations --check --dry-run
```

Frontend (desde `frontend/`):

```bash
npm test
npm run lint
npm run format:check
npm run build
```

Las pruebas del frontend cubren el interceptor de refresh y `AuthProvider`. Las pruebas de
cálculos del carrito se agregarán cuando exista el POS.
