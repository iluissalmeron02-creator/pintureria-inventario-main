# API Fase 2B: inventario y Kardex

Esta fase incorpora la consulta de existencias, el Kardex de solo lectura y el registro e historial
de ajustes. Las compras, ventas y anulaciones siguen generando movimientos desde sus servicios.

## Endpoints

| Método | Ruta | Acceso |
| :--- | :--- | :--- |
| `GET` | `/api/presentaciones/` | Administrador, Almacenista, Vendedor |
| `GET` | `/api/presentaciones/{id}/` | Administrador, Almacenista, Vendedor |
| `GET` | `/api/inventario/movimientos/` | Administrador, Almacenista |
| `GET` | `/api/inventario/movimientos/{id}/` | Administrador, Almacenista |
| `GET` | `/api/inventario/ajustes/` | Administrador, Almacenista |
| `GET` | `/api/inventario/ajustes/{id}/` | Administrador, Almacenista |
| `POST` | `/api/inventario/ajustes/` | Administrador, Almacenista |

No existe una ruta separada de existencias ni se permiten escrituras al Kardex. Movimientos y
ajustes no admiten `PUT`, `PATCH` ni `DELETE` y responden `405 metodo_no_permitido`; presentaciones
conserva los métodos de escritura definidos para el catálogo. El endpoint de presentaciones admite
`bajo_stock=true|false`; el filtro verdadero solo devuelve presentaciones activas cuya existencia
sea menor o igual al stock mínimo. Las alertas del panel usan ese filtro.

## Filtros

- Presentaciones: `buscar`, `categoria`, `marca`, `producto`, `activo` y `bajo_stock`.
- Movimientos: `buscar`, `presentacion`, `producto`, `tipo`, `fecha_desde` y `fecha_hasta`.
- Ajustes: `buscar`, `presentacion`, `producto`, `tipo`, `fecha_desde` y `fecha_hasta`.
- Las búsquedas usan `icontains`; no normalizan tildes. Las fechas son inclusivas y se interpretan
  en `America/Caracas`. El rango invertido y los filtros inválidos responden `400 validacion`.
- Los listados usan `PageNumberPagination`, con 50 registros por página.

El orden de inventario se desempata por id: existencias por producto, formato e id; movimientos y
ajustes en orden descendente de id. El saldo actual se obtiene del movimiento con mayor id.

## Seguridad y trazabilidad

El Vendedor puede consultar existencias y alertas, pero no el Kardex ni los ajustes. El costo
promedio solo se incluye en las respuestas para Administrador y Almacenista. Los ajustes llaman al
servicio transaccional `registrar_ajuste`; no crean movimientos desde la API. Ajustes y movimientos
son inmutables y las correcciones se registran mediante un nuevo movimiento de signo contrario.

Los errores conservan el formato común de la API y los valores de `detalles` son listas de mensajes.
