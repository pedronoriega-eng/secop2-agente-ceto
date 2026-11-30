// ═══════════════════════════════════════════════════════════════
// SECOPP II — Motor IO-IES (Loop 05 — Evaluación de Idoneidad)
// ═══════════════════════════════════════════════════════════════

import { applyFilters } from './filter.js';

// Ponderación oficial del IO-IES
const WEIGHTS = {
  strategicRelevance:  0.20, // Pertinencia estratégica para la IES
  academicCapacity:    0.15, // Correspondencia con capacidades académicas
  experience:          0.15, // Experiencia requerida vs. disponible
  legalViability:      0.10, // Viabilidad jurídica
  technicalViability:  0.10, // Viabilidad técnica
  financialViability:  0.10, // Viabilidad financiera
  competitiveness:     0.10, // Probabilidad competitiva
  timeAvailable:       0.05, // Tiempo disponible
  contractualRisk:     0.05, // Riesgo contractual
};

// Clasificaciones
const CLASSIFICATIONS = {
  PRIORITY:     { min: 80, max: 100, label: 'OPORTUNIDAD PRIORITARIA', badge: 'priority', color: '#10b981', icon: '🟢' },
  VIABLE:       { min: 65, max: 79,  label: 'OPORTUNIDAD VIABLE', badge: 'viable', color: '#3b82f6', icon: '🔵' },
  CONDITIONAL:  { min: 50, max: 64,  label: 'OPORTUNIDAD CONDICIONADA', badge: 'conditional', color: '#f59e0b', icon: '🟡' },
  NOT_PRIORITY: { min: 0,  max: 49,  label: 'NO PRIORITARIA', badge: 'not-priority', color: '#ef4444', icon: '🔴' },
};

/**
 * Evalúa un proceso y calcula el Índice de Oportunidad para IES (IO-IES).
 * @param {Object} process - Proceso normalizado de la API SECOP II
 * @returns {Object} Resultado de evaluación completo
 */
export function evaluateIOIES(process) {
  // Apply all 9 filters
  const filterResults = applyFilters(process);

  // Map filter results to IO-IES dimensions
  const dimensions = {
    strategicRelevance:  filterResults.filters.A.score,
    academicCapacity:    filterResults.filters.B.score,
    experience:          filterResults.filters.D.score,
    legalViability:      filterResults.filters.E.score,
    technicalViability:  filterResults.filters.C.score,
    financialViability:  filterResults.filters.F.score,
    competitiveness:     filterResults.filters.H.score,
    timeAvailable:       filterResults.filters.G.score,
    contractualRisk:     filterResults.filters.I.score,
  };

  // Calculate weighted score
  let ioIES = 0;
  for (const [key, weight] of Object.entries(WEIGHTS)) {
    ioIES += (dimensions[key] || 0) * weight;
  }
  ioIES = Math.round(ioIES);

  // If critical filters fail, cap the score
  if (filterResults.criticalFail) {
    ioIES = Math.min(ioIES, 35);
  }

  // Classify
  const classification = getClassification(ioIES);

  // Build explanation
  const explanation = buildExplanation(ioIES, dimensions, filterResults, classification);

  // Build suitability matrix
  const matrix = buildMatrix(filterResults);

  return {
    ioIES,
    classification,
    dimensions,
    weights: WEIGHTS,
    filterResults,
    matrix,
    explanation,
    process,
  };
}

/**
 * Clasifica el IO-IES
 */
function getClassification(score) {
  if (score >= CLASSIFICATIONS.PRIORITY.min) return CLASSIFICATIONS.PRIORITY;
  if (score >= CLASSIFICATIONS.VIABLE.min) return CLASSIFICATIONS.VIABLE;
  if (score >= CLASSIFICATIONS.CONDITIONAL.min) return CLASSIFICATIONS.CONDITIONAL;
  return CLASSIFICATIONS.NOT_PRIORITY;
}

/**
 * Construye la explicación textual
 */
