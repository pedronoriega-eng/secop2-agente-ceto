// ═══════════════════════════════════════════════════════════════
// SECOPP II — Aplicación Principal
// Sistema de Inteligencia para Contratación Pública IES Colombia
// ═══════════════════════════════════════════════════════════════

import { secopAPI } from './api/secop.js';
import { SEARCH_PRESETS, getAllPresets } from './api/queries.js';
import { PRIORITY_ENTITIES, RELEVANT_MODALITIES, getAllEntities } from './data/entities.js';
import { evaluateIOIES, evaluateAndRank, CLASSIFICATIONS } from './engine/evaluator.js';
import { detectBarriers, defineStrategy, buildActionPlan, buildTimeline } from './engine/barriers.js';
import { calculateKeywordRelevance } from './data/keywords.js';
import { isRelevantUNSPSC, getUNSPSCInfo, UNSPSC_CATEGORIES } from './data/unspsc.js';
import { saveResults, compareResults, getSavedResults, toggleFavorite, isFavorite } from './utils/storage.js';
import { exportRankingCSV, exportDetailPDF } from './utils/export.js';
import { runQualityControls } from './utils/quality.js';
import {
  formatCurrency, formatCurrencyFull, formatDate, formatDateTime,
  formatDateShort, daysUntil, formatDuration, truncate,
  formatEntityName, cleanUNSPSC, formatRelativeDate,
} from './utils/formatter.js';

// ── State ─────────────────────────────────────────────────────
const state = {
  currentView: 'dashboard',
  results: [],
  evaluatedResults: [],
  selectedResult: null,
  isLoading: false,
  currentPreset: null,
  searchAbortController: null,
  qualityReport: null,
  sidebarOpen: false,
};

// ── DOM References ────────────────────────────────────────────
const $ = (sel) => document.querySelector(sel);
const $$ = (sel) => document.querySelectorAll(sel);

// ── Initialize ────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initSearch();
  initPresets();
  initHeader();
  updateDateDisplay();
  showView('dashboard');
  renderDashboardEmpty();
});

// ── Navigation ────────────────────────────────────────────────
function initNavigation() {
  $$('.sidebar__link[data-view]').forEach(link => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const view = link.dataset.view;
      showView(view);
      closeSidebar();
    });
  });

  // Mobile toggle
  const toggle = $('#sidebar-toggle');
  if (toggle) {
    toggle.addEventListener('click', () => {
      state.sidebarOpen = !state.sidebarOpen;
      $('.sidebar').classList.toggle('open', state.sidebarOpen);
      $('.sidebar-overlay').classList.toggle('open', state.sidebarOpen);
    });
  }

  // Sidebar overlay close
  const overlay = $('.sidebar-overlay');
  if (overlay) {
    overlay.addEventListener('click', closeSidebar);
  }
}

function closeSidebar() {
  state.sidebarOpen = false;
  const sidebar = $('.sidebar');
  const overlay = $('.sidebar-overlay');
  if (sidebar) sidebar.classList.remove('open');
  if (overlay) overlay.classList.remove('open');
}

function showView(viewId) {
  state.currentView = viewId;
  $$('.view').forEach(v => v.classList.remove('active'));
  const view = $(`#view-${viewId}`);
  if (view) view.classList.add('active');

  $$('.sidebar__link').forEach(l => l.classList.remove('active'));
  const link = $(`.sidebar__link[data-view="${viewId}"]`);
  if (link) link.classList.add('active');
}

// ── Header ────────────────────────────────────────────────────
function initHeader() {
  const searchInput = $('#global-search');
  if (searchInput) {
    searchInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const query = searchInput.value.trim();
        if (query) {
          showView('search');
          executeKeywordSearch(query);
        }
      }
    });
  }
}

function updateDateDisplay() {
  const dateEl = $('#header-date');
  if (dateEl) {
    dateEl.textContent = new Date().toLocaleDateString('es-CO', {
      weekday: 'long', year: 'numeric', month: 'long', day: 'numeric',
    });
  }
}

