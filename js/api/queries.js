// ═══════════════════════════════════════════════════════════════
// SECOPP II — Queries Predefinidas
// ═══════════════════════════════════════════════════════════════

import { PRIORITY_ENTITIES, EXTENDED_ENTITIES } from '../data/entities.js';

// Calcula fecha N meses atrás en formato ISO
function monthsAgo(n) {
  const d = new Date();
  d.setMonth(d.getMonth() - n);
  return d.toISOString().split('T')[0] + 'T00:00:00.000';
}

// Presets de búsqueda
export const SEARCH_PRESETS = {
  mintrabajo_vigentes: {
    id: 'mintrabajo_vigentes',
    label: '🏛️ MinTrabajo — Vigentes',
    description: 'Procesos publicados del Ministerio del Trabajo',
    params: {
      entities: ['MINISTERIO DEL TRABAJO'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  icbf_vigentes: {
    id: 'icbf_vigentes',
    label: '👶 ICBF — Vigentes',
    description: 'Procesos publicados del ICBF (Central + Regionales)',
    params: {
      entities: ['INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  todos_competitivos: {
    id: 'todos_competitivos',
    label: '🏆 Todos — Competitivos',
    description: 'Licitaciones, concursos de méritos y selecciones abreviadas',
    params: {
      entities: ['MINISTERIO DEL TRABAJO', 'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      modalities: ['Licitación pública', 'Concurso de méritos', 'Selección abreviada'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  educacion_formacion: {
    id: 'educacion_formacion',
    label: '🎓 Educación y Formación',
    description: 'Procesos con UNSPSC de servicios educativos',
    params: {
      entities: ['MINISTERIO DEL TRABAJO', 'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      keywords: ['formación', 'capacitación', 'diplomado', 'educación', 'cualificación'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  consultoria_estudios: {
    id: 'consultoria_estudios',
    label: '💼 Consultoría y Estudios',
    description: 'Consultoría, investigación, estudios sectoriales',
    params: {
      entities: ['MINISTERIO DEL TRABAJO', 'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      keywords: ['consultoría', 'estudio', 'investigación', 'evaluación', 'diagnóstico'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  interventoria: {
    id: 'interventoria',
    label: '🔍 Interventoría',
    description: 'Procesos de interventoría y seguimiento',
    params: {
      entities: ['MINISTERIO DEL TRABAJO', 'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      keywords: ['interventoría', 'supervisión', 'seguimiento'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  sst: {
    id: 'sst',
    label: '⚠️ SST y Riesgos',
    description: 'Seguridad y Salud en el Trabajo, gestión del riesgo',
    params: {
      entities: ['MINISTERIO DEL TRABAJO'],
      keywords: ['seguridad y salud', 'SST', 'riesgos laborales', 'salud ocupacional'],
      states: ['Publicado'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  regimen_especial: {
    id: 'regimen_especial',
    label: '⚖️ Régimen Especial',
    description: 'Convenios, aporte, asociación, régimen especial',
    params: {
      entities: ['INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
      modalities: ['Contratación régimen especial'],
      dateFrom: monthsAgo(6),
    },
    options: { limit: 100 },
  },

  busqueda_amplia: {
    id: 'busqueda_amplia',
    label: '🌐 Búsqueda Amplia',
    description: 'Todas las entidades prioritarias y extendidas',
    params: {
      entities: [
        ...PRIORITY_ENTITIES.flatMap(e => e.searchTerms),
        ...EXTENDED_ENTITIES.flatMap(e => e.searchTerms),
      ],
      states: ['Publicado'],
      dateFrom: monthsAgo(3),
    },
    options: { limit: 200 },
  },
};

// Obtener preset por ID
export function getPreset(presetId) {
  return SEARCH_PRESETS[presetId] || null;
}

// Obtener todos los presets como array
export function getAllPresets() {
  return Object.values(SEARCH_PRESETS);
}
