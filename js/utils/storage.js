// ═══════════════════════════════════════════════════════════════
// SECOPP II — localStorage Manager (Historial y Caché)
// ═══════════════════════════════════════════════════════════════

const STORAGE_PREFIX = 'secopp2_';
const KEYS = {
  RESULTS: `${STORAGE_PREFIX}results`,
  HISTORY: `${STORAGE_PREFIX}history`,
  SETTINGS: `${STORAGE_PREFIX}settings`,
  FAVORITES: `${STORAGE_PREFIX}favorites`,
};

/**
 * Guarda los resultados de búsqueda actuales
 */
export function saveResults(results) {
  try {
    const data = {
      timestamp: Date.now(),
      date: new Date().toISOString(),
      count: results.length,
      items: results.map(r => ({
        processId: r.process.id,
        entity: r.process.entity,
        name: r.process.name,
        state: r.process.state,
        budget: r.process.budget,
        closingDate: r.process.closingDate,
        ioIES: r.ioIES,
        classification: r.classification.label,
      })),
    };
    localStorage.setItem(KEYS.RESULTS, JSON.stringify(data));
    addToHistory(data);
    return true;
  } catch (e) {
    console.warn('Error guardando resultados:', e);
    return false;
  }
}

/**
 * Obtiene los resultados guardados
 */
export function getSavedResults() {
  try {
    const data = localStorage.getItem(KEYS.RESULTS);
    return data ? JSON.parse(data) : null;
  } catch {
    return null;
  }
}

/**
 * Agrega al historial
 */
function addToHistory(entry) {
  try {
    const history = getHistory();
    history.unshift(entry);
    // Keep last 20 entries
    const trimmed = history.slice(0, 20);
    localStorage.setItem(KEYS.HISTORY, JSON.stringify(trimmed));
  } catch (e) {
    console.warn('Error guardando historial:', e);
  }
}

/**
 * Obtiene el historial
 */
export function getHistory() {
  try {
    const data = localStorage.getItem(KEYS.HISTORY);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
}

/**
 * Compara resultados actuales con los anteriores
 * Retorna un objeto con el estado de cada proceso
 */
export function compareResults(newResults) {
  const previous = getSavedResults();
  if (!previous) {
    return newResults.map(r => ({ ...r, changeStatus: 'new' }));
  }

  const previousMap = new Map(
    previous.items.map(item => [item.processId, item])
  );

  const now = new Date();
  const CLOSE_THRESHOLD_DAYS = 5;

  return newResults.map(r => {
    const processId = r.process.id;
    const prev = previousMap.get(processId);

    if (!prev) {
      return { ...r, changeStatus: 'new', changeIcon: '🟢', changeLabel: 'NUEVO' };
    }

    // Check if closed
    if (r.process.state === 'Adjudicado' || r.process.state === 'Celebrado' ||
        r.process.state === 'Liquidado' || r.process.state === 'Cancelado' ||
        r.process.state === 'Desierto') {
      return { ...r, changeStatus: 'closed', changeIcon: '🔴', changeLabel: 'CERRADO' };
    }

    // Check if closing soon
    if (r.process.closingDate) {
      const closing = new Date(r.process.closingDate);
      const daysUntilClose = Math.ceil((closing - now) / (1000 * 60 * 60 * 24));
      if (daysUntilClose <= CLOSE_THRESHOLD_DAYS && daysUntilClose >= 0) {
        return { ...r, changeStatus: 'closing', changeIcon: '🟠', changeLabel: 'CIERRE PRÓXIMO' };
      }
    }

    // Check if modified (budget, state, closing date changed)
    if (prev.state !== r.process.state ||
        prev.budget !== r.process.budget ||
        prev.closingDate !== r.process.closingDate) {
      return { ...r, changeStatus: 'modified', changeIcon: '🟡', changeLabel: 'MODIFICADO' };
    }

    return { ...r, changeStatus: 'unchanged', changeIcon: '🔵', changeLabel: 'SIN CAMBIOS' };
  });
}

/**
 * Verifica procesos descartados
 */
export function markDiscarded(processId) {
  const discarded = getDiscarded();
  if (!discarded.includes(processId)) {
    discarded.push(processId);
    localStorage.setItem(`${STORAGE_PREFIX}discarded`, JSON.stringify(discarded));
  }
}

export function getDiscarded() {
  try {
    const data = localStorage.getItem(`${STORAGE_PREFIX}discarded`);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
}

export function isDiscarded(processId) {
  return getDiscarded().includes(processId);
}

/**
 * Favoritos
 */
export function toggleFavorite(processId) {
  const favorites = getFavorites();
  const index = favorites.indexOf(processId);
  if (index >= 0) {
    favorites.splice(index, 1);
  } else {
    favorites.push(processId);
  }
  localStorage.setItem(KEYS.FAVORITES, JSON.stringify(favorites));
  return favorites.includes(processId);
}

export function getFavorites() {
  try {
    const data = localStorage.getItem(KEYS.FAVORITES);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
}

export function isFavorite(processId) {
  return getFavorites().includes(processId);
}

/**
 * Configuración
 */
export function saveSettings(settings) {
  try {
    localStorage.setItem(KEYS.SETTINGS, JSON.stringify(settings));
  } catch (e) {
    console.warn('Error guardando configuración:', e);
  }
}

export function getSettings() {
  try {
    const data = localStorage.getItem(KEYS.SETTINGS);
    return data ? JSON.parse(data) : {};
  } catch {
    return {};
  }
}

/**
 * Limpiar todo
 */
export function clearAll() {
  Object.values(KEYS).forEach(key => localStorage.removeItem(key));
  localStorage.removeItem(`${STORAGE_PREFIX}discarded`);
}

export default {
  saveResults, getSavedResults, getHistory, compareResults,
  markDiscarded, isDiscarded, toggleFavorite, isFavorite,
  saveSettings, getSettings, clearAll,
};
