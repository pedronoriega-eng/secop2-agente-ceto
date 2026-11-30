// ═══════════════════════════════════════════════════════════════
// SECOPP II — Motor de Filtrado IES (Loop 03 — Filtros A-I)
// ═══════════════════════════════════════════════════════════════

import { calculateKeywordRelevance } from '../data/keywords.js';
import { isRelevantUNSPSC } from '../data/unspsc.js';
import { EXCLUDED_CONTRACT_TYPES, RELEVANT_CONTRACT_TYPES } from '../data/entities.js';

/**
 * Aplica los 9 filtros (A-I) a un proceso normalizado.
 * Retorna un objeto con el resultado de cada filtro y un veredicto general.
 */
export function applyFilters(process) {
  const filters = {
    A: filterPertinence(process),
    B: filterAcademic(process),
    C: filterTechnical(process),
    D: filterExperience(process),
    E: filterLegal(process),
    F: filterFinancial(process),
    G: filterTime(process),
    H: filterCompetitiveness(process),
    I: filterRisk(process),
  };

  // Calculate overall pass/fail
  const criticalFilters = ['A', 'E', 'G']; // Must pass these
  const criticalFail = criticalFilters.some(f => !filters[f].pass);
  const passCount = Object.values(filters).filter(f => f.pass).length;
  const totalScore = Object.values(filters).reduce((sum, f) => sum + f.score, 0) / 9;

  return {
    filters,
    overallPass: !criticalFail && passCount >= 5,
    criticalFail,
    passCount,
    totalFilters: 9,
    averageScore: Math.round(totalScore),
  };
}

// ── FILTRO A — Pertinencia Institucional ──────────────────
function filterPertinence(process) {
  const text = `${process.name} ${process.description}`.toLowerCase();
  const relevance = calculateKeywordRelevance(text);

  // Check contract type
  const isExcludedType = EXCLUDED_CONTRACT_TYPES.some(
    t => process.contractType.toLowerCase().includes(t.toLowerCase())
  );

  if (isExcludedType) {
    return {
      pass: false,
      score: 5,
      level: 'Bajo',
      reason: `Tipo de contrato excluido: ${process.contractType}. No corresponde a las capacidades de una IES.`,
    };
  }

  // Explicit check for direct persona natural teaching/tallerista contracts
  const hasPersonaNaturalMatch = relevance.negativeMatches.some(m => m.category === 'persona_natural');
  const isLowBudgetTeaching = (process.budget > 0 && process.budget < 15000000) && 
    (text.includes('docente') || text.includes('tallerista') || text.includes('profesor') || text.includes('orden de prestacion de servicios'));

  if (hasPersonaNaturalMatch || isLowBudgetTeaching) {
    return {
      pass: false,
      score: 5,
      level: 'Bajo',
      reason: 'Incompatible: Contratación directa a Persona Natural (Docente / Tallerista individual). No es una oportunidad de contratación institucional para una IES.',
    };
  }

  if (relevance.negativeMatches.length > 0 && relevance.matches.length === 0) {
    return {
      pass: false,
      score: 15,
      level: 'Bajo',
      reason: `El objeto contractual sugiere: ${relevance.negativeMatches.map(m => m.label).join(', ')}. No es pertinente para una IES.`,
    };
  }

  if (relevance.matches.length > 0) {
    const score = Math.min(100, 50 + relevance.score * 5);
    return {
      pass: true,
      score,
      level: score >= 70 ? 'Alto' : 'Medio',
      reason: `Pertinencia identificada en: ${relevance.matches.map(m => m.label).join(', ')}.`,
    };
  }

  // Neutral — needs manual review
  return {
    pass: true,
    score: 40,
    level: 'Medio',
    reason: 'Pertinencia no determinada automáticamente. Requiere revisión manual del objeto contractual.',
  };
}

