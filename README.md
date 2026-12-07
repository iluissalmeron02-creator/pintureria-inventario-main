# Pinturería Inventario

Sistema web para gestionar el inventario y las operaciones comerciales básicas de **Pinturería ColorMax C.A.** Está diseñado para reemplazar el control manual o las hojas de cálculo por un registro centralizado, auditable y protegido por roles.

## Qué permite hacer

### Gestión por roles

- **Administrador:** administra usuarios y roles, registra la tasa de cambio diaria, aplica descuentos sin límite, anula ventas, registra ajustes y consulta reportes.
- **Vendedor:** consulta el catálogo y las existencias, registra ventas, aplica descuentos hasta el límite permitido e imprime notas de entrega.
- **Almacenista:** registra compras y recepciones, administra el catálogo y registra ajustes o mermas con motivo obligatorio.

### Catálogo

- Administración de categorías, marcas, unidades, colores, acabados y formatos.
- Gestión de productos y presentaciones.
- SKU, código de barras, precio de venta, costo promedio y stock mínimo por presentación.
- Desactivación de registros con historial, sin eliminación física.

### Inventario y Kardex

- Registro automático e inmutable de entradas, ventas, anulaciones, ajustes y mermas.
- Consulta de existencias y búsqueda por nombre, SKU, código de barras, categoría o marca.
- Alertas de presentaciones que alcanzan o están por debajo del stock mínimo.
- Operaciones atómicas con bloqueo de registros para evitar stock negativo y resultados inconsistentes.

### Compras

- Registro de proveedores y compras con uno o varios renglones.
- Confirmación de compras y actualización automática del inventario.
- Cálculo de costo promedio ponderado al confirmar una compra.

### Ventas

- Registro de ventas a consumidor final.
- Carrito de compras con búsqueda por nombre, SKU o código de barras.
- Un método de pago por venta y tasa de cambio histórica usada al realizarla.
- Límites de descuento según el rol.
- Nota de entrega imprimible desde el navegador.
- Anulación administrativa con movimientos inversos en el Kardex; no se elimina el historial.

### Seguridad y auditoría

- Autenticación JWT con access y refresh tokens.
- Permisos validados en el backend según el rol.
- Contraseñas almacenadas con hash.
- Auditoría de creación y modificación en los registros comerciales.
- UUID en cada venta para facilitar su sincronización futura.

## Tecnologías

- **Frontend:** React 18, Vite, React Router y Axios.
- **Backend:** Python 3.13, Django 5, Django REST Framework y Simple JWT.
- **Base de datos:** PostgreSQL en producción; SQLite disponible para pruebas locales.
- **Pruebas:** pytest, pytest-django, Ruff, Vitest y ESLint.

## Arquitectura del proyecto

```text
backend/
  catalogo/      Categorías, marcas, productos y presentaciones
  compras/       Proveedores, compras y detalles
  inventario/    Kardex, existencias y ajustes
  ventas/        Ventas, detalles y comprobantes
  usuarios/      Usuarios, roles y autenticación
  comun/         Configuración compartida y datos iniciales
  config/        Configuración principal de Django

frontend/
  src/api/       Clientes HTTP centralizados
  src/auth/      Sesión y protección de rutas
  src/pages/     Pantallas de la aplicación
  src/components Componentes reutilizables
  src/styles/    Estilos CSS Modules
```

## Requisitos

- Python 3.13
- Node.js compatible con Vite 8
- PostgreSQL opcional; SQLite puede utilizarse para desarrollo local
- Git

## Ejecución local

### 1. Backend

Desde la raíz del proyecto:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py cargar_datos_iniciales
python manage.py runserver
```

Por defecto, Django puede usar PostgreSQL. Para usar SQLite localmente:

```powershell
$env:DB_ENGINE="sqlite"
python manage.py migrate
python manage.py runserver
```

El backend quedará disponible en `http://localhost:8000`.

### 2. Frontend

En otra terminal:

```powershell
cd frontend
npm install
npm run dev
```

La interfaz quedará disponible en `http://localhost:5173`.

En desarrollo, Vite dirige `/api` hacia el backend. Para usar una URL distinta, puede configurarse `VITE_API_URL` en `frontend/.env`.

## Variables de entorno del backend

```text
DJANGO_SECRET_KEY
DJANGO_DEBUG
DB_ENGINE=postgresql|sqlite
DB_NAME
DB_USER
DB_PASSWORD
DB_HOST
DB_PORT
```

Los secretos deben mantenerse fuera del repositorio y pueden basarse en el archivo `backend/.env.example` si existe en el entorno de despliegue.

## Comandos de creación inicial

Después de crear el primer superusuario:

```powershell
python manage.py cargar_datos_iniciales
```

Ese comando crea los roles básicos, los métodos de pago iniciales y la configuración del límite de descuento del vendedor.

## Pruebas y calidad

### Backend

```powershell
cd backend
pytest
ruff check .
ruff format --check .
python manage.py check
python manage.py makemigrations --check --dry-run
```

### Frontend

```powershell
cd frontend
npm test
npm run lint
npm run format:check
npm run build
```

## Alcance actual

El repositorio contiene el MVP implementado: autenticación, catálogo, inventario/Kardex, ajustes, alertas, compras y ventas.

Quedan fuera del MVP funcionalidades como caja, pagos mixtos, lotes y vencimientos, preparación de fórmulas de tintes, clientes, devoluciones parciales, ventas offline, facturación fiscal y gestión de sucursales.

La especificación completa está disponible en [`docs/requisitos.md`](docs/requisitos.md).
