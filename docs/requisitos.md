# Requisitos: Pinturería ColorMax C.A.

> Proyecto ficticio con fines de práctica. Este documento es la fuente de verdad del proyecto. Todo lo marcado como **Fase 2** queda fuera del MVP y no debe implementarse hasta que se indique expresamente.

## 1. Descripción

**ColorMax Gestión Web** es una aplicación web para administrar el inventario, las ventas en mostrador y las compras de la empresa ficticia **Pinturería ColorMax C.A.** Su propósito es reemplazar el control manual o en hojas de cálculo dispersas por un registro centralizado que permita auditar cada entrada y salida de mercancía (Kardex), gestionar el catálogo por presentaciones y colores, y conocer en todo momento la existencia y el valor del inventario.

La empresa opera una sola sede. El MVP cubre el ciclo básico: **comprar mercancía, tenerla controlada en inventario y venderla**.

---

## 2. Roles de usuario

| Rol | Responsabilidades y permisos principales |
| :--- | :--- |
| **Administrador / Gerente** | Acceso total. Gestiona usuarios y roles, registra la tasa de cambio diaria, aplica descuentos sin límite, anula ventas, registra ajustes de inventario y consulta todos los reportes. |
| **Vendedor / Cajero** | Consulta precios y disponibilidad, registra ventas, imprime comprobantes y aplica descuentos hasta el límite configurado. No ve costos ni puede anular ventas. |
| **Almacenista** | Registra compras y recepción de mercancía, gestiona el catálogo de productos y presentaciones, y registra ajustes de inventario y mermas con su motivo. |

Los permisos se validan en el backend, no solo ocultando opciones en la interfaz.

---

## 3. Alcance del MVP

### 3.1 Requisitos funcionales

#### Usuarios y seguridad
* **RF-01 Gestión de usuarios:** El Administrador puede crear, editar y desactivar usuarios, y asignarles un rol.
* **RF-02 Inicio de sesión:** Los usuarios acceden con usuario y contraseña. Las rutas y acciones se restringen según el rol.

#### Catálogo
* **RF-03 Gestión de catálogo base:** Administrar categorías (esmalte, caucho, automotriz, solventes, brochas y accesorios), marcas, unidades de medida, colores y acabados (mate, satinado, brillante).
* **RF-04 Gestión de productos:** Registrar, editar y desactivar productos con categoría, marca y, cuando aplique, color y acabado. Un producto con movimientos registrados **no se elimina**, solo se desactiva.
* **RF-05 Presentaciones:** Cada producto puede tener varias presentaciones (cuarto, galón, cuñete, unidad). Cada presentación tiene su propio **SKU**, código de barras (opcional), precio de venta, costo promedio y stock mínimo.

#### Inventario
* **RF-06 Kardex:** Cada movimiento de inventario (entrada por compra, salida por venta, anulación, ajuste, merma) se registra de forma automática e inmutable con fecha y hora, usuario, tipo, cantidad, saldo anterior, saldo resultante y documento de origen.
* **RF-07 Ajustes y mermas:** El Administrador y el Almacenista pueden registrar ajustes (positivos o negativos) y mermas. El **motivo es obligatorio**.
* **RF-08 Alertas de stock mínimo:** El sistema muestra un listado de presentaciones cuya existencia es igual o menor a su stock mínimo, y un indicador visible en el panel principal.
* **RF-09 Consulta de existencias:** Buscar presentaciones por nombre, SKU, código de barras, categoría o marca, y ver su existencia actual.

#### Compras y proveedores
* **RF-10 Directorio de proveedores:** Registrar y editar proveedores con nombre, identificación fiscal (RIF), contacto y condiciones de pago.
* **RF-11 Registro de compras:** Registrar una compra a un proveedor con uno o más renglones. Al confirmarla, el sistema incrementa las existencias, genera los movimientos de Kardex y recalcula el **costo promedio ponderado** de cada presentación.

#### Ventas
* **RF-12 Tasa de cambio:** El Administrador registra la tasa del día (USD a bolívares). Si no hay tasa registrada para el día, no se pueden registrar ventas.
* **RF-13 Registro de ventas:** Agregar presentaciones a un carrito buscando por nombre, SKU o código de barras (un lector USB funciona como teclado). Al confirmar, el sistema descuenta el stock y genera los movimientos de Kardex en una sola transacción.
* **RF-14 Método de pago:** Cada venta registra **un** método de pago (efectivo USD, efectivo Bs, transferencia, pago móvil, punto de venta) y la tasa de cambio usada en ese momento.
* **RF-15 Descuentos:** El Vendedor puede aplicar descuentos hasta el porcentaje máximo configurado. Un descuento mayor solo lo puede aplicar el Administrador.
* **RF-16 Comprobante:** Generar un comprobante interno (nota de entrega) imprimible desde el navegador. En el MVP **no** se emiten facturas fiscales.
* **RF-17 Anulación de ventas:** Solo el Administrador puede anular una venta, indicando el motivo. La anulación no borra nada: genera movimientos inversos en el Kardex y deja la venta en estado "anulada".