// ── FILTRO B — Capacidad Académica ────────────────────────
function filterAcademic(process) {
  const text = `${process.name} ${process.description}`.toLowerCase();
  const relevance = calculateKeywordRelevance(text);

  const academicCategories = ['formacion', 'investigacion', 'social'];
  const hasAcademic = relevance.matches.some(m => academicCategories.includes(m.category));

  if (hasAcademic) {
    return {
      pass: true,
      score: 85,
      level: 'Alto',
      reason: 'La IES puede aportar programas, docentes, investigadores o metodologías directamente.',
    };
  }

  const supportCategories = ['consultoria', 'interventoria', 'sst', 'ambiental'];
  const hasSupport = relevance.matches.some(m => supportCategories.includes(m.category));

  if (hasSupport) {
    return {
      pass: true,
      score: 65,
      level: 'Medio',
      reason: 'La IES puede aportar capacidad técnica y consultiva, aunque no directamente académica.',
    };
  }

  return {
    pass: false,
    score: 30,
    level: 'Bajo',
    reason: 'No se identifican áreas directas de contribución académica o técnica de la IES.',
  };
}

// ── FILTRO C — Capacidad Técnica ──────────────────────────
function filterTechnical(process) {
  const text = `${process.name} ${process.description}`.toLowerCase();

  // Check for highly technical requirements that IES typically can't meet
  const hardTechTerms = ['software especializado', 'maquinaria', 'equipo pesado', 'laboratorio certificado', 'licencia de construcción'];
  const hasHardTech = hardTechTerms.some(t => text.includes(t));

  if (hasHardTech) {
    return {
      pass: false,
      score: 25,
      level: 'Bajo',
      reason: 'Se requieren recursos técnicos especializados que podrían exceder la capacidad típica de una IES.',
    };
  }

  const relevance = calculateKeywordRelevance(text);
  if (relevance.matches.length > 0) {
    return {
      pass: true,
      score: 70,
      level: 'Medio',
      reason: 'Los requisitos técnicos parecen compatibles con las capacidades institucionales de una IES.',
    };
  }

  return {
    pass: true,
    score: 50,
    level: 'Medio',
    reason: 'Capacidad técnica no evaluable sin información detallada del pliego. Requiere revisión.',
  };
}

// ── FILTRO D — Experiencia ────────────────────────────────
function filterExperience(process) {
  const budget = process.budget;
  const modality = process.modality.toLowerCase();

  // High-value processes usually require more specific experience
  if (budget > 5000000000) { // > 5 billion COP
    return {
      pass: true,
      score: 40,
      level: 'Bajo',
      reason: `Presupuesto alto ($${(budget / 1000000000).toFixed(1)}B). La experiencia requerida probablemente será exigente. Se recomienda verificar requisitos específicos.`,
    };
  }

  if (modality.includes('concurso de méritos') || modality.includes('concurso de meritos')) {
    return {
      pass: true,
      score: 75,
      level: 'Alto',
      reason: 'Concurso de méritos favorece la experiencia técnica e institucional de una IES.',
    };
  }

  if (modality.includes('licitación') || modality.includes('licitacion')) {
    return {
      pass: true,
      score: 60,
      level: 'Medio',
      reason: 'Licitación pública. Experiencia típicamente exigida en SMMLV del presupuesto oficial.',
    };
  }

  return {
    pass: true,
    score: 55,
    level: 'Medio',
    reason: 'Experiencia no evaluable sin acceso al pliego de condiciones. Requiere verificación.',
  };
}

