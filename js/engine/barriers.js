// ═══════════════════════════════════════════════════════════════
// SECOPP II — Detector de Barreras (Loop 06) y Estrategia (Loop 07)
// ═══════════════════════════════════════════════════════════════

/**
 * Detecta barreras de participación para la IES (Loop 06)
 */
export function detectBarriers(evaluation) {
  const barriers = [];
  const { process, filterResults, ioIES } = evaluation;

  // Presupuesto desproporcionado
  if (process.budget > 10000000000) {
    barriers.push({
      type: 'financial',
      severity: 'alta',
      icon: '💰',
      title: 'Presupuesto desproporcionado',
      description: `Se identifica una posible barrera de participación por presupuesto elevado ($${(process.budget / 1000000000).toFixed(1)}B COP). Los indicadores financieros y organizacionales podrían requerir un aliado con mayor capacidad financiera.`,
    });
  }

  // Tiempo restrictivo
  if (filterResults.filters.G.score < 40) {
    barriers.push({
      type: 'time',
      severity: 'alta',
      icon: '⏰',
      title: 'Cronograma restrictivo',
      description: `El requisito podría generar una restricción competitiva. ${filterResults.filters.G.reason}`,
    });
  }

  // Experiencia concentrada
  if (process.modality.toLowerCase().includes('licitación') && process.budget > 2000000000) {
    barriers.push({
      type: 'experience',
      severity: 'media',
      icon: '📋',
      title: 'Posible concentración de experiencia',
      description: 'Se identifica una posible barrera de participación por requerimientos de experiencia en procesos de alto valor. Verificar si la experiencia exigida es excesivamente específica o si permite experiencia institucional general.',
    });
  }

  // Modalidad restrictiva para IES
  if (filterResults.filters.E.score < 50) {
    barriers.push({
      type: 'legal',
      severity: 'alta',
      icon: '⚖️',
      title: 'Restricción por modalidad contractual',
      description: filterResults.filters.E.reason,
    });
  }

  // Bajo puntaje académico en un proceso que debería ser académico
  if (filterResults.filters.B.score < 40 && filterResults.filters.A.score >= 50) {
    barriers.push({
      type: 'academic',
      severity: 'media',
      icon: '🎓',
      title: 'Capacidad académica insuficiente',
      description: 'El proceso parece pertinente pero podría requerir capacidades académicas o técnicas que la IES necesitaría fortalecer. Evaluar alianzas con otras instituciones.',
    });
  }

  // Duración muy extensa
  if (process.duration > 730) { // > 2 years
    barriers.push({
      type: 'duration',
      severity: 'media',
      icon: '📅',
      title: 'Duración prolongada del contrato',
      description: `El requisito podría generar una restricción competitiva, sujeto a la revisión jurídica integral del proceso. Duración de ${process.duration} ${process.durationUnit}, lo que implica compromisos de personal y recursos a largo plazo.`,
    });
  }

  // Muy pocas visualizaciones podría indicar proceso poco visible
  if (process.views === 0 && process.state === 'Publicado') {
    barriers.push({
      type: 'visibility',
      severity: 'baja',
      icon: '👁️',
      title: 'Baja visibilidad del proceso',
      description: 'El proceso no registra visualizaciones. Esto podría indicar publicación reciente o baja difusión. Verificar que el proceso esté correctamente publicado.',
    });
  }

  return barriers;
}

/**
 * Define la estrategia de participación (Loop 07)
 */
