# AGENTS.md

## Estado actual
- Fase 1 implementada: API base (`/api/`), autenticación JWT y frontend con login y navegación por roles.
- Fase 2A implementada: API REST de catálogo y pantallas de catálogo.
- Fase 2B implementada: API de inventario/Kardex, ajustes, alertas con filtro `bajo_stock` y pantallas de inventario.
- Quedan pendientes: las demás fases del MVP y la Fase 2 de requisitos (`docs/requisitos.md` §4).
- `docs/requisitos.md` es la fuente de verdad. Léela antes de implementar; si este archivo la contradice, avisa y prioriza los requisitos.
- Django, pytest, Ruff, npm y el frontend ya están configurados y con suite ejecutable. Verifica antes de dar comandos por válidos.

## Alcance
- Implementa solo el MVP: `docs/requisitos.md` §3.1–3.4.
- No implementes la Fase 2 (§4) ni lo fuera de alcance (§5) sin pedido explícito.
- Errores fáciles de cometer:
  - Las ventas del MVP son a consumidor final: **no existen clientes registrados** (son Fase 2).
  - No hay sucursales, pagos mixtos, POS offline, comprobantes PDF ni facturación fiscal.
  - El comprobante del MVP es una nota de entrega imprimible desde el navegador.
  - Aun así, cada venta debe llevar UUID para la futura sincronización offline.

## Stack
- Backend: Python 3.13, Django 5.x, DRF, JWT con `djangorestframework-simplejwt`, PostgreSQL (SQLite solo para pruebas rápidas locales).
- Frontend: React 18 + Vite, React Router, Axios, npm.
- Tests/lint: pytest + pytest-django y Ruff; ESLint + Prettier.
- No agregues dependencias nuevas sin avisar y justificar.

## Estructura prevista
- Apps Django:
  - `catalogo`: categorías, marcas, unidades, colores, acabados, productos y presentaciones.
  - `inventario`: movimientos de Kardex y stock.
  - `compras`: proveedores, compras y detalle.
  - `ventas`: ventas y detalle (sin clientes en el MVP).
  - `usuarios`: usuarios, roles y autenticación.
- Frontend: llamadas HTTP centralizadas en `src/api/`; `pages`, `components`, `hooks` y `utils`.
- Catálogo en el frontend: páginas en `src/pages/catalogo/`, componentes compartidos en `src/components/catalogo/` y API en `src/api/catalogo.js`. Los selectores de formulario piden solo `activo=true` y usan búsqueda remota con paginación.

## Convenciones
- Dominio en español sin tildes ni eñes (`Producto`, `stock_minimo`, `/api/productos/`); términos técnicos en inglés (`serializer`, `queryset`).
- Textos de interfaz y mensajes al usuario en español con tildes.
- Una sola opción de estilos en el frontend (CSS Modules o Tailwind), sin mezclar; aún no está decidida.
- Lógica de negocio en servicios o métodos del modelo, no en las vistas. Usar `ModelSerializer`, `ViewSet` y `DefaultRouter`.
- Operaciones que afectan stock dentro de `transaction.atomic()`.
- No agregues `fetch`/`axios` sueltos en componentes.
- `error.detalles` es opcional y todos sus valores son listas de mensajes, también en errores de negocio con valores sueltos. Normalizado en `config/exceptions.py` (`_detalles_como_listas`).

## Convenciones de la Fase 2B (inventario/Kardex)
- El Kardex y los ajustes se consideran inmutables y de solo lectura; el único endpoint que escribe es `POST /api/inventario/ajustes/`.
- Los movimientos de inventario se crean solo desde los services; las vistas no escriben saldos directamente.
- Las existencias se consultan en `/api/presentaciones/` con el filtro `bajo_stock`.
- El último saldo del Kardex se desempata por `-id`.
- El Vendedor no accede a Kardex ni a ajustes; solo consultas de existencias y alertas.