#### Reportes
* **RF-18 Reportes básicos:** Reportes filtrables por rango de fechas: ventas por día, productos más vendidos, inventario valorizado (a costo promedio) y Kardex por presentación.

### 3.2 Criterios de aceptación clave

| Requisito | Criterio verificable |
| :--- | :--- |
| RF-06 | Tras una venta de 3 unidades con saldo previo de 10, existe un movimiento de tipo "salida" con saldo anterior 10, cantidad 3 y saldo resultante 7. |
| RF-08 | Al confirmar una venta que deja una presentación en o por debajo de su stock mínimo, esta aparece en el listado de alertas. |
| RF-11 | Comprar 10 unidades a costo 8 con 10 en existencia a costo promedio 6 deja 20 unidades con costo promedio 7. |
| RF-13 | Si falla el registro de cualquier renglón de la venta, no se descuenta stock ni queda una venta incompleta. |
| RF-15 | Un Vendedor que intenta aplicar un descuento superior al límite recibe un error y la venta no se modifica. |
| RF-17 | Al anular una venta, el stock vuelve a su valor anterior y el Kardex conserva ambos movimientos. |

### 3.3 Requisitos no funcionales

* **RNF-01 Rendimiento:** Las búsquedas en el catálogo y la adición de renglones al carrito responden en menos de 1 segundo con un catálogo de hasta 5.000 presentaciones.
* **RNF-02 Seguridad:** Contraseñas almacenadas con hash, autenticación por token (JWT) y control de acceso por roles (RBAC) en el backend.
* **RNF-03 Integridad:** Las operaciones que afectan inventario (compras, ventas, anulaciones, ajustes) son atómicas y bloquean la fila de la presentación afectada para evitar saldos erróneos con operaciones simultáneas.
* **RNF-04 Trazabilidad:** Todo registro de negocio mutable conserva `creado_en` (o `date_joined` en `Usuario`), `actualizado_en`, `creado_por` y `actualizado_por`. El Kardex es inmutable (RN-02): solo conserva `creado_en` y `creado_por`, sin campos de actualización. Las tablas de infraestructura de Django no se rigen por esta regla.
* **RNF-05 Usabilidad:** Interfaz web en español, responsiva y de navegación rápida.
* **RNF-06 Preparación para el futuro:** La API debe ser sin estado y las ventas deben tener un identificador único (UUID) generado de forma que permita, en la Fase 2, registrar ventas sin conexión y sincronizarlas sin duplicarlas.

### 3.4 Reglas de negocio

* **RN-01 Sin stock negativo:** No se puede confirmar una venta, ajuste o merma que deje la existencia de una presentación por debajo de cero.
* **RN-02 Kardex inmutable:** Ningún usuario, incluido el Administrador, puede editar o borrar un movimiento de Kardex. Las correcciones se hacen con un movimiento de ajuste o con la anulación de la venta. Por eso el Kardex no tiene campos `actualizado_en` ni `actualizado_por`.
* **RN-03 Moneda base:** Los precios de venta y los costos se manejan en **dólares (USD)**. El monto en bolívares se calcula con la tasa del día registrada por el Administrador; cada venta guarda el **valor de la tasa usada** como dato histórico, de modo que el historial no cambie si la tasa se corrige después. Los precios unitarios y costos usados también se conservan como valores históricos, y los totales se calculan a partir de ellos sin almacenarse.
* **RN-04 Costo promedio ponderado:** Se recalcula únicamente al confirmar compras. Las ventas, ajustes y anulaciones no lo modifican.
* **RN-05 Descuentos:** El límite de descuento del Vendedor es un parámetro configurable (valor inicial: 5 %).
* **RN-06 Documentos completos:** Una venta o una compra debe tener al menos un renglón y todos los renglones deben tener cantidad mayor a cero.
* **RN-07 Productos con historial:** Los productos, presentaciones y proveedores con movimientos o documentos asociados no se eliminan, solo se desactivan.
* **RN-08 Venta a consumidor final:** En el MVP las ventas no se asocian a clientes registrados.
* **RN-09 Stock derivado del Kardex:** La existencia actual de una presentación no se almacena en `Presentacion`; se obtiene del Kardex. El último `saldo_resultante` debe coincidir con la suma de los movimientos con signo y nunca puede ser negativo.
* **RN-10 Compras confirmadas:** Una compra confirmada no se anula ni se edita en el MVP; las correcciones se registran con ajustes de inventario. Es una limitación conocida.
* **RN-11 Identificación de documentos:** Cada venta tiene un número correlativo único. Cada compra registra el número de factura del proveedor y la fecha del documento; el número de factura es único por proveedor.
* **RN-12 Valores históricos:** Las ventas y compras conservan los precios y costos unitarios usados; la venta conserva además la tasa aplicada. Los totales se calculan a partir de esos valores y no se almacenan.
* **RN-13 Reportes y anulaciones:** Las ventas anuladas no se incluyen en los reportes de ventas por día ni en los productos más vendidos. Sus movimientos permanecen en el Kardex como evidencia de la anulación.

