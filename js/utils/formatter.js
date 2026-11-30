// ═══════════════════════════════════════════════════════════════
// SECOPP II — Utilidades de Formateo
// ═══════════════════════════════════════════════════════════════

/**
 * Formatea un número como moneda colombiana (COP)
 */
export function formatCurrency(amount) {
  if (!amount || amount === 0) return 'No disponible';

  if (amount >= 1000000000) {
    return `$${(amount / 1000000000).toFixed(1)}B`;
  }
  if (amount >= 1000000) {
    return `$${(amount / 1000000).toFixed(0)}M`;
  }
  if (amount >= 1000) {
    return `$${(amount / 1000).toFixed(0)}K`;
  }

  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Formatea un número como moneda completa
 */
export function formatCurrencyFull(amount) {
  if (!amount || amount === 0) return 'No disponible';
  return new Intl.NumberFormat('es-CO', {
    style: 'currency',
    currency: 'COP',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * Formatea una fecha ISO a formato legible en español
 */
export function formatDate(dateStr) {
  if (!dateStr) return 'No disponible';
  try {
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return 'No disponible';
    return date.toLocaleDateString('es-CO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
    });
  } catch {
    return 'No disponible';
  }
}

/**
 * Formatea una fecha con hora
 */
export function formatDateTime(dateStr) {
  if (!dateStr) return 'No disponible';
  try {
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return 'No disponible';
    return date.toLocaleDateString('es-CO', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  } catch {
    return 'No disponible';
  }
}

/**
 * Formatea una fecha de forma corta
 */
export function formatDateShort(dateStr) {
  if (!dateStr) return 'N/D';
  try {
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return 'N/D';
    return date.toLocaleDateString('es-CO', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  } catch {
    return 'N/D';
  }
}

/**
 * Calcula días hasta una fecha
 */
export function daysUntil(dateStr) {
  if (!dateStr) return null;
  try {
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return null;
    const now = new Date();
    return Math.ceil((date - now) / (1000 * 60 * 60 * 24));
  } catch {
    return null;
  }
}

/**
 * Formatea la duración del contrato
 */
export function formatDuration(duration, unit) {
  if (!duration) return 'No disponible';
  return `${duration} ${unit || 'día(s)'}`;
}

/**
 * Trunca texto con ellipsis
 */
export function truncate(text, maxLength = 100) {
  if (!text) return '';
  if (text.length <= maxLength) return text;
  return text.substring(0, maxLength).trimEnd() + '...';
}

/**
 * Capitaliza primera letra
 */
export function capitalize(text) {
  if (!text) return '';
  return text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
}

/**
 * Formatea nombre de entidad (capitalización apropiada)
 */
export function formatEntityName(name) {
  if (!name) return '';
  // Keep known acronyms uppercase
  const acronyms = ['ICBF', 'DANE', 'SENA', 'DNP', 'DPS', 'SST'];
  return name.split(' ').map(word => {
    if (acronyms.includes(word.toUpperCase())) return word.toUpperCase();
    if (word.length <= 2) return word.toLowerCase();
    return word.charAt(0).toUpperCase() + word.slice(1).toLowerCase();
  }).join(' ');
}

/**
 * Limpia código UNSPSC
 */
export function cleanUNSPSC(code) {
  if (!code) return '';
  return code.replace(/^V\d+\./, '');
}

/**
 * Genera un ID único
 */
export function generateId() {
  return Date.now().toString(36) + Math.random().toString(36).substring(2, 7);
}

/**
 * Formatea fecha relativa (ej: "hace 3 días")
 */
export function formatRelativeDate(dateStr) {
  if (!dateStr) return '';
  try {
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) return '';
    const now = new Date();
    const diffMs = now - date;
    const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));

    if (diffDays < 0) return `en ${Math.abs(diffDays)} día(s)`;
    if (diffDays === 0) return 'hoy';
    if (diffDays === 1) return 'ayer';
    if (diffDays < 7) return `hace ${diffDays} días`;
    if (diffDays < 30) return `hace ${Math.floor(diffDays / 7)} semana(s)`;
    if (diffDays < 365) return `hace ${Math.floor(diffDays / 30)} mes(es)`;
    return `hace ${Math.floor(diffDays / 365)} año(s)`;
  } catch {
    return '';
  }
}

export default {
  formatCurrency, formatCurrencyFull, formatDate, formatDateTime,
  formatDateShort, daysUntil, formatDuration, truncate, capitalize,
  formatEntityName, cleanUNSPSC, generateId, formatRelativeDate,
};
