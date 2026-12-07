# Diagrama entidad-relación — MVP ColorMax

> Alcance: RF-01 a RF-18 de `docs/requisitos.md`. No incluye funcionalidades de Fase 2 ni de la sección "Fuera del alcance".
>
> `PK` = clave primaria, `FK` = clave foránea, `UK` = restricción única. Los nombres de dominio van en español sin tildes; los tipos corresponden a PostgreSQL.

## 1. Diagrama ER

```mermaid
erDiagram
    %% Roles: grupos de Django (auth_group / auth_user_groups). No existe entidad Rol.
    %% Auditoria comun en entidades mutables: creado_en, actualizado_en, creado_por_id, actualizado_por_id -> USUARIO.
    %% El Kardex es la excepcion: solo creado_en y creado_por_id.
    %% VENTA.tasa_cambio es un snapshot historico; no tiene FK a TASA_CAMBIO.

    USUARIO {
        bigint id PK
        varchar username UK
        varchar password
        varchar first_name
        varchar last_name
        varchar email
        boolean is_staff
        boolean is_active
        boolean is_superuser
        timestamptz last_login
        timestamptz date_joined
        timestamptz actualizado_en
        bigint creado_por_id FK
        bigint actualizado_por_id FK
    }

    GRUPO {
        int id PK
        varchar name UK
    }

    USUARIO_GRUPO {
        int id PK
        bigint user_id FK
        int group_id FK
    }

    CATEGORIA {
        bigint id PK
        varchar nombre UK
    }

    MARCA {
        bigint id PK
        varchar nombre UK
    }

    UNIDAD_MEDIDA {
        bigint id PK
        varchar nombre UK
        varchar abreviatura UK
    }

    COLOR {
        bigint id PK
        varchar nombre UK
    }

    ACABADO {
        bigint id PK
        varchar nombre UK
    }

    FORMATO_PRESENTACION {
        bigint id PK
        varchar nombre UK
        bigint unidad_medida_id FK
        numeric contenido "14,3; > 0"
    }

    PRODUCTO {
        bigint id PK
        varchar nombre
        bigint categoria_id FK
        bigint marca_id FK
        bigint color_id FK "opcional"
        bigint acabado_id FK "opcional"
        boolean activo
    }

    PRESENTACION {
        bigint id PK
        bigint producto_id FK
        bigint formato_presentacion_id FK
        varchar sku UK
        varchar codigo_barras UK "opcional"
        numeric precio_venta "12,2; >= 0"
        numeric costo_promedio "12,4; >= 0"
        numeric stock_minimo "14,3; >= 0"
        boolean activo
    }

    PROVEEDOR {
        bigint id PK
        varchar nombre
        varchar rif UK
        varchar contacto_nombre
        varchar telefono
        varchar email
        text condiciones_pago
        boolean activo
    }

    COMPRA {
        bigint id PK
        varchar numero_factura_proveedor
        date fecha_documento
        bigint proveedor_id FK
        timestamptz confirmada_en "null = borrador"
    }

    DETALLE_COMPRA {
        bigint id PK
        bigint compra_id FK
        bigint presentacion_id FK
        numeric cantidad "14,3; > 0"
        numeric costo_unitario "12,4; >= 0"
    }

    METODO_PAGO {
        bigint id PK
        varchar nombre UK
    }

    TASA_CAMBIO {
        bigint id PK
        date fecha UK
        numeric valor "18,6; > 0"
    }

    VENTA {
        bigint id PK
        bigint numero UK "correlativo"
        uuid uuid UK
        bigint metodo_pago_id FK
        numeric tasa_cambio "18,6; snapshot"
        numeric descuento_porcentaje "5,2; 0..100"
        timestamptz anulada_en
        text motivo_anulacion
        bigint anulada_por_id FK
    }

    DETALLE_VENTA {
        bigint id PK
        bigint venta_id FK
        bigint presentacion_id FK
        numeric cantidad "14,3; > 0"
        numeric precio_unitario "12,2; >= 0"
    }

    AJUSTE_INVENTARIO {
        bigint id PK
        bigint presentacion_id FK
        varchar tipo "ajuste_positivo|ajuste_negativo|merma"
        numeric cantidad "14,3; > 0"
        text motivo
    }

    MOVIMIENTO_INVENTARIO {
        bigint id PK
        bigint presentacion_id FK
        varchar tipo
        numeric cantidad "14,3; > 0"
        numeric saldo_anterior "14,3; >= 0"
        numeric saldo_resultante "14,3; >= 0"
        timestamptz creado_en
        bigint creado_por_id FK
        bigint detalle_compra_id FK
        bigint detalle_venta_id FK
        bigint ajuste_inventario_id FK
    }

    CONFIGURACION {
        smallint id PK "siempre 1"
        numeric descuento_maximo_vendedor "5,2; 0..100"
    }

    USUARIO ||--o{ USUARIO_GRUPO : "tiene"
    GRUPO ||--o{ USUARIO_GRUPO : "incluye"
    CATEGORIA ||--o{ PRODUCTO : "clasifica"
    MARCA ||--o{ PRODUCTO : "fabrica"
    COLOR |o--o{ PRODUCTO : "colorea"
    ACABADO |o--o{ PRODUCTO : "acabado"
    UNIDAD_MEDIDA ||--o{ FORMATO_PRESENTACION : "mide"
    FORMATO_PRESENTACION ||--o{ PRESENTACION : "formato"
    PRODUCTO ||--o{ PRESENTACION : "tiene"
    PROVEEDOR ||--o{ COMPRA : "suministra"
    COMPRA ||--o{ DETALLE_COMPRA : "detalla"
    PRESENTACION ||--o{ DETALLE_COMPRA : "comprada"
    METODO_PAGO ||--o{ VENTA : "paga"
    VENTA ||--o{ DETALLE_VENTA : "detalla"
    PRESENTACION ||--o{ DETALLE_VENTA : "vendida"
    PRESENTACION ||--o{ AJUSTE_INVENTARIO : "ajusta"
    PRESENTACION ||--o{ MOVIMIENTO_INVENTARIO : "kardex"
    DETALLE_COMPRA ||--o| MOVIMIENTO_INVENTARIO : "entrada"
    DETALLE_VENTA ||--o{ MOVIMIENTO_INVENTARIO : "salida/anulacion"
    AJUSTE_INVENTARIO ||--|| MOVIMIENTO_INVENTARIO : "genera"
    USUARIO ||--o{ COMPRA : "registra"
    USUARIO ||--o{ VENTA : "vende/anula"
    USUARIO ||--o{ AJUSTE_INVENTARIO : "registra"
    USUARIO ||--o{ TASA_CAMBIO : "registra"
    USUARIO ||--o{ MOVIMIENTO_INVENTARIO : "actor"
```