---

## 4. Fase 2 (fuera del MVP)

Funcionalidades deseadas que se abordarán después de tener el MVP funcionando:

* **RF-F2-01 Operación offline-first del POS:** Consulta de inventario y registro de ventas sin conexión, con sincronización automática y resolución de conflictos de stock.
* **RF-F2-02 Control de caja:** Apertura de caja con monto base, cierre y arqueo (X/Z), y bloqueo de nuevo turno si hay una caja pendiente de cierre.
* **RF-F2-03 Pagos mixtos:** Varios métodos de pago y varias monedas en una misma venta.
* **RF-F2-04 Lotes y vencimientos:** Fechas de caducidad en químicos, catalizadores y resinas, con despacho por fecha de vencimiento (FEFO).
* **RF-F2-05 Preparación de tintes:** Catálogo de fórmulas de color, bases y tintes. Al vender una pintura preparada se descuentan la base y los mililitros u onzas de tinte (conversión de unidades incluida).
* **RF-F2-06 Clientes:** Registro de clientes, historial de compras y ventas a crédito.
* **RF-F2-07 Devoluciones parciales:** Devolución de renglones específicos de una venta.
* **RF-F2-08 Aprobación de ajustes:** Flujo en que un ajuste de inventario queda pendiente hasta que el Administrador lo apruebe.
* **RF-F2-09 Comprobantes en PDF:** Descarga de notas de entrega en PDF.
* **RF-F2-10 Atajos de teclado:** Atajos para buscar, cobrar y limpiar el carrito.
* **RF-F2-11 Ubicación en estantería:** Registro de la ubicación física de cada presentación.
* **RF-F2-12 Reportes avanzados:** Utilidad por producto, comparativos por periodo y exportación a Excel.

---

## 5. Fuera del alcance del proyecto

* Tienda en línea (e-commerce) y pasarela de pagos web.
* Gestión de múltiples sucursales y traslados entre tiendas.
* Integración directa con máquinas tintométricas.
* Facturación fiscal, retenciones, contabilidad avanzada y nómina.
* Aplicaciones móviles nativas (iOS o Android).

---

## 6. Supuestos y puntos por confirmar

* La moneda base es USD y existe una única tasa de cambio por día (supuesto de RN-03).
* El MVP maneja un solo almacén o sede.
* El límite inicial de descuento del Vendedor es 5 %.
* Los ajustes de inventario los registran directamente el Administrador y el Almacenista; la aprobación formal queda para la Fase 2.
* Las compras confirmadas no se anulan en el MVP; se corrigen con ajustes de inventario. Un error de costo requiere revisión manual porque el costo promedio solo se recalcula al confirmar compras.
* La zona horaria de operación se asume como `America/Caracas` para determinar la tasa del día y filtrar reportes por fecha.

---

## 7. Glosario

* **Base (pintura base):** Pintura neutra (pastel, intermedia, profunda o transparente) diseñada para recibir pigmentos y obtener un color específico.
* **Costo promedio ponderado:** Costo unitario de una presentación calculado a partir del valor y la cantidad de todas las compras vigentes en inventario.
* **Cuñete:** Envase de gran capacidad, generalmente de 5 galones (aprox. 18,9 litros).
* **Kardex:** Registro cronológico de entradas, salidas y saldos de cada producto.
* **Merma:** Pérdida física de inventario por derrames, envases dañados, evaporación o vencimiento.
* **MVP (producto mínimo viable):** Primera versión con las funcionalidades esenciales para operar.
* **Nota de entrega:** Comprobante interno de una venta, sin validez fiscal.
* **Presentación:** Formato de venta de un producto (cuarto, galón, cuñete, unidad), con su propio SKU, precio y existencia.
* **POS (punto de venta):** Módulo donde se registra la venta, se cobra y se emite el comprobante.
* **SKU (Stock Keeping Unit):** Código único que identifica una presentación específica de un producto.