// ── FILTRO E — Capacidad Jurídica ─────────────────────────
function filterLegal(process) {
  const modality = process.modality.toLowerCase();
  const contractType = process.contractType.toLowerCase();
  const justification = (process.modalityJustification || '').toLowerCase();

  // Direct contracting for natural persons — IES cannot participate
  if (justification.includes('servicios profesionales y apoyo a la gestión') ||
      justification.includes('servicios profesionales y apoyo a la gestion')) {
    return {
      pass: false,
      score: 5,
      level: 'Bajo',
      reason: 'Contratación directa para servicios profesionales de persona natural. La IES no puede participar como persona jurídica en esta modalidad.',
    };
  }

  // Real estate rental
  if (justification.includes('arrendamiento de inmuebles')) {
    return {
      pass: false,
      score: 5,
      level: 'Bajo',
      reason: 'Arrendamiento de inmuebles. No aplica para IES.',
    };
  }

  // Régimen especial — verify carefully
  if (modality.includes('régimen especial') || modality.includes('regimen especial')) {
    return {
      pass: true,
      score: 70,
      level: 'Medio',
      reason: 'Régimen especial. Verificar fundamento jurídico específico y si la IES está habilitada para participar.',
    };
  }

  // Competitive modalities — IES can participate
  if (modality.includes('licitación') || modality.includes('concurso') || modality.includes('selección abreviada')) {
    return {
      pass: true,
      score: 90,
      level: 'Alto',
      reason: 'Modalidad competitiva abierta. La IES puede participar directamente o mediante consorcio/unión temporal.',
    };
  }

  // Minimum amount
  if (modality.includes('mínima cuantía') || modality.includes('minima cuantia')) {
    return {
      pass: true,
      score: 60,
      level: 'Medio',
      reason: 'Mínima cuantía. La IES puede participar, pero el monto suele ser bajo.',
    };
  }

  return {
    pass: true,
    score: 50,
    level: 'Medio',
    reason: 'Capacidad jurídica pendiente de verificación. Revisar modalidad y pliegos.',
  };
}

// ── FILTRO F — Capacidad Financiera ───────────────────────
function filterFinancial(process) {
  const budget = process.budget;

  if (budget <= 0) {
    return {
      pass: true,
      score: 50,
      level: 'Medio',
      reason: 'Presupuesto no disponible. Requiere verificación.',
    };
  }

  if (budget > 10000000000) { // > 10 billion
    return {
      pass: true,
      score: 45,
      level: 'Bajo',
      reason: `Presupuesto muy alto ($${(budget / 1000000000).toFixed(1)}B COP). Los indicadores financieros podrían requerir consorcio o unión temporal.`,
    };
  }

  if (budget > 2000000000) { // > 2 billion
    return {
      pass: true,
      score: 60,
      level: 'Medio',
      reason: `Presupuesto significativo ($${(budget / 1000000).toFixed(0)}M COP). Verificar indicadores financieros y organizacionales del pliego.`,
    };
  }

  if (budget >= 100000000) { // > 100 million
    return {
      pass: true,
      score: 80,
      level: 'Alto',
      reason: `Presupuesto alcanzable ($${(budget / 1000000).toFixed(0)}M COP). Generalmente compatible con la capacidad financiera de una IES.`,
    };
  }

  return {
    pass: true,
    score: 70,
    level: 'Medio',
    reason: `Presupuesto modesto ($${(budget / 1000000).toFixed(1)}M COP). Considerar relación costo/beneficio de la preparación.`,
  };
}