Los FKs de auditoría (`creado_por_id`, `actualizado_por_id`) apuntan a `Usuario`; se omiten del diagrama para no repetir una línea por entidad. `Configuracion` no tiene relaciones.

## 2. Convenciones

### 2.1 Tipos y llaves

- Los identificadores de negocio son `bigint` con identidad (`BigAutoField`), salvo `Configuracion.id` (`smallint`, singleton). Las tablas de Django (`auth_group`, `auth_user_groups`) conservan sus tipos originales: sus `id` son `integer` y `user_id` es `bigint` porque `Usuario` usa `BigAutoField`.
- Los montos y cantidades usan `numeric`, nunca `float`.
- Las fechas con hora usan `timestamptz`; las fechas de negocio usan `date`.
- Los borrados de datos con historial se evitan con `on_delete=PROTECT` y campos de desactivación.
- Los detalles (`DetalleCompra`, `DetalleVenta`) usan `CASCADE` desde su cabecera. En la práctica solo se eliminan documentos no confirmados; compras confirmadas, ventas y movimientos de Kardex no se eliminan.

### 2.2 Auditoría común

Las entidades mutables incluyen estos campos; no se repiten en cada tabla para mantenerla legible.

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `creado_en` | `timestamptz` | No | `DEFAULT now()` |
| `actualizado_en` | `timestamptz` | No | `DEFAULT now()` |
| `creado_por_id` | `bigint` | No | FK → `Usuario` (`PROTECT`) |
| `actualizado_por_id` | `bigint` | No | FK → `Usuario` (`PROTECT`) |

Excepciones:

