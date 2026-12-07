import { formatearDecimal } from '../../utils/formato.js'

export const SECCIONES_CATALOGO = [
  { to: 'categorias', etiqueta: 'Categorías' },
  { to: 'marcas', etiqueta: 'Marcas' },
  { to: 'unidades', etiqueta: 'Unidades' },
  { to: 'colores', etiqueta: 'Colores' },
  { to: 'acabados', etiqueta: 'Acabados' },
  { to: 'formatos', etiqueta: 'Formatos' },
  { to: 'productos', etiqueta: 'Productos' },
  { to: 'presentaciones', etiqueta: 'Presentaciones' },
]

const CAMPO_NOMBRE = {
  name: 'nombre',
  label: 'Nombre',
  tipo: 'text',
  requerido: true,
}

export const RECURSOS_SIMPLES = {
  categorias: {
    titulo: 'Categorías',
    singular: 'categoría',
    descripcion:
      'Organiza el catálogo por tipo de producto: esmaltes, cauchos, automotriz, solventes y accesorios.',
    textoNuevo: 'Nueva categoría',
    placeholderBusqueda: 'Buscar por nombre…',
    columnas: [{ etiqueta: 'Nombre', render: (item) => item.nombre }],
    campos: [{ ...CAMPO_NOMBRE, maxLength: 100 }],
  },
  marcas: {
    titulo: 'Marcas',
    singular: 'marca',
    descripcion: 'Registra las marcas de los productos que comercializa la empresa.',
    textoNuevo: 'Nueva marca',
    placeholderBusqueda: 'Buscar por nombre…',
    columnas: [{ etiqueta: 'Nombre', render: (item) => item.nombre }],
    campos: [{ ...CAMPO_NOMBRE, maxLength: 100 }],
  },
  unidades: {
    titulo: 'Unidades de medida',
    singular: 'unidad de medida',
    descripcion: 'Define las unidades con las que se expresan los formatos de presentación.',
    textoNuevo: 'Nueva unidad',
    placeholderBusqueda: 'Buscar por nombre o abreviatura…',
    columnas: [
      { etiqueta: 'Nombre', render: (item) => item.nombre },
      { etiqueta: 'Abreviatura', render: (item) => item.abreviatura },
    ],
    campos: [
      { ...CAMPO_NOMBRE, maxLength: 50 },
      {
        name: 'abreviatura',
        label: 'Abreviatura',
        tipo: 'text',
        requerido: true,
        maxLength: 10,
        placeholder: 'Ej. gal',
      },
    ],
  },
  colores: {
    titulo: 'Colores',
    singular: 'color',
    descripcion: 'Gestiona los colores disponibles para los productos.',
    textoNuevo: 'Nuevo color',
    placeholderBusqueda: 'Buscar por nombre…',
    columnas: [{ etiqueta: 'Nombre', render: (item) => item.nombre }],
    campos: [{ ...CAMPO_NOMBRE, maxLength: 50 }],
  },
  acabados: {
    titulo: 'Acabados',
    singular: 'acabado',
    descripcion: 'Registra los acabados del producto, por ejemplo mate, satinado o brillante.',
    textoNuevo: 'Nuevo acabado',
    placeholderBusqueda: 'Buscar por nombre…',
    columnas: [{ etiqueta: 'Nombre', render: (item) => item.nombre }],
    campos: [{ ...CAMPO_NOMBRE, maxLength: 50 }],
  },
  formatos: {
    titulo: 'Formatos de presentación',
    singular: 'formato',
    descripcion:
      'Define las presentaciones comerciales con su unidad de medida y contenido, por ejemplo galón o cuñete.',
    textoNuevo: 'Nuevo formato',
    placeholderBusqueda: 'Buscar por nombre o unidad…',
    columnas: [
      { etiqueta: 'Formato', render: (item) => item.nombre },
      { etiqueta: 'Unidad', render: (item) => item.unidad_medida_nombre },
      {
        etiqueta: 'Contenido',
        render: (item) => formatearDecimal(item.contenido, 3),
      },
    ],
    campos: [
      { ...CAMPO_NOMBRE, maxLength: 50 },
      {
        name: 'unidad_medida',
        label: 'Unidad de medida',
        tipo: 'selector',
        recurso: 'unidades',
        requerido: true,
        campoEtiqueta: 'unidad_medida_nombre',
        placeholder: 'Buscar unidad…',
      },
      {
        name: 'contenido',
        label: 'Contenido',
        tipo: 'number',
        requerido: true,
        min: '0.001',
        step: '0.001',
        placeholder: 'Ej. 18.900',
        ayuda: 'Cantidad expresada en la unidad de medida seleccionada.',
      },
    ],
  },
}

export const CAMPOS_PRODUCTO = [
  { ...CAMPO_NOMBRE, maxLength: 150 },
  {
    name: 'categoria',
    label: 'Categoría',
    tipo: 'selector',
    recurso: 'categorias',
    requerido: true,
    campoEtiqueta: 'categoria_nombre',
    placeholder: 'Buscar categoría…',
  },
  {
    name: 'marca',
    label: 'Marca',
    tipo: 'selector',
    recurso: 'marcas',
    requerido: true,
    campoEtiqueta: 'marca_nombre',
    placeholder: 'Buscar marca…',
  },
  {
    name: 'color',
    label: 'Color',
    tipo: 'selector',
    recurso: 'colores',
    campoEtiqueta: 'color_nombre',
    permitirVacio: true,
    placeholder: 'Sin color',
  },
  {
    name: 'acabado',
    label: 'Acabado',
    tipo: 'selector',
    recurso: 'acabados',
    campoEtiqueta: 'acabado_nombre',
    permitirVacio: true,
    placeholder: 'Sin acabado',
  },
]

export const CAMPOS_PRESENTACION = [
  {
    name: 'producto',
    label: 'Producto',
    tipo: 'selector',
    recurso: 'productos',
    requerido: true,
    campoEtiqueta: 'producto_nombre',
    placeholder: 'Buscar producto…',
  },
  {
    name: 'formato_presentacion',
    label: 'Formato',
    tipo: 'selector',
    recurso: 'formatos',
    requerido: true,
    campoEtiqueta: 'formato_presentacion_nombre',
    placeholder: 'Buscar formato…',
  },
  {
    name: 'sku',
    label: 'SKU',
    tipo: 'text',
    requerido: true,
    maxLength: 50,
    placeholder: 'Ej. ESM-BRI-GAL-001',
  },
  {
    name: 'codigo_barras',
    label: 'Código de barras',
    tipo: 'text',
    maxLength: 64,
    ayuda: 'Opcional. Puedes escanearlo con un lector USB.',
  },
  {
    name: 'precio_venta',
    label: 'Precio de venta (USD)',
    tipo: 'number',
    requerido: true,
    min: '0',
    step: '0.01',
    placeholder: '0.00',
  },
  {
    name: 'stock_minimo',
    label: 'Stock mínimo',
    tipo: 'number',
    min: '0',
    step: '0.001',
    valorPorDefecto: '0',
    placeholder: '0.000',
  },
]