// ── FILTRO G — Tiempo ─────────────────────────────────────
function filterTime(process) {
  const closingDate = process.closingDate;

  if (!closingDate) {
    // No closing date available — check phase
    if (process.state === 'Publicado') {
      return {
        pass: true,
        score: 60,
        level: 'Medio',
        reason: 'Fecha de cierre no disponible. El proceso está publicado. Verificar cronograma en el pliego.',
      };
    }
    return {
      pass: true,
      score: 50,
      level: 'Medio',
      reason: 'Fecha de cierre no disponible. Requiere verificación en SECOP II.',
    };
  }

  const now = new Date();
  const closing = new Date(closingDate);
  const daysUntilClose = Math.ceil((closing - now) / (1000 * 60 * 60 * 24));

  if (daysUntilClose < 0) {
    return {
      pass: false,
      score: 0,
      level: 'Bajo',
      reason: `Proceso cerrado hace ${Math.abs(daysUntilClose)} día(s).`,
    };
  }

  if (daysUntilClose <= 3) {
    return {
      pass: false,
      score: 10,
      level: 'Bajo',
      reason: `Cierre en ${daysUntilClose} día(s). Tiempo insuficiente para preparar una oferta competitiva.`,
    };
  }

  if (daysUntilClose <= 7) {
    return {
      pass: true,
      score: 40,
      level: 'Bajo',
      reason: `Cierre en ${daysUntilClose} días. Tiempo limitado — solo viable si la IES tiene experiencia previa en procesos similares.`,
    };
  }

  if (daysUntilClose <= 15) {
    return {
      pass: true,
      score: 65,
      level: 'Medio',
      reason: `Cierre en ${daysUntilClose} días. Tiempo ajustado pero realista para preparar oferta.`,
    };
  }

  if (daysUntilClose <= 30) {
    return {
      pass: true,
      score: 85,
      level: 'Alto',
      reason: `Cierre en ${daysUntilClose} días. Tiempo suficiente para preparación completa de la oferta.`,
    };
  }

  return {
    pass: true,
    score: 90,
    level: 'Alto',
    reason: `Cierre en ${daysUntilClose} días. Tiempo amplio para preparación y posibles alianzas.`,
  };
}

// ── FILTRO H — Competitividad ─────────────────────────────
function filterCompetitiveness(process) {
  const modality = process.modality.toLowerCase();
  const relevance = calculateKeywordRelevance(`${process.name} ${process.description}`);

  let score = 50;
  const factors = [];

  // Concurso de méritos favors IES
  if (modality.includes('concurso de méritos') || modality.includes('concurso de meritos')) {
    score += 20;
    factors.push('Concurso de méritos favorece experiencia técnica');
  }

  // Academic keywords boost competitiveness
  if (relevance.matches.some(m => m.category === 'formacion')) {
    score += 15;
    factors.push('Temática de formación — ventaja natural de IES');
  }

  if (relevance.matches.some(m => m.category === 'investigacion')) {
    score += 15;
    factors.push('Componente investigativo — grupos y publicaciones');
  }

  // High number of views = more competition
  if (process.views > 100) {
    score -= 10;
    factors.push('Alta visibilidad del proceso — mayor competencia esperada');
  }

  // Multiple responses = confirmed competition
  if (process.responses > 5) {
    score -= 5;
    factors.push(`${process.responses} respuestas — competencia confirmada`);
  }

  score = Math.max(10, Math.min(100, score));

  return {
    pass: score >= 40,
    score,
    level: score >= 70 ? 'Alto' : score >= 45 ? 'Medio' : 'Bajo',
    reason: factors.length > 0
      ? factors.join('. ') + '.'
      : 'Competitividad no evaluable sin acceso al pliego de condiciones.',
  };
}

// ── FILTRO I — Riesgo Contractual ─────────────────────────
function filterRisk(process) {
  let riskScore = 80; // Start optimistic (higher = lower risk)
  const risks = [];

  // Very high budget = higher risk
  if (process.budget > 5000000000) {
    riskScore -= 15;
    risks.push('Presupuesto elevado — mayor exposición contractual');
  }

  // Very long duration = higher risk
  if (process.duration > 365) {
    riskScore -= 10;
    risks.push('Duración prolongada — mayor riesgo de cambios normativos o de contexto');
  }

  // Multiple lots can be complex
  if (process.lots > 3) {
    riskScore -= 5;
    risks.push('Múltiples lotes — complejidad en la gestión');
  }

  // No official URL is a red flag
  if (!process.url) {
    riskScore -= 10;
    risks.push('Sin enlace oficial al proceso — verificación limitada');
  }

  riskScore = Math.max(10, Math.min(100, riskScore));

  return {
    pass: riskScore >= 40,
    score: riskScore,
    level: riskScore >= 70 ? 'Alto' : riskScore >= 45 ? 'Medio' : 'Bajo',
    reason: risks.length > 0
      ? risks.join('. ') + '.'
      : 'Riesgo contractual dentro de parámetros normales.',
  };
}

export default { applyFilters };