- `Usuario`: `date_joined` cumple el papel de `creado_en`; sus FKs `creado_por_id` y `actualizado_por_id` son auto-referencias `PROTECT` y **nullable**, porque el primer usuario no tiene actor.
- `MovimientoInventario`: es inmutable. Solo tiene `creado_en` y `creado_por_id` (no nulo); no tiene campos de actualización.
- `Grupo` y `UsuarioGrupo`: son tablas de infraestructura de Django y no llevan auditoría propia.

### 2.3 Roles

`Usuario` es un modelo personalizado que extiende `AbstractUser` y se declara como `AUTH_USER_MODEL` desde la primera migración. Los roles son grupos de Django:

- `Administrador`
- `Vendedor`
- `Almacenista`

La pertenencia se resuelve con `auth_user_groups` (`UsuarioGrupo`). No existe la entidad `Rol`. Django administra además `auth_permission` y `auth_group_permissions`; los permisos de negocio se validan en el backend.

## 3. Entidades

### 3.1 Usuario y roles

#### Usuario

Modelo personalizado que extiende `AbstractUser`.

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `password` | `varchar(128)` | No | Hash de contraseña |
| `last_login` | `timestamptz` | Sí | Heredado de `AbstractUser` |
| `is_superuser` | `boolean` | No | `DEFAULT false` |
| `username` | `varchar(150)` | No | `UNIQUE` |
| `first_name` | `varchar(150)` | No | `DEFAULT ''` |
| `last_name` | `varchar(150)` | No | `DEFAULT ''` |
| `email` | `varchar(254)` | No | `DEFAULT ''`; índice |
| `is_staff` | `boolean` | No | `DEFAULT false` |
| `is_active` | `boolean` | No | `DEFAULT true`; desactiva usuarios |
| `date_joined` | `timestamptz` | No | `DEFAULT now()`; hace de `creado_en` |
| `actualizado_en` | `timestamptz` | No | `DEFAULT now()` |
| `creado_por_id` | `bigint` | Sí | FK → `Usuario` (`PROTECT`); nullable para el primer usuario |
| `actualizado_por_id` | `bigint` | Sí | FK → `Usuario` (`PROTECT`); nullable para el primer usuario |

Índices: `username` (único), `email`, `is_active`, `(is_active, is_staff)`.

#### Grupo

Tabla `auth_group` de Django.

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `integer` | No | PK |
| `name` | `varchar(150)` | No | `UNIQUE` |

Datos iniciales: `Administrador`, `Vendedor`, `Almacenista`.

#### UsuarioGrupo

Tabla intermedia `auth_user_groups` de Django.

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `integer` | No | PK |
| `user_id` | `bigint` | No | FK → `Usuario` (`CASCADE`) |
| `group_id` | `integer` | No | FK → `Grupo` (`CASCADE`) |

Restricción: `UNIQUE (user_id, group_id)`. Índices: `user_id`, `group_id`. Se conservan los nombres de columna reales de Django (`user_id`, `group_id`).

### 3.2 Catálogo base

#### Categoria

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(100)` | No | `UNIQUE` |

Incluye auditoría común. Índice único: `nombre`.

#### Marca

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(100)` | No | `UNIQUE` |

Incluye auditoría común. Índice único: `nombre`.

#### UnidadMedida

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(50)` | No | `UNIQUE` |
| `abreviatura` | `varchar(10)` | No | `UNIQUE` |

Incluye auditoría común. Índices únicos: `nombre`, `abreviatura`.

#### Color

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(50)` | No | `UNIQUE` |

Incluye auditoría común. Índice único: `nombre`.

#### Acabado

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(50)` | No | `UNIQUE` |

Incluye auditoría común. Índice único: `nombre`.

#### FormatoPresentacion

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(50)` | No | `UNIQUE` |
| `unidad_medida_id` | `bigint` | No | FK → `UnidadMedida` (`PROTECT`) |
| `contenido` | `numeric(14,3)` | No | `CHECK (contenido > 0)` |

Incluye auditoría común. Índices: `nombre` (único), `unidad_medida_id`.

`contenido` expresa la cantidad del formato en la unidad de medida (por ejemplo, `0.250` galón, `1.000` galón, `5.000` galón, `1.000` unidad). No se usa para conversiones automáticas en el MVP; la conversión de unidades es Fase 2.

