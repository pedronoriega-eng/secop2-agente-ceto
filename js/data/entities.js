// ═══════════════════════════════════════════════════════════════
// SECOPP II — Entidades Prioritarias de Búsqueda
// ═══════════════════════════════════════════════════════════════

export const PRIORITY_ENTITIES = [
  {
    id: 'mintrabajo',
    name: 'Ministerio del Trabajo',
    shortName: 'MinTrabajo',
    searchTerms: ['MINISTERIO DEL TRABAJO'],
    nit: '800226041',
    icon: '🏛️',
    color: '#6366f1',
    priority: 1,
    category: 'trabajo',
    description: 'Ministerio del Trabajo — Dirección General y Direcciones Territoriales',
    includes: [
      'MINISTERIO DEL TRABAJO',
    ],
  },
  {
    id: 'icbf_central',
    name: 'ICBF — Dirección General',
    shortName: 'ICBF Central',
    searchTerms: ['INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR'],
    nit: '899999239',
    icon: '👶',
    color: '#8b5cf6',
    priority: 1,
    category: 'icbf',
    description: 'Instituto Colombiano de Bienestar Familiar — Sede Nacional',
    includes: [
      'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR',
    ],
  },
  {
    id: 'icbf_regionales',
    name: 'ICBF — Regionales',
    shortName: 'ICBF Regionales',
    searchTerms: ['ICBF REGIONAL'],
    nit: null,
    icon: '👶',
    color: '#a855f7',
    priority: 1,
    category: 'icbf',
    description: 'ICBF — Direcciones Regionales en todo el país',
    includes: [
      'ICBF REGIONAL',
    ],
  },
];

// Entidades extendidas (cuando el usuario amplíe la búsqueda)
export const EXTENDED_ENTITIES = [
  {
    id: 'mineducacion',
    name: 'Ministerio de Educación Nacional',
    shortName: 'MinEducación',
    searchTerms: ['MINISTERIO DE EDUCACION'],
    icon: '📚',
    color: '#06b6d4',
    priority: 2,
    category: 'educacion',
  },
  {
    id: 'minciencias',
    name: 'Ministerio de Ciencia, Tecnología e Innovación',
    shortName: 'MinCiencias',
    searchTerms: ['MINISTERIO DE CIENCIA'],
    icon: '🔬',
    color: '#22d3ee',
    priority: 2,
    category: 'investigacion',
  },
  {
    id: 'sena',
    name: 'Servicio Nacional de Aprendizaje — SENA',
    shortName: 'SENA',
    searchTerms: ['SERVICIO NACIONAL DE APRENDIZAJE', 'SENA'],
    icon: '🎓',
    color: '#10b981',
    priority: 2,
    category: 'educacion',
  },
  {
    id: 'dps',
    name: 'Departamento para la Prosperidad Social',
    shortName: 'DPS',
    searchTerms: ['DEPARTAMENTO PARA LA PROSPERIDAD SOCIAL', 'PROSPERIDAD SOCIAL'],
    icon: '🤝',
    color: '#f59e0b',
    priority: 2,
    category: 'social',
  },
  {
    id: 'minsalud',
    name: 'Ministerio de Salud y Protección Social',
    shortName: 'MinSalud',
    searchTerms: ['MINISTERIO DE SALUD'],
    icon: '🏥',
    color: '#f97316',
    priority: 3,
    category: 'salud',
  },
  {
    id: 'dnp',
    name: 'Departamento Nacional de Planeación',
    shortName: 'DNP',
    searchTerms: ['DEPARTAMENTO NACIONAL DE PLANEACION'],
    icon: '📊',
    color: '#ef4444',
    priority: 3,
    category: 'planeacion',
  },
  {
    id: 'minambiente',
    name: 'Ministerio de Ambiente y Desarrollo Sostenible',
    shortName: 'MinAmbiente',
    searchTerms: ['MINISTERIO DE AMBIENTE'],
    icon: '🌿',
    color: '#22c55e',
    priority: 3,
    category: 'ambiental',
  },
];

// Modalidades de contratación relevantes para IES
export const RELEVANT_MODALITIES = [
  { id: 'licitacion', name: 'Licitación pública', relevance: 'alta', icon: '📋' },
  { id: 'concurso', name: 'Concurso de méritos', relevance: 'alta', icon: '🏆' },
  { id: 'seleccion_abreviada', name: 'Selección abreviada', relevance: 'alta', icon: '⚡' },
  { id: 'contratacion_directa', name: 'Contratación directa', relevance: 'media', icon: '🎯' },
  { id: 'regimen_especial', name: 'Contratación régimen especial', relevance: 'alta', icon: '⚖️' },
  { id: 'minima_cuantia', name: 'Mínima cuantía', relevance: 'baja', icon: '💰' },
];

// Estados del proceso que interesan
export const RELEVANT_STATES = [
  { id: 'publicado', name: 'Publicado', icon: '🟢', active: true },
  { id: 'borrador', name: 'Borrador', icon: '📝', active: true },
  { id: 'seleccionado', name: 'Seleccionado', icon: '🔵', active: false },
  { id: 'adjudicado', name: 'Adjudicado', icon: '✅', active: false },
  { id: 'celebrado', name: 'Celebrado', icon: '📄', active: false },
  { id: 'liquidado', name: 'Liquidado', icon: '⚫', active: false },
  { id: 'cancelado', name: 'Cancelado', icon: '🔴', active: false },
  { id: 'desierto', name: 'Desierto', icon: '⚪', active: false },
];

// Tipos de contrato relevantes para IES
export const RELEVANT_CONTRACT_TYPES = [
  'Prestación de servicios',
  'Consultoría',
  'Interventoría',
  'Convenio de cooperación',
  'Convenio de asociación',
  'Otro',
  'Decreto 092 de 2017',
];

// Tipos de contrato a EXCLUIR (no relevantes para IES)
export const EXCLUDED_CONTRACT_TYPES = [
  'Obra',
  'Compraventa',
  'Suministros',
  'Arrendamiento de inmuebles',
  'Seguros',
  'Concesión',
];

// Helper: buscar entidad por ID
export function getEntityById(id) {
  return [...PRIORITY_ENTITIES, ...EXTENDED_ENTITIES].find(e => e.id === id);
}

// Helper: obtener todas las entidades activas
export function getAllEntities(includeExtended = false) {
  if (includeExtended) {
    return [...PRIORITY_ENTITIES, ...EXTENDED_ENTITIES];
  }
  return [...PRIORITY_ENTITIES];
}

// Helper: obtener términos de búsqueda de una entidad
export function getEntitySearchTerms(entityId) {
  const entity = getEntityById(entityId);
  return entity ? entity.searchTerms : [];
}