function buildExplanation(ioIES, dimensions, filterResults, classification) {
  const strengths = [];
  const weaknesses = [];
  const recommendations = [];

  // Identify strengths (score >= 70)
  for (const [key, score] of Object.entries(dimensions)) {
    if (score >= 70) {
      strengths.push(getDimensionLabel(key));
    }
    if (score < 40) {
      weaknesses.push(getDimensionLabel(key));
    }
  }

  // Build specific recommendations
  if (dimensions.strategicRelevance < 50) {
    recommendations.push('Revisar si el objeto contractual realmente se alinea con las capacidades de la IES.');
  }
  if (dimensions.experience < 50) {
    recommendations.push('Verificar experiencia requerida en el pliego y evaluar alternativas asociativas.');
  }
  if (dimensions.legalViability < 50) {
    recommendations.push('Confirmar la capacidad jurídica de participación según la modalidad del proceso.');
  }
  if (dimensions.financialViability < 50) {
    recommendations.push('Evaluar los indicadores financieros del pliego y considerar consorcio si se requiere mayor capacidad.');
  }
  if (dimensions.timeAvailable < 40) {
    recommendations.push('Tiempo limitado para preparación. Priorizar si se cuenta con experiencia previa similar.');
  }
  if (dimensions.competitiveness >= 70) {
    recommendations.push('La IES tiene ventajas competitivas significativas en este proceso.');
  }

  return {
    summary: `IO-IES: ${ioIES}/100 — ${classification.label}`,
    strengths,
    weaknesses,
    recommendations,
    verdict: getVerdict(ioIES, filterResults),
  };
}

/**
 * Genera veredicto de participación
 */
function getVerdict(ioIES, filterResults) {
  if (ioIES >= 80) {
    return {
      decision: 'PARTICIPAR',
      icon: '✅',
      text: 'Oportunidad altamente compatible. Se recomienda participar activamente.',
      type: 'participate',
    };
  }
  if (ioIES >= 65) {
    return {
      decision: 'PARTICIPAR CON ALIANZA',
      icon: '🤝',
      text: 'Oportunidad viable. Considerar alianza estratégica para fortalecer la propuesta.',
      type: 'alliance',
    };
  }
  if (ioIES >= 50) {
    return {
      decision: 'HACER DUE DILIGENCE ADICIONAL',
      icon: '🔍',
      text: 'Oportunidad condicionada. Revisar pliegos en detalle antes de decidir.',
      type: 'diligence',
    };
  }
  return {
    decision: 'NO PARTICIPAR',
    icon: '❌',
    text: 'No se recomienda participar. Relación costo-beneficio desfavorable.',
    type: 'reject',
  };
}

/**
 * Construye la matriz de idoneidad
 */
function buildMatrix(filterResults) {
  return [
    { dimension: 'Capacidad jurídica', finding: filterResults.filters.E.reason, level: filterResults.filters.E.level, score: filterResults.filters.E.score },
    { dimension: 'Capacidad técnica', finding: filterResults.filters.C.reason, level: filterResults.filters.C.level, score: filterResults.filters.C.score },
    { dimension: 'Experiencia', finding: filterResults.filters.D.reason, level: filterResults.filters.D.level, score: filterResults.filters.D.score },
    { dimension: 'Capacidad financiera', finding: filterResults.filters.F.reason, level: filterResults.filters.F.level, score: filterResults.filters.F.score },
    { dimension: 'Capacidad académica', finding: filterResults.filters.B.reason, level: filterResults.filters.B.level, score: filterResults.filters.B.score },
    { dimension: 'Pertinencia estratégica', finding: filterResults.filters.A.reason, level: filterResults.filters.A.level, score: filterResults.filters.A.score },
    { dimension: 'Competitividad', finding: filterResults.filters.H.reason, level: filterResults.filters.H.level, score: filterResults.filters.H.score },
    { dimension: 'Tiempo disponible', finding: filterResults.filters.G.reason, level: filterResults.filters.G.level, score: filterResults.filters.G.score },
    { dimension: 'Riesgo contractual', finding: filterResults.filters.I.reason, level: filterResults.filters.I.level, score: filterResults.filters.I.score },
  ];
}

/**
 * Obtener label de dimensión
 */
function getDimensionLabel(key) {
  const labels = {
    strategicRelevance:  'Pertinencia estratégica',
    academicCapacity:    'Capacidades académicas',
    experience:          'Experiencia',
    legalViability:      'Viabilidad jurídica',
    technicalViability:  'Viabilidad técnica',
    financialViability:  'Viabilidad financiera',
    competitiveness:     'Competitividad',
    timeAvailable:       'Tiempo disponible',
    contractualRisk:     'Riesgo contractual',
  };
  return labels[key] || key;
}

/**
 * Evalúa y ordena un array de procesos
 */
export function evaluateAndRank(processes) {
  const evaluated = processes.map(p => evaluateIOIES(p));
  evaluated.sort((a, b) => b.ioIES - a.ioIES);
  return evaluated;
}

export { CLASSIFICATIONS, WEIGHTS };
export default { evaluateIOIES, evaluateAndRank, CLASSIFICATIONS, WEIGHTS };