#### Producto

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(150)` | No | Índice de búsqueda |
| `categoria_id` | `bigint` | No | FK → `Categoria` (`PROTECT`) |
| `marca_id` | `bigint` | No | FK → `Marca` (`PROTECT`) |
| `color_id` | `bigint` | Sí | FK → `Color` (`PROTECT`) |
| `acabado_id` | `bigint` | Sí | FK → `Acabado` (`PROTECT`) |
| `activo` | `boolean` | No | `DEFAULT true` |

Incluye auditoría común. Índices: `nombre`, `categoria_id`, `marca_id`, `color_id`, `acabado_id`, `activo`.

No se impone `UNIQUE` sobre el nombre porque dos productos del mismo nombre, marca y categoría pueden diferir por color o acabado; la validación de duplicados queda en la aplicación.

#### Presentacion

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `producto_id` | `bigint` | No | FK → `Producto` (`PROTECT`) |
| `formato_presentacion_id` | `bigint` | No | FK → `FormatoPresentacion` (`PROTECT`) |
| `sku` | `varchar(50)` | No | `UNIQUE` |
| `codigo_barras` | `varchar(64)` | Sí | `UNIQUE` |
| `precio_venta` | `numeric(12,2)` | No | `CHECK (precio_venta >= 0)` |
| `costo_promedio` | `numeric(12,4)` | No | `DEFAULT 0`; `CHECK (costo_promedio >= 0)` |
| `stock_minimo` | `numeric(14,3)` | No | `DEFAULT 0`; `CHECK (stock_minimo >= 0)` |
| `activo` | `boolean` | No | `DEFAULT true` |

Incluye auditoría común. Restricciones: `UNIQUE (producto_id, formato_presentacion_id)`, `UNIQUE (sku)`, `UNIQUE (codigo_barras)`. Índices: `producto_id`, `formato_presentacion_id`, `sku`, `codigo_barras`, `activo`.

No tiene `stock_actual`: el stock se deriva del Kardex (ver Decisiones de diseño). El SKU y el código de barras pertenecen a la presentación, no al producto.

### 3.3 Proveedores y compras

#### Proveedor

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(150)` | No | Índice de búsqueda |
| `rif` | `varchar(20)` | No | `UNIQUE` |
| `contacto_nombre` | `varchar(150)` | Sí | |
| `telefono` | `varchar(30)` | Sí | |
| `email` | `varchar(254)` | Sí | |
| `condiciones_pago` | `text` | Sí | |
| `activo` | `boolean` | No | `DEFAULT true` |

Incluye auditoría común. Índices: `nombre`, `rif` (único), `activo`.

#### Compra

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `numero_factura_proveedor` | `varchar(50)` | No | Número de factura del proveedor |
| `fecha_documento` | `date` | No | Fecha de la factura del proveedor |
| `proveedor_id` | `bigint` | No | FK → `Proveedor` (`PROTECT`) |
| `confirmada_en` | `timestamptz` | Sí | `NULL` = borrador; no `NULL` = confirmada |

Incluye auditoría común; `creado_por_id` identifica al usuario que registró la compra. Restricción: `UNIQUE (proveedor_id, numero_factura_proveedor)`. Índices: `proveedor_id`, `fecha_documento`, `confirmada_en`.

El estado se deriva de `confirmada_en`. Una compra confirmada no se edita ni se anula en el MVP (ver Limitaciones conocidas). No se almacena el total; se calcula desde `DetalleCompra`.

#### DetalleCompra

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `compra_id` | `bigint` | No | FK → `Compra` (`CASCADE` solo para borradores) |
| `presentacion_id` | `bigint` | No | FK → `Presentacion` (`PROTECT`) |
| `cantidad` | `numeric(14,3)` | No | `CHECK (cantidad > 0)` |
| `costo_unitario` | `numeric(12,4)` | No | `CHECK (costo_unitario >= 0)`; snapshot en USD |

Incluye auditoría común. Restricción: `UNIQUE (compra_id, presentacion_id)`. Índice: `presentacion_id`.

El subtotal no se almacena: `cantidad * costo_unitario`. Cada detalle confirmado genera exactamente un movimiento de entrada en el Kardex.

### 3.4 Ventas

#### MetodoPago

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `nombre` | `varchar(80)` | No | `UNIQUE` |

Incluye auditoría común. Índice único: `nombre`.

