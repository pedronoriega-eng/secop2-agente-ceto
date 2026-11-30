// ═══════════════════════════════════════════════════════════════
// SECOPP II — Catálogo UNSPSC Prioritario para IES
// ═══════════════════════════════════════════════════════════════

export const UNSPSC_PRIORITY = {
  // ── Servicios educativos y de formación ──
  '86000000': { name: 'Servicios educativos y de formación', priority: 1, category: 'educacion' },
  '86100000': { name: 'Servicios educativos', priority: 1, category: 'educacion' },
  '86101500': { name: 'Escuelas de educación elemental y secundaria', priority: 2, category: 'educacion' },
  '86101600': { name: 'Instituciones de educación preescolar', priority: 1, category: 'educacion' },
  '86101700': { name: 'Escuelas y universidades', priority: 1, category: 'educacion' },
  '86101800': { name: 'Escuelas de adultos', priority: 1, category: 'educacion' },
  '86111500': { name: 'Servicios de educación alternativa', priority: 1, category: 'educacion' },
  '86111600': { name: 'Servicios de formación profesional', priority: 1, category: 'educacion' },
  '86111700': { name: 'Servicios de formación de lenguas', priority: 2, category: 'educacion' },
  '86120000': { name: 'Instituciones educativas', priority: 1, category: 'educacion' },
  '86130000': { name: 'Servicios de formación profesional', priority: 1, category: 'educacion' },
  '86131500': { name: 'Formación profesional en tecnología de la información', priority: 2, category: 'educacion' },
  '86131600': { name: 'Formación profesional en ciencias', priority: 1, category: 'educacion' },
  '86131700': { name: 'Formación profesional en gestión y administración', priority: 1, category: 'educacion' },
  '86131800': { name: 'Formación profesional en ingeniería', priority: 2, category: 'educacion' },
  '86140000': { name: 'Educación especializada', priority: 1, category: 'educacion' },
  '86141500': { name: 'Educación de necesidades especiales', priority: 2, category: 'educacion' },

  // ── Consultoría ──
  '80100000': { name: 'Servicios de consultoría de negocios y administración corporativa', priority: 1, category: 'consultoria' },
  '80101500': { name: 'Servicios de consultoría de negocios', priority: 1, category: 'consultoria' },
  '80101600': { name: 'Gerencia de proyectos', priority: 1, category: 'consultoria' },
  '80101700': { name: 'Servicios de gerencia industrial', priority: 2, category: 'consultoria' },
  '80110000': { name: 'Servicios de recursos humanos', priority: 1, category: 'consultoria' },
  '80111500': { name: 'Desarrollo de recursos humanos', priority: 1, category: 'consultoria' },
  '80111600': { name: 'Servicios de personal temporal', priority: 2, category: 'consultoria' },
  '80111700': { name: 'Reclutamiento de personal', priority: 2, category: 'consultoria' },

  // ── Salud ──
  '85120000': { name: 'Práctica médica', priority: 2, category: 'salud' },
  '85101500': { name: 'Servicios de atención médica', priority: 2, category: 'salud' },
  '85101600': { name: 'Servicios de enfermería', priority: 3, category: 'salud' },
  '85121500': { name: 'Servicios de práctica médica general', priority: 2, category: 'salud' },
  '85121600': { name: 'Servicios de práctica médica especializada', priority: 2, category: 'salud' },
  '85121700': { name: 'Servicios de salud mental', priority: 1, category: 'salud' },
  '85121800': { name: 'Servicios de terapia y rehabilitación', priority: 2, category: 'salud' },

  // ── Servicios comunitarios y sociales ──
  '93140000': { name: 'Servicios de comunidad y servicios sociales', priority: 1, category: 'social' },
  '93141500': { name: 'Desarrollo y servicios sociales', priority: 1, category: 'social' },
  '93141600': { name: 'Trabajo social', priority: 1, category: 'social' },
  '93141700': { name: 'Servicios de asistencia y bienestar', priority: 1, category: 'social' },
  '93150000': { name: 'Administración pública y finanzas', priority: 2, category: 'social' },
  '93151500': { name: 'Servicios de administración pública', priority: 2, category: 'social' },
  '93151600': { name: 'Servicios de política pública', priority: 1, category: 'social' },
  '93170000': { name: 'Relaciones internacionales y asuntos exteriores', priority: 3, category: 'social' },

  // ── Servicios ambientales ──
  '90150000': { name: 'Servicios de consultoría ambiental', priority: 1, category: 'ambiental' },
  '77100000': { name: 'Manejo ambiental', priority: 2, category: 'ambiental' },
  '77101500': { name: 'Servicios de gestión ambiental', priority: 1, category: 'ambiental' },
  '77101600': { name: 'Planeación ambiental', priority: 1, category: 'ambiental' },
  '77101700': { name: 'Servicios de evaluación de impacto ambiental', priority: 1, category: 'ambiental' },

  // ── Investigación ──
  '81110000': { name: 'Ingeniería informática, de datos y telecomunicaciones', priority: 2, category: 'investigacion' },
  '81111500': { name: 'Servicios de ingeniería de software', priority: 2, category: 'investigacion' },
  '81111800': { name: 'Servicios de sistemas y administración de software', priority: 2, category: 'investigacion' },
  '81140000': { name: 'Investigación y desarrollo', priority: 1, category: 'investigacion' },

  // ── Seguridad y Salud en el Trabajo ──
  '46170000': { name: 'Ropa y equipos de seguridad', priority: 3, category: 'sst' },
  '84111700': { name: 'Servicios de seguros de grupo y salud ocupacional', priority: 2, category: 'sst' },
};