export function defineStrategy(evaluation) {
  const { ioIES, filterResults, process } = evaluation;
  const barriers = detectBarriers(evaluation);

  // Estrategia E — No participar
  if (ioIES < 40 || filterResults.criticalFail) {
    return {
      strategy: 'E',
      label: 'No participar',
      icon: '❌',
      color: '#ef4444',
      justification: buildStrategyJustification('E', evaluation, barriers),
      actionPlan: [],
    };
  }

  // Check if IES can do it alone
  const canDoAlone =
    filterResults.filters.A.score >= 60 &&
    filterResults.filters.B.score >= 60 &&
    filterResults.filters.E.score >= 70 &&
    filterResults.filters.F.score >= 60 &&
    ioIES >= 70;

  // Estrategia A — Participación directa
  if (canDoAlone && barriers.filter(b => b.severity === 'alta').length === 0) {
    return {
      strategy: 'A',
      label: 'Participación directa',
      icon: '🎯',
      color: '#10b981',
      justification: buildStrategyJustification('A', evaluation, barriers),
      actionPlan: buildActionPlan(evaluation, 'A'),
    };
  }

  // Check if needs financial/technical partner
  const needsFinancialPartner = filterResults.filters.F.score < 60;
  const needsTechnicalPartner = filterResults.filters.C.score < 50;
  const needsExperiencePartner = filterResults.filters.D.score < 50;

  // Estrategia B — Consorcio
  if ((needsFinancialPartner || needsExperiencePartner) && ioIES >= 50) {
    return {
      strategy: 'B',
      label: 'Consorcio',
      icon: '🤝',
      color: '#6366f1',
      justification: buildStrategyJustification('B', evaluation, barriers),
      actionPlan: buildActionPlan(evaluation, 'B'),
    };
  }

  // Estrategia C — Unión temporal
  if (needsTechnicalPartner && ioIES >= 50) {
    return {
      strategy: 'C',
      label: 'Unión temporal',
      icon: '🔗',
      color: '#8b5cf6',
      justification: buildStrategyJustification('C', evaluation, barriers),
      actionPlan: buildActionPlan(evaluation, 'C'),
    };
  }

  // Estrategia D — Alianza académica/técnica
  if (ioIES >= 50) {
    return {
      strategy: 'D',
      label: 'Alianza académica/técnica',
      icon: '🏛️',
      color: '#06b6d4',
      justification: buildStrategyJustification('D', evaluation, barriers),
      actionPlan: buildActionPlan(evaluation, 'D'),
    };
  }

  // Default to E
  return {
    strategy: 'E',
    label: 'No participar',
    icon: '❌',
    color: '#ef4444',
    justification: buildStrategyJustification('E', evaluation, barriers),
    actionPlan: [],
  };
}

function buildStrategyJustification(strategy, evaluation, barriers) {
  const { ioIES, filterResults, process } = evaluation;

  switch (strategy) {
    case 'A':
      return `La IES puede cumplir integralmente los requisitos identificados. IO-IES de ${ioIES}/100 indica alta compatibilidad. Se recomienda participación directa para maximizar el margen y control sobre la ejecución contractual.`;

    case 'B':
      return `Se requiere integrar capacidades complementarias, especialmente en ${filterResults.filters.F.score < 60 ? 'capacidad financiera' : 'experiencia'}. Un consorcio permite sumar fortalezas y cumplir requisitos que la IES no puede alcanzar individualmente.`;

    case 'C':
      return `Existe complementariedad de capacidades y conviene distribuir responsabilidades entre la IES (componente académico/técnico) y un aliado (componente operativo/logístico). La unión temporal permite asignar actividades específicas a cada integrante.`;

    case 'D':
      return `Se requiere complementariedad especializada que puede lograrse a través de alianza con otra universidad, centro de investigación o entidad técnica. Ideal para procesos que valoran la capacidad investigativa y académica.`;

    case 'E':
      return `El costo de preparación, los riesgos identificados (${barriers.length} barreras), y la probabilidad competitiva (IO-IES: ${ioIES}/100) hacen inconveniente la postulación. Se recomienda enfocar recursos en oportunidades de mayor ajuste.`;

    default:
      return '';
  }
}

/**
 * Construye el plan de acción (9 acciones)
 */