Valores iniciales: efectivo USD, efectivo Bs, transferencia, pago móvil, punto de venta.

#### TasaCambio

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `fecha` | `date` | No | `UNIQUE`; una tasa por día |
| `valor` | `numeric(18,6)` | No | `CHECK (valor > 0)`; USD → VES |

Incluye auditoría común; `creado_por_id` identifica al Administrador que la registró. Índice único: `fecha`.

La tasa puede corregirse, pero las ventas ya registradas conservan su propio snapshot y no cambian.

#### Venta

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `numero` | `bigint` | No | `UNIQUE`; correlativo generado por secuencia |
| `uuid` | `uuid` | No | `UNIQUE`; `DEFAULT gen_random_uuid()` (PG 13+) o `uuid.uuid4` en la aplicación |
| `metodo_pago_id` | `bigint` | No | FK → `MetodoPago` (`PROTECT`) |
| `tasa_cambio` | `numeric(18,6)` | No | `CHECK (tasa_cambio > 0)`; snapshot histórico |
| `descuento_porcentaje` | `numeric(5,2)` | No | `DEFAULT 0`; `CHECK (0 <= descuento_porcentaje <= 100)` |
| `anulada_en` | `timestamptz` | Sí | `NULL` = vigente; no `NULL` = anulada |
| `motivo_anulacion` | `text` | Sí | Obligatorio si está anulada |
| `anulada_por_id` | `bigint` | Sí | FK → `Usuario` (`PROTECT`); obligatorio si está anulada |

Incluye auditoría común; `creado_por_id` identifica al Vendedor. Restricción de anulación:

```sql
CHECK (
  (anulada_en IS NULL AND motivo_anulacion IS NULL AND anulada_por_id IS NULL)
  OR
  (anulada_en IS NOT NULL AND length(btrim(motivo_anulacion)) > 0 AND anulada_por_id IS NOT NULL)
)
```

Índices: `numero` (único), `uuid` (único), `creado_en`, `anulada_en`, `metodo_pago_id`.

El estado se deriva de `anulada_en`. No se almacenan totales: se calculan desde `DetalleVenta`, el descuento y el snapshot de la tasa. La venta no tiene FK a `TasaCambio`.

#### DetalleVenta

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `venta_id` | `bigint` | No | FK → `Venta` (`CASCADE`; las ventas no se borran) |
| `presentacion_id` | `bigint` | No | FK → `Presentacion` (`PROTECT`) |
| `cantidad` | `numeric(14,3)` | No | `CHECK (cantidad > 0)` |
| `precio_unitario` | `numeric(12,2)` | No | `CHECK (precio_unitario >= 0)`; snapshot en USD |

Incluye auditoría común. Restricción: `UNIQUE (venta_id, presentacion_id)`. Índice: `presentacion_id`.

El subtotal no se almacena: `cantidad * precio_unitario`. El descuento es global de la venta. Cada detalle confirmado genera un movimiento de salida en el Kardex y, si la venta se anula, uno de anulación.

### 3.5 Inventario

#### AjusteInventario

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `presentacion_id` | `bigint` | No | FK → `Presentacion` (`PROTECT`) |
| `tipo` | `varchar(20)` | No | `CHECK (tipo IN ('ajuste_positivo','ajuste_negativo','merma'))` |
| `cantidad` | `numeric(14,3)` | No | `CHECK (cantidad > 0)` |
| `motivo` | `text` | No | `CHECK (length(btrim(motivo)) > 0)` |

Incluye auditoría común; `creado_por_id` identifica al Administrador o Almacenista. Índices: `presentacion_id`, `creado_en`, `tipo`.

Un ajuste es de una sola presentación y genera exactamente un movimiento de Kardex. Para ajustar varias presentaciones se crean varios ajustes.

