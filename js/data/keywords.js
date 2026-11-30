// ═══════════════════════════════════════════════════════════════
// SECOPP II — Keywords de Filtrado para IES
// ═══════════════════════════════════════════════════════════════

// Keywords que indican alta relevancia para una IES
export const IES_POSITIVE_KEYWORDS = {
  formacion: {
    label: 'Formación y Capacitación',
    weight: 10,
    terms: [
      'formación', 'formacion', 'capacitación', 'capacitacion',
      'educación', 'educacion', 'educativo', 'educativa',
      'diplomado', 'curso', 'taller', 'seminario',
      'cualificación', 'cualificacion', 'reconversión', 'reconversion',
      'certificación de competencias', 'certificacion de competencias',
      'fortalecimiento de capacidades', 'empleabilidad',
      'formalización laboral', 'formalizacion laboral',
      'educación continuada', 'educacion continuada',
      'programa de formación', 'programa de formacion',
      'agentes educativos', 'talento humano',
      'modelos pedagógicos', 'modelos pedagogicos',
      'pedagógico', 'pedagogico', 'pedagógica', 'pedagogica',
    ],
  },
  investigacion: {
    label: 'Investigación',
    weight: 9,
    terms: [
      'investigación', 'investigacion', 'investigativo',
      'estudio', 'estudios sectoriales', 'análisis',
      'observatorio', 'caracterización', 'caracterizacion',
      'diagnóstico', 'diagnostico',
      'evaluación de impacto', 'evaluacion de impacto',
      'sistematización', 'sistematizacion',
      'investigación aplicada', 'investigacion aplicada',
      'investigación social', 'investigacion social',
      'investigación educativa', 'investigacion educativa',
      'evaluación de programas', 'evaluacion de programas',
      'línea base', 'linea base',
      'mercado laboral',
    ],
  },
  consultoria: {
    label: 'Consultoría y Asistencia Técnica',
    weight: 8,
    terms: [
      'consultoría', 'consultoria', 'consultor',
      'asistencia técnica', 'asistencia tecnica',
      'asesoría', 'asesoria',
      'acompañamiento técnico', 'acompanamiento tecnico',
      'acompañamiento', 'acompanamiento',
      'gestión del conocimiento', 'gestion del conocimiento',
      'transferencia tecnológica', 'transferencia tecnologica',
      'innovación', 'innovacion',
      'fortalecimiento institucional',
      'gestión organizacional', 'gestion organizacional',
      'diseño de programas', 'evaluación de proyectos',
    ],
  },
  interventoria: {
    label: 'Interventoría',
    weight: 7,
    terms: [
      'interventoría', 'interventoria',
      'interventor',
      'supervisión', 'supervision',
      'seguimiento',
      'interventoría técnica', 'interventoria tecnica',
      'interventoría administrativa', 'interventoria administrativa',
      'interventoría pedagógica', 'interventoria pedagogica',
      'control y seguimiento',
    ],
  },
  sst: {
    label: 'Seguridad y Salud en el Trabajo',
    weight: 7,
    terms: [
      'seguridad y salud en el trabajo', 'SST',
      'salud ocupacional', 'riesgos laborales',
      'prevención de accidentes', 'prevencion de accidentes',
      'seguridad vial', 'gestión del riesgo', 'gestion del riesgo',
      'entornos laborales', 'cultura de seguridad',
      'gestión preventiva', 'gestion preventiva',
      'riesgo laboral',
    ],
  },
  social: {
    label: 'Social y Comunitario',
    weight: 6,
    terms: [
      'acompañamiento psicosocial', 'acompanamiento psicosocial',
      'psicosocial', 'comunitario', 'comunitaria',
      'desarrollo social', 'primera infancia',
      'familia', 'niñez', 'adolescencia',
      'prevención', 'prevencion',
      'fortalecimiento comunitario',
      'programas sociales', 'atención integral', 'atencion integral',
      'dinámicas familiares', 'dinamicas familiares',
      'población vulnerable', 'poblacion vulnerable',
      'inclusión', 'inclusion',
    ],
  },
  ambiental: {
    label: 'Ambiental',
    weight: 5,
    terms: [
      'gestión ambiental', 'gestion ambiental',
      'impacto ambiental', 'ambiental',
      'sostenibilidad', 'sostenible',
      'medio ambiente', 'cambio climático', 'cambio climatico',
    ],
  },
};