// Códigos UNSPSC de nivel superior para búsquedas amplias
export const UNSPSC_SEARCH_PREFIXES = [
  '86', // Servicios educativos
  '80', // Consultoría
  '85', // Servicios de salud
  '93', // Comunidad y social
  '90', // Ambiental
  '77', // Manejo ambiental
  '81', // Ingeniería y TIC
];

// Función para verificar si un código UNSPSC es relevante
export function isRelevantUNSPSC(code) {
  if (!code) return false;
  // Remove version prefix (V1.) if present
  const cleanCode = code.replace(/^V\d+\./, '');

  // Check direct match
  if (UNSPSC_PRIORITY[cleanCode]) return true;

  // Check prefix match (first 2 digits)
  const prefix = cleanCode.substring(0, 2);
  return UNSPSC_SEARCH_PREFIXES.includes(prefix);
}

// Obtener información del código UNSPSC
export function getUNSPSCInfo(code) {
  if (!code) return null;
  const cleanCode = code.replace(/^V\d+\./, '');

  // Direct match
  if (UNSPSC_PRIORITY[cleanCode]) {
    return { code: cleanCode, ...UNSPSC_PRIORITY[cleanCode] };
  }

  // Try matching at different levels (8, 6, 4, 2 digits)
  for (const len of [8, 6, 4]) {
    const truncated = cleanCode.substring(0, len) + '0'.repeat(8 - len);
    if (UNSPSC_PRIORITY[truncated]) {
      return { code: truncated, ...UNSPSC_PRIORITY[truncated] };
    }
  }

  return null;
}

export const UNSPSC_CATEGORIES = {
  educacion:     { label: 'Educación y Formación', color: '#6366f1', icon: '🎓' },
  consultoria:   { label: 'Consultoría', color: '#8b5cf6', icon: '💼' },
  salud:         { label: 'Salud', color: '#06b6d4', icon: '🏥' },
  social:        { label: 'Social y Comunitario', color: '#10b981', icon: '👥' },
  ambiental:     { label: 'Ambiental', color: '#22c55e', icon: '🌿' },
  investigacion: { label: 'Investigación', color: '#f59e0b', icon: '🔬' },
  sst:           { label: 'SST', color: '#f97316', icon: '⚠️' },
};