#### MovimientoInventario

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `bigint` | No | PK |
| `presentacion_id` | `bigint` | No | FK → `Presentacion` (`PROTECT`) |
| `tipo` | `varchar(20)` | No | `CHECK (tipo IN ('entrada_compra','salida_venta','anulacion_venta','ajuste_positivo','ajuste_negativo','merma'))` |
| `cantidad` | `numeric(14,3)` | No | `CHECK (cantidad > 0)` |
| `saldo_anterior` | `numeric(14,3)` | No | `CHECK (saldo_anterior >= 0)` |
| `saldo_resultante` | `numeric(14,3)` | No | `CHECK (saldo_resultante >= 0)` |
| `creado_en` | `timestamptz` | No | `DEFAULT now()`; fecha y hora del movimiento |
| `creado_por_id` | `bigint` | No | FK → `Usuario` (`PROTECT`); usuario actor |
| `detalle_compra_id` | `bigint` | Sí | FK → `DetalleCompra` (`PROTECT`) |
| `detalle_venta_id` | `bigint` | Sí | FK → `DetalleVenta` (`PROTECT`) |
| `ajuste_inventario_id` | `bigint` | Sí | FK → `AjusteInventario` (`PROTECT`) |

Restricción de saldo:

```sql
CHECK (
  saldo_resultante = saldo_anterior + CASE
    WHEN tipo IN ('entrada_compra','anulacion_venta','ajuste_positivo') THEN cantidad
    ELSE -cantidad
  END
)
```

Restricción de origen exacto:

```sql
CHECK (
  (tipo = 'entrada_compra'
    AND detalle_compra_id IS NOT NULL
    AND detalle_venta_id IS NULL
    AND ajuste_inventario_id IS NULL)
  OR
  (tipo IN ('salida_venta','anulacion_venta')
    AND detalle_venta_id IS NOT NULL
    AND detalle_compra_id IS NULL
    AND ajuste_inventario_id IS NULL)
  OR
  (tipo IN ('ajuste_positivo','ajuste_negativo','merma')
    AND ajuste_inventario_id IS NOT NULL
    AND detalle_compra_id IS NULL
    AND detalle_venta_id IS NULL)
)
```

Restricciones únicas parciales para no duplicar movimientos:

- `UNIQUE (detalle_compra_id) WHERE detalle_compra_id IS NOT NULL`
- `UNIQUE (detalle_venta_id, tipo) WHERE detalle_venta_id IS NOT NULL`
- `UNIQUE (ajuste_inventario_id) WHERE ajuste_inventario_id IS NOT NULL`

Índices: `(presentacion_id, id DESC)`, `creado_en`, `creado_por_id`, `detalle_compra_id`, `detalle_venta_id`, `ajuste_inventario_id`.

Es inmutable: no tiene `actualizado_en` ni `actualizado_por_id`. No se edita ni se elimina; las correcciones se hacen con un movimiento nuevo.

### 3.6 Configuración

#### Configuracion

| Campo | Tipo | Nulo | Restricción |
|---|---|---|---|
| `id` | `smallint` | No | PK; `CHECK (id = 1)` |
| `descuento_maximo_vendedor` | `numeric(5,2)` | No | `DEFAULT 5.00`; `CHECK (0 <= descuento_maximo_vendedor <= 100)` |

Incluye auditoría común. Es una tabla singleton: una sola fila con `id = 1`.

## 4. Decisiones de diseño

### 4.1 Dónde vive el stock

- `Presentacion` **no almacena** `stock_actual`. La existencia se deriva del Kardex.
- Existencia actual = `saldo_resultante` del último movimiento de la presentación, ordenado por `(presentacion_id, id DESC)`. Es equivalente a la suma de los movimientos con signo.
- Cada movimiento guarda `saldo_anterior` y `saldo_resultante` como fotografía histórica. No son estado duplicado: permiten auditar el Kardex sin recalcular toda la historia.
- `saldo_resultante` tiene `CHECK (saldo_resultante >= 0)`, además de la validación en el servicio de inventario. No se permite stock negativo.
- `stock_minimo` vive en `Presentacion`. La alerta de RF-08 compara la existencia derivada contra ese valor.
- Las operaciones que afectan stock bloquean la fila de `Presentacion` con `select_for_update()` antes de leer el saldo anterior y escribir el movimiento, dentro de `transaction.atomic()`.
- Si un documento afecta varias presentaciones, las filas se bloquean en orden ascendente de `presentacion_id` para evitar interbloqueos.
- **Prueba de integridad obligatoria:** para cada presentación, el último `saldo_resultante` debe ser igual a la suma de `cantidad` con signo según `tipo`; y cada `saldo_anterior` debe coincidir con el `saldo_resultante` del movimiento anterior (0 para el primero).

### 4.2 Relación del Kardex con compras, ventas y ajustes