// ── Presets ────────────────────────────────────────────────────
function initPresets() {
  const container = $('#presets-container');
  if (!container) return;

  const presets = getAllPresets();
  container.innerHTML = presets.map(p => `
    <button class="preset-btn" data-preset="${p.id}" title="${p.description}">
      ${p.label}
    </button>
  `).join('');

  container.addEventListener('click', (e) => {
    const btn = e.target.closest('.preset-btn');
    if (btn) {
      const presetId = btn.dataset.preset;
      $$('.preset-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      executePresetSearch(presetId);
    }
  });
}

// ── Search ────────────────────────────────────────────────────
function initSearch() {
  const searchBtn = $('#btn-search');
  if (searchBtn) {
    searchBtn.addEventListener('click', executeManualSearch);
  }

  const updateBtn = $('#btn-update');
  if (updateBtn) {
    updateBtn.addEventListener('click', executeUpdateSearch);
  }

  const exportCsvBtn = $('#btn-export-csv');
  if (exportCsvBtn) {
    exportCsvBtn.addEventListener('click', () => {
      if (state.evaluatedResults.length > 0) {
        exportRankingCSV(state.evaluatedResults);
        showToast('CSV exportado', 'El ranking ha sido descargado como CSV.', 'success');
      }
    });
  }
}

// ── Search Execution ──────────────────────────────────────────
async function executePresetSearch(presetId) {
  const preset = SEARCH_PRESETS[presetId];
  if (!preset) return;

  state.currentPreset = presetId;
  showView('search');
  await executeSearch(preset.params, preset.options);
}

async function executeKeywordSearch(keyword) {
  await executeSearch({
    entities: ['MINISTERIO DEL TRABAJO', 'INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR', 'ICBF REGIONAL'],
    keywords: [keyword],
    states: ['Publicado'],
  }, { limit: 100 });
}

async function executeManualSearch() {
  const entities = [];
  $$('#search-entities input:checked').forEach(cb => {
    const entity = getAllEntities(true).find(e => e.id === cb.value);
    if (entity) entities.push(...entity.searchTerms);
  });

  const modality = $('#search-modality')?.value;
  const keyword = $('#search-keyword')?.value;

  const params = {
    entities: entities.length > 0 ? entities : ['MINISTERIO DEL TRABAJO', 'ICBF REGIONAL'],
    states: ['Publicado'],
  };

  if (modality) params.modalities = [modality];
  if (keyword) params.keywords = [keyword];

  await executeSearch(params, { limit: 100 });
}

async function executeUpdateSearch() {
  const previous = getSavedResults();
  if (!previous) {
    showToast('Sin datos previos', 'No hay resultados anteriores para comparar. Ejecuta una búsqueda primero.', 'warning');
    return;
  }

  // Re-run last search
  const presetId = state.currentPreset || 'mintrabajo_vigentes';
  const preset = SEARCH_PRESETS[presetId];
  if (preset) {
    await executeSearch(preset.params, preset.options, true);
  }
}

async function executeSearch(params, options = {}, isUpdate = false) {
  if (state.isLoading) {
    if (state.searchAbortController) {
      state.searchAbortController.abort();
    }
  }

  state.isLoading = true;
  state.searchAbortController = new AbortController();

  showLoading(true);
  updateLoopProgress(1);

  try {
    // LOOP 01 — DEFINIR
    updateLoopProgress(1, 'Definiendo parámetros...');
    await delay(300);

    // LOOP 02 — DESCUBRIR
    updateLoopProgress(2, 'Consultando SECOP II...');
    const { data, fromCache } = await secopAPI.advancedSearch(params, {
      ...options,
      signal: state.searchAbortController.signal,
    });

    if (!data || data.length === 0) {
      showLoading(false);
      state.isLoading = false;
      renderNoResults();
      return;
    }

    // Normalize results
    const normalized = secopAPI.normalizeResults(data);
    updateLoopProgress(2, `${normalized.length} procesos encontrados`);
    await delay(200);

    // LOOP 03 — FILTRAR
    updateLoopProgress(3, 'Aplicando filtros IES...');
    await delay(200);

    // LOOP 04 — VERIFICAR
    updateLoopProgress(4, 'Verificando datos...');
    await delay(200);

    // LOOP 05 — EVALUAR
    updateLoopProgress(5, 'Calculando IO-IES...');
    const evaluated = evaluateAndRank(normalized);

    // LOOP 06 — DETECTAR BARRERAS
    updateLoopProgress(6, 'Detectando barreras...');
    evaluated.forEach(e => {
      e.barriers = detectBarriers(e);
    });

    // LOOP 07 — DEFINIR ESTRATEGIA
    updateLoopProgress(7, 'Definiendo estrategias...');
    evaluated.forEach(e => {
      e.strategy = defineStrategy(e);
    });

    // LOOP 08 — PRIORIZAR
    updateLoopProgress(8, 'Priorizando oportunidades...');

    // Apply comparison if update
    let finalResults = evaluated;
    if (isUpdate) {
      finalResults = compareResults(evaluated);
    }

    // LOOP 09 — CONTROL DE CALIDAD
    updateLoopProgress(9, 'Control de calidad...');
    state.qualityReport = runQualityControls(finalResults);

    // Store results
    state.results = normalized;
    state.evaluatedResults = finalResults;
    saveResults(finalResults);

    await delay(200);
    showLoading(false);
    state.isLoading = false;

    // Render
    renderResults(finalResults);
    updateKPIs(finalResults);
    showView('search');

    const priorityCount = finalResults.filter(r => r.ioIES >= 80).length;
    const viableCount = finalResults.filter(r => r.ioIES >= 65 && r.ioIES < 80).length;
    showToast(
      'Análisis completado',
      `${finalResults.length} procesos analizados. ${priorityCount} prioritarios, ${viableCount} viables.`,
      'success'
    );

  } catch (error) {
    showLoading(false);
    state.isLoading = false;
    if (error.message !== 'Búsqueda cancelada') {
      showToast('Error', error.message, 'error');
      console.error('Search error:', error);
    }
  }
}

// ── Rendering ─────────────────────────────────────────────────

function renderResults(results) {
  const container = $('#results-container');
  const countEl = $('#results-count');
  if (!container) return;

  if (countEl) {
    const priority = results.filter(r => r.ioIES >= 80).length;
    const viable = results.filter(r => r.ioIES >= 65 && r.ioIES < 80).length;
    countEl.textContent = `${results.length} procesos analizados — ${priority} prioritarios, ${viable} viables`;
  }

  // Filter out non-priority (show only IO-IES >= 30)
  const shown = results.filter(r => r.ioIES >= 30);

  if (shown.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state__icon">🔍</div>
        <div class="empty-state__title">No se encontraron oportunidades relevantes</div>
        <div class="empty-state__text">Ningún proceso cumple los criterios mínimos de pertinencia para una IES. Intenta ampliar los criterios de búsqueda.</div>
      </div>
    `;
    return;
  }

  container.innerHTML = `
    <div class="opportunities-grid">
      ${shown.map((r, i) => renderOpportunityCard(r, i)).join('')}
    </div>
  `;

  // Attach card click handlers
  $$('.opportunity-card').forEach(card => {
    card.addEventListener('click', (e) => {
      if (e.target.closest('.btn')) return;
      const processId = card.dataset.processId;
      const result = state.evaluatedResults.find(r => r.process.id === processId);
      if (result) openDetail(result);
    });
  });

  // Render ranking table
  renderRankingTable(shown.filter(r => r.ioIES >= 50));
}

function renderOpportunityCard(result, index) {
  const { process, ioIES, classification, strategy } = result;
  const days = daysUntil(process.closingDate);
  const changeStatus = result.changeStatus || null;
  const circumference = 2 * Math.PI * 26;
  const offset = circumference - (ioIES / 100) * circumference;

  return `
    <div class="card-glass opportunity-card animate-fade-in-up stagger-${(index % 6) + 1}"
         data-process-id="${process.id}" style="opacity:0;">
      <div class="opportunity-card__header">
        <div>
          <div class="opportunity-card__entity">${formatEntityName(process.entity)}</div>
          <div class="opportunity-card__title">${truncate(process.name, 80)}</div>
        </div>
        <div class="score-circle">
          <svg viewBox="0 0 60 60">
            <circle class="score-circle__bg" cx="30" cy="30" r="26"/>
            <circle class="score-circle__fill" cx="30" cy="30" r="26"
                    stroke="${classification.color}"
                    stroke-dasharray="${circumference}"
                    stroke-dashoffset="${offset}"/>
          </svg>
          <span class="score-circle__value" style="color:${classification.color}">${ioIES}</span>
        </div>
      </div>

      <div class="opportunity-card__meta">
        <span class="badge badge--${classification.badge}">${classification.label}</span>
        ${changeStatus ? `<span class="badge badge--${changeStatus}">${result.changeIcon} ${result.changeLabel}</span>` : ''}
        <span class="tag">${process.modality}</span>
      </div>

      <div class="opportunity-card__info">
        <div class="opportunity-card__info-item">
          <span class="opportunity-card__info-label">Presupuesto</span>
          <span class="opportunity-card__info-value opportunity-card__info-value--highlight">${formatCurrency(process.budget)}</span>
        </div>
        <div class="opportunity-card__info-item">
          <span class="opportunity-card__info-label">Cierre</span>
          <span class="opportunity-card__info-value">${days !== null ? (days >= 0 ? `${days} días` : 'Cerrado') : formatDateShort(process.closingDate)}</span>
        </div>
        <div class="opportunity-card__info-item">
          <span class="opportunity-card__info-label">Duración</span>
          <span class="opportunity-card__info-value">${formatDuration(process.duration, process.durationUnit)}</span>
        </div>
        <div class="opportunity-card__info-item">
          <span class="opportunity-card__info-label">Estado</span>
          <span class="opportunity-card__info-value">${process.state}</span>
        </div>
      </div>

      <div class="opportunity-card__footer">
        <span class="opportunity-card__strategy">${strategy ? `${strategy.icon} ${strategy.label}` : ''}</span>
        <div class="opportunity-card__actions">
          ${process.url ? `<a href="${process.url}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm" onclick="event.stopPropagation()">🔗 SECOP II</a>` : ''}
          <button class="btn btn-ghost btn-sm" onclick="event.stopPropagation()">📋 Detalle</button>
        </div>
      </div>
    </div>
  `;
}

function renderRankingTable(results) {
  const container = $('#ranking-container');
  if (!container || results.length === 0) return;

  container.innerHTML = `
    <div class="table-container ranking-table">
      <table class="table">
        <thead>
          <tr>
            <th>#</th>
            <th>Entidad</th>
            <th>Proceso</th>
            <th>Objeto</th>
            <th>Presupuesto</th>
            <th>Cierre</th>
            <th>IO-IES</th>
            <th>Estrategia</th>
            <th>Prioridad</th>
          </tr>
        </thead>
        <tbody>
          ${results.map((r, i) => `
            <tr class="animate-fade-in stagger-${(i % 6) + 1}" style="cursor:pointer;opacity:0;"
                onclick="window.__openDetail && window.__openDetail('${r.process.id}')">
              <td>${i + 1}</td>
              <td>${truncate(formatEntityName(r.process.entity), 30)}</td>
              <td><code style="font-size:11px;">${r.process.reference || r.process.id}</code></td>
              <td>${truncate(r.process.name, 50)}</td>
              <td><strong>${formatCurrency(r.process.budget)}</strong></td>
              <td>${formatDateShort(r.process.closingDate)}</td>
              <td><strong style="color:${r.classification.color}">${r.ioIES}</strong></td>
              <td>${r.strategy ? `${r.strategy.icon} ${r.strategy.label}` : 'N/D'}</td>
              <td><span class="badge badge--${r.classification.badge}">${r.classification.label}</span></td>
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `;

  // Global handler for table row clicks
  window.__openDetail = (processId) => {
    const result = state.evaluatedResults.find(r => r.process.id === processId);
    if (result) openDetail(result);
  };
}

function renderNoResults() {
  const container = $('#results-container');
  if (!container) return;

  container.innerHTML = `
    <div class="empty-state">
      <div class="empty-state__icon">📭</div>
      <div class="empty-state__title">No se encontraron procesos</div>
      <div class="empty-state__text">No se encontraron procesos publicados con los criterios seleccionados. Intenta ampliar la búsqueda o cambiar las entidades.</div>
    </div>
  `;
}

function renderDashboardEmpty() {
  const kpiEls = $$('.kpi-card__value');
  kpiEls.forEach(el => el.textContent = '—');
}

// ── KPIs ──────────────────────────────────────────────────────
function updateKPIs(results) {
  const total = results.length;
  const priority = results.filter(r => r.ioIES >= 80).length;
  const viable = results.filter(r => r.ioIES >= 65 && r.ioIES < 80).length;
  const closingSoon = results.filter(r => {
    const days = daysUntil(r.process.closingDate);
    return days !== null && days >= 0 && days <= 7;
  }).length;
  const avgBudget = results.length > 0
    ? results.reduce((sum, r) => sum + r.process.budget, 0) / results.length
    : 0;

  setKPI('kpi-total', total);
  setKPI('kpi-priority', priority);
  setKPI('kpi-viable', viable);
  setKPI('kpi-closing', closingSoon);
  setKPI('kpi-budget', formatCurrency(avgBudget));

  // Update sidebar badge
  const badge = $('#sidebar-badge-results');
  if (badge) badge.textContent = total;
}

function setKPI(id, value) {
  const el = $(`#${id}`);
  if (el) {
    el.textContent = typeof value === 'number' ? value.toLocaleString('es-CO') : value;
  }
}

// ── Detail Panel ──────────────────────────────────────────────
function openDetail(result) {
  state.selectedResult = result;
  const panel = $('#detail-panel');
  const backdrop = $('#detail-backdrop');

  if (!panel) return;

  renderDetailContent(result);
  panel.classList.add('open');
  if (backdrop) backdrop.classList.add('open');
  document.body.style.overflow = 'hidden';
}

function closeDetail() {
  const panel = $('#detail-panel');
  const backdrop = $('#detail-backdrop');

  if (panel) panel.classList.remove('open');
  if (backdrop) backdrop.classList.remove('open');
  document.body.style.overflow = '';
  state.selectedResult = null;
}

// Make closeDetail available globally for onclick
window.closeDetail = closeDetail;

function renderDetailContent(result) {
  const content = $('#detail-content');
  if (!content) return;

  const { process, ioIES, classification, matrix, explanation, strategy, barriers } = result;
  const timeline = buildTimeline(result, strategy?.strategy || 'A');

  content.innerHTML = `
    <!-- IO-IES Score -->
    <div class="card-glass--static" style="text-align:center; margin-bottom: var(--sp-6); background: ${classification.color}10; border-color: ${classification.color}30;">
      <div class="score-circle score-circle--lg" style="margin: 0 auto var(--sp-3);">
        <svg viewBox="0 0 100 100">
          <circle class="score-circle__bg" cx="50" cy="50" r="42" stroke-width="6"/>
          <circle class="score-circle__fill" cx="50" cy="50" r="42" stroke-width="6"
                  stroke="${classification.color}"
                  stroke-dasharray="${2 * Math.PI * 42}"
                  stroke-dashoffset="${2 * Math.PI * 42 - (ioIES / 100) * 2 * Math.PI * 42}"/>
        </svg>
        <span class="score-circle__value" style="color:${classification.color}">${ioIES}</span>
      </div>
      <div class="badge badge--${classification.badge}" style="font-size: var(--fs-sm);">${classification.label}</div>
    </div>

    <!-- Ficha Técnica -->
    <div class="detail-panel__section">
      <div class="detail-panel__section-title">📋 Ficha Técnica</div>
      <div class="ficha-grid">
        ${fichaItem('Entidad', process.entity)}
        ${fichaItem('Proceso', process.reference || process.id)}
        ${fichaItem('Modalidad', process.modality)}
        ${fichaItem('Estado', process.state)}
        ${fichaItem('Objeto contractual', process.name, true)}
        ${fichaItem('Presupuesto oficial', formatCurrencyFull(process.budget))}
        ${fichaItem('Fecha de publicación', formatDate(process.publishDate))}
        ${fichaItem('Fecha de cierre', formatDateTime(process.closingDate))}
        ${fichaItem('Plazo de ejecución', formatDuration(process.duration, process.durationUnit))}
        ${fichaItem('Lugar de ejecución', process.executionCity || 'No especificado')}
        ${fichaItem('UNSPSC', cleanUNSPSC(process.unspsc))}
        ${fichaItem('Tipo de contrato', process.contractType)}
      </div>
      ${process.url ? `<a href="${process.url}" target="_blank" rel="noopener" class="btn btn-secondary btn-sm" style="margin-top: var(--sp-3);">🔗 Ver en SECOP II</a>` : ''}
    </div>

    <!-- Matriz de Idoneidad -->
    <div class="detail-panel__section">
      <div class="detail-panel__section-title">📊 Matriz de Idoneidad para la IES</div>
      <div class="matrix-grid">
        ${matrix.map(m => `
          <div class="matrix-row">
            <div class="matrix-row__dimension">${m.dimension}</div>
            <div class="matrix-row__finding">${m.finding}</div>
            <div class="level level--${m.level.toLowerCase()}">
              <span class="level__dot"></span>
              ${m.level}
            </div>
          </div>
        `).join('')}
      </div>
    </div>

    <!-- Barreras de Participación -->
    ${barriers && barriers.length > 0 ? `
      <div class="detail-panel__section">
        <div class="detail-panel__section-title">🚧 Barreras de Participación</div>
        <div style="display:grid; gap: var(--sp-3);">
          ${barriers.map(b => `
            <div class="card-glass--static" style="padding: var(--sp-4); border-left: 3px solid ${b.severity === 'alta' ? 'var(--accent-rose)' : b.severity === 'media' ? 'var(--accent-amber)' : 'var(--accent-teal)'};">
              <div style="font-weight: var(--fw-semibold); margin-bottom: 4px;">${b.icon} ${b.title}</div>
              <div style="font-size: var(--fs-sm); color: var(--text-secondary);">${b.description}</div>
            </div>
          `).join('')}
        </div>
      </div>
    ` : ''}

    <!-- Estrategia -->
    ${strategy ? `
      <div class="detail-panel__section">
        <div class="detail-panel__section-title">🎯 Estrategia de Participación</div>
        <div class="decision-banner decision-banner--${strategy.strategy === 'A' ? 'participate' : strategy.strategy === 'E' ? 'reject' : 'alliance'}">
          <div class="decision-banner__icon">${strategy.icon}</div>
          <div class="decision-banner__content">
            <div class="decision-banner__title">Estrategia ${strategy.strategy}: ${strategy.label}</div>
            <div class="decision-banner__text">${strategy.justification}</div>
          </div>
        </div>
      </div>
    ` : ''}

    <!-- Plan de Acción -->
    ${strategy && strategy.actionPlan && strategy.actionPlan.length > 0 ? `
      <div class="detail-panel__section">
        <div class="detail-panel__section-title">📝 Plan de Acción</div>
        <div class="action-plan">
          ${strategy.actionPlan.map(a => `
            <div class="action-item">
              <div class="action-item__number">${a.number}</div>
              <div class="action-item__content">
                <div class="action-item__title">${a.title}</div>
                <div class="action-item__desc">${a.description}</div>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    ` : ''}

    <!-- Cronograma Regresivo -->
    ${timeline && timeline.length > 0 ? `
      <div class="detail-panel__section">
        <div class="detail-panel__section-title">📅 Cronograma Crítico</div>
        <div class="timeline-list">
          ${timeline.map(t => `
            <div class="timeline-item timeline-item--${t.isPast ? 'done' : t.isToday ? 'active' : 'pending'}">
              <div class="timeline-item__dot"></div>
              <div class="timeline-item__content">
                <div class="timeline-item__title">${t.milestone}</div>
                <div class="timeline-item__date">${t.date}</div>
                <div class="timeline-item__status" style="color: ${t.isPast ? 'var(--accent-emerald)' : t.isToday ? 'var(--accent-indigo)' : 'var(--text-muted)'};">
                  ${t.isPast ? '✓ Vencido' : t.isToday ? '● Hoy' : '○ Pendiente'}
                </div>
              </div>
            </div>
          `).join('')}
        </div>
      </div>
    ` : ''}

    <!-- Decisión Final -->
    <div class="detail-panel__section">
      <div class="detail-panel__section-title">✅ Decisión Recomendada</div>
      <div class="decision-banner decision-banner--${explanation.verdict.type}">
        <div class="decision-banner__icon">${explanation.verdict.icon}</div>
        <div class="decision-banner__content">
          <div class="decision-banner__title">${explanation.verdict.decision}</div>
          <div class="decision-banner__text">${explanation.verdict.text}</div>
        </div>
      </div>
    </div>

    <!-- Export -->
    <div style="display: flex; gap: var(--sp-3); margin-top: var(--sp-6);">
      <button class="btn btn-primary" onclick="window.__exportPDF()">📄 Exportar PDF</button>
      ${process.url ? `<a href="${process.url}" target="_blank" rel="noopener" class="btn btn-secondary">🔗 Abrir en SECOP II</a>` : ''}
    </div>
  `;

  // Export PDF handler
  window.__exportPDF = () => {
    exportDetailPDF(result);
    showToast('PDF generado', 'La ficha técnica se está descargando.', 'success');
  };
}

function fichaItem(label, value, full = false) {
  return `
    <div class="ficha-item ${full ? 'ficha-item--full' : ''}">
      <span class="ficha-item__label">${label}</span>
      <span class="ficha-item__value">${value || 'No disponible'}</span>
    </div>
  `;
}

// ── Loop Progress ─────────────────────────────────────────────
function updateLoopProgress(step, message = '') {
  const loopNames = {
    1: 'Definir', 2: 'Descubrir', 3: 'Filtrar', 4: 'Verificar',
    5: 'Evaluar', 6: 'Barreras', 7: 'Estrategia', 8: 'Priorizar', 9: 'Calidad',
  };

  const container = $('#loop-progress');
  if (!container) return;

  container.innerHTML = Object.entries(loopNames).map(([num, name]) => {
    const n = parseInt(num);
    const cls = n < step ? 'done' : n === step ? 'active' : '';
    return `
      <div class="loop-step ${cls}">
        ${n < step ? '✓' : n === step ? '●' : '○'} ${name}
      </div>
      ${n < 9 ? '<div class="loop-step__separator"></div>' : ''}
    `;
  }).join('');

  const msgEl = $('#loop-message');
  if (msgEl) msgEl.textContent = message;
}

// ── Loading ───────────────────────────────────────────────────
function showLoading(show) {
  const overlay = $('#loading-overlay');
  if (overlay) {
    overlay.style.display = show ? 'flex' : 'none';
  }
}

// ── Toast Notifications ───────────────────────────────────────
function showToast(title, message, type = 'info') {
  const container = $('#toast-container');
  if (!container) return;

  const icons = { success: '✅', warning: '⚠️', error: '❌', info: 'ℹ️' };

  const toast = document.createElement('div');
  toast.className = `toast toast--${type}`;
  toast.innerHTML = `
    <div class="toast__icon">${icons[type] || 'ℹ️'}</div>
    <div class="toast__content">
      <div class="toast__title">${title}</div>
      <div class="toast__message">${message}</div>
    </div>
  `;

  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 5000);
}

// ── Utilities ─────────────────────────────────────────────────
function delay(ms) {
  return new Promise(resolve => setTimeout(resolve, ms));
}