// Keywords que indican que el proceso NO es relevante para IES
export const IES_NEGATIVE_KEYWORDS = {
  persona_natural: {
    label: 'Contratación de persona natural',
    weight: -10,
    terms: [
      'prestar servicios profesionales para',
      'prestar servicios de apoyo',
      'prestar servicios personales',
      'contrato de prestación de servicios profesionales',
      'contrato de prestacion de servicios profesionales',
      'persona natural',
      'honorarios',
      'docente curso',
      'docente modulo',
      'docente catedra',
      'docente de',
      'profesor de',
      'tallerista',
      'tallerista individual',
      'orden de prestacion de servicios',
      'orden de servicios',
      'prestacion de servicios docentes',
      'prestacion de servicios de docente',
    ],
  },
  suministros: {
    label: 'Suministros y compras',
    weight: -10,
    terms: [
      'suministro de', 'adquisición de', 'adquisicion de',
      'compra de', 'compraventa',
      'dotación', 'dotacion', 'dotaciones',
      'elementos de oficina', 'papelería', 'papeleria',
      'muebles', 'equipos de cómputo',
      'vestuario', 'calzado',
    ],
  },
  obra: {
    label: 'Obra civil',
    weight: -10,
    terms: [
      'obra civil', 'construcción', 'construccion',
      'mantenimiento preventivo y correctivo',
      'remodelación', 'remodelacion',
      'adecuación', 'adecuacion',
      'infraestructura física', 'infraestructura fisica',
      'reparación', 'reparacion',
    ],
  },
  seguros: {
    label: 'Seguros y financieros',
    weight: -8,
    terms: [
      'póliza', 'poliza', 'seguro',
      'seguros de vida', 'correduría', 'correduria',
      'intermediación de seguros', 'intermediacion de seguros',
    ],
  },
  arriendo: {
    label: 'Arrendamiento',
    weight: -8,
    terms: [
      'arrendamiento', 'arriendo', 'alquiler',
      'canon de arrendamiento',
    ],
  },
  transporte: {
    label: 'Transporte y logística',
    weight: -6,
    terms: [
      'transporte de', 'servicio de transporte',
      'alquiler de vehículos', 'alquiler de vehiculos',
      'combustible', 'gasolina', 'ACPM',
    ],
  },
  vigilancia: {
    label: 'Vigilancia y aseo',
    weight: -8,
    terms: [
      'vigilancia', 'seguridad privada',
      'aseo', 'limpieza', 'cafetería', 'cafeteria',
    ],
  },
};

// Función para calcular el score de relevancia de un texto
export function calculateKeywordRelevance(text) {
  if (!text) return { score: 0, matches: [], negativeMatches: [] };

  const normalizedText = text.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
  let totalScore = 0;
  const matches = [];
  const negativeMatches = [];

  // Check positive keywords
  for (const [category, config] of Object.entries(IES_POSITIVE_KEYWORDS)) {
    for (const term of config.terms) {
      const normalizedTerm = term.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      if (normalizedText.includes(normalizedTerm)) {
        totalScore += config.weight;
        matches.push({ category, term, label: config.label, weight: config.weight });
        break; // Only count each category once
      }
    }
  }

  // Check negative keywords
  for (const [category, config] of Object.entries(IES_NEGATIVE_KEYWORDS)) {
    for (const term of config.terms) {
      const normalizedTerm = term.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
      if (normalizedText.includes(normalizedTerm)) {
        totalScore += config.weight; // weight is already negative
        negativeMatches.push({ category, term, label: config.label, weight: config.weight });
        break;
      }
    }
  }

  return {
    score: totalScore,
    matches,
    negativeMatches,
    isRelevant: totalScore > 0 && negativeMatches.length === 0,
    isPotentiallyRelevant: totalScore > 0,
    categories: matches.map(m => m.category),
  };
}

// Función para obtener los temas principales de un texto
export function extractTopics(text) {
  if (!text) return [];
  const { matches } = calculateKeywordRelevance(text);
  return matches
    .sort((a, b) => b.weight - a.weight)
    .map(m => m.label);
}