`MovimientoInventario` no apunta a la cabecera del documento, sino a la línea que originó el movimiento:

- `entrada_compra` → `detalle_compra_id`.
- `salida_venta` y `anulacion_venta` → `detalle_venta_id`.
- `ajuste_positivo`, `ajuste_negativo` y `merma` → `ajuste_inventario_id`.

El `CHECK` de origen exige exactamente uno de los tres FKs y que coincida con el tipo. Así se conserva integridad referencial y se puede reconstruir el documento de origen:

```text
MovimientoInventario → DetalleCompra → Compra
MovimientoInventario → DetalleVenta  → Venta
MovimientoInventario → AjusteInventario
```

- Una compra confirmada genera un movimiento de entrada por cada `DetalleCompra`.
- Una venta confirmada genera un movimiento de salida por cada `DetalleVenta`.
- Una anulación genera un movimiento inverso (`anulacion_venta`) por cada detalle, ligado al mismo `DetalleVenta`.
- Un ajuste o merma genera un movimiento desde `AjusteInventario`.
- Las restricciones únicas parciales impiden duplicar la entrada de una línea de compra, la salida/anulación de una línea de venta o el movimiento de un ajuste.
- El `CHECK` de origen no puede comparar la presentación del movimiento con la del detalle; el servicio debe validar que `MovimientoInventario.presentacion_id` coincida con `DetalleCompra.presentacion_id` o `DetalleVenta.presentacion_id`, y un test debe cubrirlo.
- El Kardex es inmutable: no se actualiza ni se elimina. Las correcciones se hacen con un ajuste nuevo o con la anulación de la venta.

### 4.3 Tasa de cambio en la venta

- `TasaCambio` tiene una fila por fecha (`fecha` única) y la registra el Administrador.
- Antes de confirmar una venta se exige que exista la tasa de la fecha de la venta (zona horaria `America/Caracas`).
- `Venta.tasa_cambio` guarda el **valor** de la tasa usada, no una FK. Es un snapshot histórico: si la tasa se corrige después, la venta no cambia.
- Los precios unitarios de `DetalleVenta` también son snapshots. Los totales se calculan con esos valores y con la tasa guardada; no se almacenan.
- La venta guarda además `numero` correlativo único y `uuid` para la futura sincronización offline.

### 4.4 Normalización y desnormalizaciones controladas

- `FormatoPresentacion` es un catálogo para no repetir "cuarto/galón/cuñete/unidad" en cada presentación. `contenido` y `unidad_medida` describen el formato, pero no se usan para conversiones en el MVP.
- `costo_promedio` se almacena en `Presentacion` porque RF-05 y RF-18 lo requieren como valor vigente. Es una desnormalización controlada: se recalcula únicamente al confirmar compras, nunca en ventas, ajustes o anulaciones.
- `saldo_anterior` y `saldo_resultante` se almacenan porque son hechos históricos del movimiento, no una copia del stock actual.
- `Venta.tasa_cambio`, `DetalleVenta.precio_unitario` y `DetalleCompra.costo_unitario` son snapshots históricos.
- Los totales y subtotales no se almacenan: son derivados de cantidades, precios/costos y descuento.
- La regla "al menos un renglón" (RN-06) es una validación de documento completo en la aplicación; no se puede expresar como un `CHECK` de fila.
- Los catálogos simples no tienen `activo`; se protegen con `PROTECT` y solo se eliminan si no están referenciados. `Producto`, `Presentacion`, `Proveedor` y `Usuario` (`is_active`) sí se desactivan.

### 4.5 Decimales y redondeo

Todos los montos usan `DecimalField`/`numeric`, nunca `float`. Redondeo: `ROUND_HALF_UP`.

| Dato | Tipo | Precisión / redondeo |
|---|---|---|
| `precio_venta`, `precio_unitario` | `numeric(12,2)` | 2 decimales |
| `costo_unitario`, `costo_promedio` | `numeric(12,4)` | 4 decimales; se muestran 2 |
| `tasa_cambio` | `numeric(18,6)` | 6 decimales |
| `descuento_porcentaje`, `descuento_maximo_vendedor` | `numeric(5,2)` | 2 decimales, entre 0 y 100 |
| `cantidad`, `stock_minimo`, `contenido`, saldos | `numeric(14,3)` | 3 decimales |
| Totales calculados | `Decimal` | Se cuantizan a 2 decimales |