export function buildActionPlan(evaluation, strategyType) {
  const { process } = evaluation;

  const actions = [
    {
      number: 1,
      title: 'Decisión',
      description: strategyType === 'E'
        ? 'Descartar este proceso y monitorear futuras oportunidades similares.'
        : `Participar mediante ${strategyType === 'A' ? 'participación directa' : strategyType === 'B' ? 'consorcio' : strategyType === 'C' ? 'unión temporal' : 'alianza académica'}.`,
    },
    {
      number: 2,
      title: 'Equipo interno',
      description: 'Designar responsables: jurídico (revisión de pliegos), financiero (indicadores), técnico (propuesta), académico (metodología y equipo consultor).',
    },
    {
      number: 3,
      title: 'Documentación',
      description: 'Preparar: certificado de existencia, estados financieros, RUP (si aplica), certificaciones de experiencia, hojas de vida del equipo, garantías.',
    },
    {
      number: 4,
      title: 'Experiencia',
      description: 'Identificar contratos previos de la IES que acrediten experiencia en el objeto contractual. Solicitar certificaciones actualizadas a las entidades contratantes.',
    },
    {
      number: 5,
      title: 'Equipo consultor',
      description: 'Conformar equipo con los perfiles requeridos en el pliego. Verificar disponibilidad, formación académica y experiencia específica de cada profesional.',
    },
    {
      number: 6,
      title: 'Alianzas',
      description: strategyType === 'A'
        ? 'No se requiere alianza. Participación individual.'
        : 'Identificar y contactar potenciales aliados. Definir acuerdo de consorcio/UT con porcentaje de participación y responsabilidades.',
    },
    {
      number: 7,
      title: 'Propuesta técnica',
      description: 'Desarrollar componentes: enfoque metodológico, plan de trabajo, cronograma, estructura de costos, valor agregado IES (investigación, docencia, extensión).',
    },
    {
      number: 8,
      title: 'Revisión jurídica',
      description: 'Verificar: pliegos de condiciones, adendas, minutas, garantías, riesgos contractuales, requisitos habilitantes, factores de puntuación.',
    },
    {
      number: 9,
      title: 'Control de cierre',
      description: process.closingDate
        ? `Verificar fecha y hora límite de presentación: ${new Date(process.closingDate).toLocaleDateString('es-CO')}. Confirmar medio de presentación (SECOP II) y formato requerido.`
        : 'Verificar fecha, hora y condiciones finales de presentación en SECOP II. Confirmar que no existen adendas que modifiquen el cronograma.',
    },
  ];

  return actions;
}

/**
 * Construye cronograma regresivo
 */
export function buildTimeline(evaluation, strategyType) {
  const { process } = evaluation;
  const closingDate = process.closingDate ? new Date(process.closingDate) : null;

  if (!closingDate) {
    return [{
      milestone: 'Fecha de cierre no disponible',
      date: 'Por verificar',
      responsible: 'Equipo jurídico',
      status: 'pending',
    }];
  }

  const now = new Date();
  const daysUntilClose = Math.ceil((closingDate - now) / (1000 * 60 * 60 * 24));

  // Calculate milestones working backwards from closing date
  const milestones = [
    { milestone: 'Presentación de oferta', daysBeforeClose: 0, responsible: 'Director del proyecto', status: 'pending' },
    { milestone: 'Revisión final', daysBeforeClose: 1, responsible: 'Comité de contratación', status: 'pending' },
    { milestone: 'Presupuesto y costos', daysBeforeClose: 2, responsible: 'Área financiera', status: 'pending' },
    { milestone: 'Propuesta técnica', daysBeforeClose: Math.min(5, daysUntilClose - 3), responsible: 'Equipo técnico/académico', status: 'pending' },
    { milestone: 'Definición de alianza', daysBeforeClose: Math.min(7, daysUntilClose - 4), responsible: 'Dirección', status: strategyType === 'A' ? 'done' : 'pending' },
    { milestone: 'Conformación equipo', daysBeforeClose: Math.min(8, daysUntilClose - 5), responsible: 'Coordinador del proyecto', status: 'pending' },
    { milestone: 'Validación experiencia', daysBeforeClose: Math.min(9, daysUntilClose - 6), responsible: 'Área jurídica', status: 'pending' },
    { milestone: 'Revisión jurídica', daysBeforeClose: Math.min(10, daysUntilClose - 7), responsible: 'Abogado contratista', status: 'pending' },
    { milestone: 'Decisión de participar', daysBeforeClose: Math.min(12, daysUntilClose - 1), responsible: 'Rectoría / Dirección', status: 'pending' },
  ];

  return milestones
    .reverse()
    .map(m => {
      const milestoneDate = new Date(closingDate);
      milestoneDate.setDate(milestoneDate.getDate() - m.daysBeforeClose);
      return {
        ...m,
        date: milestoneDate.toLocaleDateString('es-CO', { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric' }),
        dateObj: milestoneDate,
        isPast: milestoneDate < now,
        isToday: milestoneDate.toDateString() === now.toDateString(),
      };
    });
}

export default { detectBarriers, defineStrategy, buildActionPlan, buildTimeline };