## Reglas de datos
- Esquema en 3FN: marcas, categorías, unidades, colores y acabados son tablas, no texto repetido.
- SKU, código de barras, precio, costo promedio y stock mínimo pertenecen a la **presentación**, no al producto.
- Compras y ventas con estructura cabecera/detalle; al menos un renglón y cantidades mayores a cero.
- El stock se deriva de los movimientos de inventario. El Kardex es **inmutable**: no se edita ni se elimina; los errores se corrigen con un ajuste o con la anulación de la venta.
- No permitir stock negativo.
- El costo promedio ponderado se recalcula **solo al confirmar compras**; ventas, ajustes y anulaciones no lo modifican.
- Moneda base USD. Sin tasa de cambio registrada para el día no se pueden registrar ventas; guardar en la venta la tasa usada.
- Cada venta registra un solo método de pago.
- Operaciones de stock: atómicas y con bloqueo de fila (`select_for_update`).
- Todo registro de negocio mutable conserva `creado_en` (o `date_joined` en `Usuario`), `actualizado_en`, `creado_por` y `actualizado_por`; el Kardex solo conserva `creado_en` y `creado_por` por ser inmutable.
- Productos, presentaciones y proveedores con historial no se eliminan: se desactivan. Preferir `on_delete=PROTECT`.
- El catálogo no implementa `DELETE`: responde `405` con código `metodo_no_permitido`. Para desactivar o reactivar se usa `PATCH` con `{"activo": false}` o `{"activo": true}`.
- La anulación de una venta genera movimientos inversos y deja la venta en estado "anulada"; no borra nada.
- El costo promedio (`costo_promedio`) solo lo reciben y muestran Administrador y Almacenista. Vendedor y usuarios sin rol no ven la columna ni el campo en la API.
- La búsqueda del catálogo usa `icontains` y aún no normaliza tildes ni eñes. Hasta que se agregue `unaccent`, buscar sin tildes puede no encontrar textos con tilde.

## Roles (permisos en el backend DRF, no solo en la UI)
| Rol | Puede |
|---|---|
| Administrador | Todo: usuarios/roles, tasa de cambio diaria, descuentos sin límite, anulación de ventas, ajustes y reportes. |
| Vendedor | Consultar catálogo y stock, registrar ventas, aplicar descuentos hasta el límite (5 % inicial) e imprimir comprobantes. No ve costos ni anula ventas. |
| Almacenista | Registrar compras y recepción, gestionar catálogo de productos/presentaciones, y registrar ajustes y mermas con motivo obligatorio. |

## Migraciones y datos
- Nunca modifiques una migración ya aplicada; crea una nueva.
- Revisa el SQL con `python manage.py sqlmigrate <app> <migracion>` antes de aplicar.
- Datos de ejemplo en fixtures o en `python manage.py cargar_datos_demo`, nunca en migraciones.
- Secretos solo por variables de entorno; mantén `.env.example` sin valores reales.
- Variables usadas por settings: `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`.

## Comandos (cuando exista scaffolding)
### Backend (desde `backend/`)
```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python manage.py makemigrations
python manage.py migrate
python manage.py runserver          # http://localhost:8000

pytest
ruff check . && ruff format .
```

### Frontend (desde `frontend/`)
```bash
npm install
npm run dev                         # http://localhost:5173
npm run lint
npm run build
```

## Flujo de trabajo
1. Para tareas grandes, propón un plan y espera confirmación.
2. Trabaja en cambios pequeños: una app, funcionalidad o componente a la vez.
3. Cada modelo o endpoint nuevo debe traer o actualizar sus tests.
4. Antes de terminar, ejecuta linter y tests; no des una tarea por completada si fallan.
5. Si los requisitos son ambiguos, pregunta en lugar de suponer.
6. No hagas commit ni push por tu cuenta salvo que se pida.
7. Nunca borres datos, tablas ni migraciones sin confirmación explícita.
8. Al terminar, resume qué archivos cambiaste y por qué.