Fórmulas:

```text
subtotal_linea = round(cantidad * precio_unitario, 2)
subtotal_venta = suma(subtotal_linea)
descuento_monto = round(subtotal_venta * descuento_porcentaje / 100, 2)
total_usd = subtotal_venta - descuento_monto
total_ves = round(total_usd * tasa_cambio, 2)

nuevo_costo = round(
  (stock_anterior * costo_promedio_anterior + suma(cantidad * costo_unitario))
  / (stock_anterior + suma(cantidad)),
  4
)
```

El costo promedio se recalcula solo con compras confirmadas. Si la presentación no tenía existencia, el nuevo costo es el costo de la compra. La comparación de descuentos se hace con `Decimal`, no con porcentajes flotantes.

### 4.6 Usuarios, roles y numeración

- `Usuario` extiende `AbstractUser` y se configura como `AUTH_USER_MODEL` desde la primera migración, antes de crear cualquier FK a usuario.
- Los roles son grupos de Django: `Administrador`, `Vendedor`, `Almacenista`. No hay tabla `Rol`.
- `is_active` desactiva usuarios; no se eliminan usuarios con historial.
- `Venta.numero` se genera con una secuencia y es único; no se reutiliza.
- `Compra.numero_factura_proveedor` y `Compra.fecha_documento` reproducen la factura del proveedor. El número es único por proveedor.

### 4.7 Limitaciones conocidas

- **Las compras confirmadas no se anulan ni se editan en el MVP.** Un error de cantidad se corrige con un ajuste de inventario; un error de costo no se corrige automáticamente porque el costo promedio solo se recalcula al confirmar compras. La anulación o corrección de compras queda para una fase posterior.
- No hay devoluciones parciales, notas de crédito ni facturación fiscal.
- No hay conversión automática entre unidades de medida; `contenido` es informativo para el MVP.
- La zona horaria `America/Caracas` es un supuesto, no está fijada en los requisitos.

## 5. Dudas y decisiones cerradas

Las siguientes dudas quedaron resueltas con las propuestas aprobadas:

| Duda | Decisión |
|---|---|
| ¿Descuento global o por renglón? | Global de la venta (`Venta.descuento_porcentaje`). |
| ¿Ajustes de una línea o por lote? | Un `AjusteInventario` por presentación; varios ajustes si se requieren varias líneas. |
| ¿Se edita o anula una compra confirmada? | No. Se corrige con ajustes; limitación conocida. |
| ¿"Cuarto/galón/cuñete/unidad" es catálogo o texto libre? | Catálogo `FormatoPresentacion` con `contenido` y `unidad_medida`. |
| ¿Se almacenan totales? | No; se calculan desde los detalles, snapshots y descuento. |
| ¿RNF-04 aplica al Kardex? | No para campos de actualización: el Kardex solo lleva `creado_en` y `creado_por_id`. |
| ¿Los catálogos simples se desactivan? | No; usan `PROTECT` y solo se eliminan si no están referenciados. |
| ¿La tasa del día se puede corregir? | Sí; las ventas conservan su snapshot y no cambian. |
| ¿Contacto del proveedor? | `contacto_nombre`, `telefono` y `email` en el mismo proveedor. |
| ¿Zona horaria? | `America/Caracas` como supuesto provisional. |
| ¿Los reportes incluyen ventas anuladas? | Se excluyen de ventas y productos más vendidos; permanecen en el Kardex. |
| ¿Varias líneas con la misma presentación? | No: `UNIQUE (documento_id, presentacion_id)` en compras y ventas. |

Dudas residuales que no bloquean el MVP:

- Si la empresa opera en otra zona horaria, debe cambiarse el supuesto de `America/Caracas`.
- Si existen facturas de proveedor sin número, habría que permitir `numero_factura_proveedor` nulo; el diseño actual lo exige.
- Si se necesitan permisos finos por grupo, se configurarán en `auth_permission`/`auth_group_permissions`, fuera del alcance de este diagrama.
- El MVP asigna un rol por usuario (RF-01), aunque `auth_user_groups` permite varios; la aplicación debe validar que solo se asigne un grupo de rol.
- La corrección de errores de costo en compras confirmadas requerirá una funcionalidad posterior.



