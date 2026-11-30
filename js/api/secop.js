// ═══════════════════════════════════════════════════════════════
// SECOPP II — Cliente API SECOP II (datos.gov.co / SoDA)
// ═══════════════════════════════════════════════════════════════

const API_BASE = 'https://www.datos.gov.co/resource/p6dx-8zbt.json';
const DEFAULT_LIMIT = 50;
const MAX_LIMIT = 1000;
const CACHE_TTL = 15 * 60 * 1000; // 15 minutes
const RATE_LIMIT_MS = 600; // Minimum ms between requests

class SecopAPI {
  constructor() {
    this.cache = new Map();
    this.lastRequestTime = 0;
    this.requestQueue = [];
    this.isProcessing = false;
  }

  // ── Rate Limiting ──────────────────────────────────────
  async waitForRateLimit() {
    const now = Date.now();
    const timeSince = now - this.lastRequestTime;
    if (timeSince < RATE_LIMIT_MS) {
      await new Promise(resolve => setTimeout(resolve, RATE_LIMIT_MS - timeSince));
    }
    this.lastRequestTime = Date.now();
  }

  // ── Cache Management ───────────────────────────────────
  getCacheKey(url) {
    return url;
  }

  getCached(key) {
    const entry = this.cache.get(key);
    if (!entry) return null;
    if (Date.now() - entry.timestamp > CACHE_TTL) {
      this.cache.delete(key);
      return null;
    }
    return entry.data;
  }

  setCache(key, data) {
    this.cache.set(key, { data, timestamp: Date.now() });
  }

  clearCache() {
    this.cache.clear();
  }

  // ── Core Request ───────────────────────────────────────
  async request(params, options = {}) {
    const { bypassCache = false, signal } = options;
    const url = this.buildURL(params);
    const cacheKey = this.getCacheKey(url);

    // Check cache first
    if (!bypassCache) {
      const cached = this.getCached(cacheKey);
      if (cached) return { data: cached, fromCache: true };
    }

    await this.waitForRateLimit();

    try {
      const fetchOptions = { signal };
      const response = await fetch(url, fetchOptions);

      if (!response.ok) {
        throw new Error(`Error de la API SECOP II: ${response.status} ${response.statusText}`);
      }

      const data = await response.json();
      this.setCache(cacheKey, data);
      return { data, fromCache: false };

    } catch (error) {
      if (error.name === 'AbortError') {
        throw new Error('Búsqueda cancelada');
      }
      throw new Error(`Error al consultar SECOP II: ${error.message}`);
    }
  }

  // ── URL Builder ────────────────────────────────────────
  buildURL(params) {
    const url = new URL(API_BASE);

    if (params.$where) url.searchParams.set('$where', params.$where);
    if (params.$limit) url.searchParams.set('$limit', String(params.$limit));
    if (params.$offset) url.searchParams.set('$offset', String(params.$offset));
    if (params.$order) url.searchParams.set('$order', params.$order);
    if (params.$select) url.searchParams.set('$select', params.$select);
    if (params.$q) url.searchParams.set('$q', params.$q);

    return url.toString();
  }

  // ── Query Builders ─────────────────────────────────────

  /**
   * Search by entity name (supports LIKE queries)
   */
  async searchByEntity(entityTerm, options = {}) {
    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      state = null,
      dateFrom = null,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const conditions = [`upper(entidad) like upper('%${this.sanitize(entityTerm)}%')`];

    if (state) {
      conditions.push(`estado_del_procedimiento='${this.sanitize(state)}'`);
    }

    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del > '${dateFrom}'`);
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Search by multiple entity terms (OR logic)
   */
  async searchByEntities(entityTerms, options = {}) {
    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      state = null,
      dateFrom = null,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const entityConditions = entityTerms.map(
      term => `upper(entidad) like upper('%${this.sanitize(term)}%')`
    );

    const conditions = [`(${entityConditions.join(' OR ')})`];

    if (state) {
      conditions.push(`estado_del_procedimiento='${this.sanitize(state)}'`);
    }

    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del > '${dateFrom}'`);
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Search by UNSPSC code prefix
   */
  async searchByUNSPSC(codePrefix, options = {}) {
    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      state = null,
      dateFrom = null,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const conditions = [`codigo_principal_de_categoria like '%${this.sanitize(codePrefix)}%'`];

    if (state) {
      conditions.push(`estado_del_procedimiento='${this.sanitize(state)}'`);
    }

    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del > '${dateFrom}'`);
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Full-text search in procedure name and description
   */
  async searchByKeywords(keyword, options = {}) {
    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      state = null,
      entityTerms = null,
      dateFrom = null,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const conditions = [
      `(upper(nombre_del_procedimiento) like upper('%${this.sanitize(keyword)}%') OR upper(descripci_n_del_procedimiento) like upper('%${this.sanitize(keyword)}%'))`,
    ];

    if (entityTerms && entityTerms.length > 0) {
      const entityConds = entityTerms.map(
        t => `upper(entidad) like upper('%${this.sanitize(t)}%')`
      );
      conditions.push(`(${entityConds.join(' OR ')})`);
    }

    if (state) {
      conditions.push(`estado_del_procedimiento='${this.sanitize(state)}'`);
    }

    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del > '${dateFrom}'`);
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Search by modality
   */
  async searchByModality(modality, options = {}) {
    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      entityTerms = null,
      dateFrom = null,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const conditions = [`modalidad_de_contratacion='${this.sanitize(modality)}'`];

    if (entityTerms && entityTerms.length > 0) {
      const entityConds = entityTerms.map(
        t => `upper(entidad) like upper('%${this.sanitize(t)}%')`
      );
      conditions.push(`(${entityConds.join(' OR ')})`);
    }

    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del > '${dateFrom}'`);
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Advanced combined search
   */
  async advancedSearch(params = {}, options = {}) {
    const {
      entities = [],
      keywords = [],
      unspscPrefixes = [],
      modalities = [],
      states = [],
      dateFrom = null,
      dateTo = null,
      minBudget = null,
      maxBudget = null,
      contractTypes = [],
    } = params;

    const {
      limit = DEFAULT_LIMIT,
      offset = 0,
      orderBy = 'fecha_de_publicacion_del DESC',
      signal,
    } = options;

    const conditions = [];

    // Entity filter
    if (entities.length > 0) {
      const entityConds = entities.map(
        t => `upper(entidad) like upper('%${this.sanitize(t)}%')`
      );
      conditions.push(`(${entityConds.join(' OR ')})`);
    }

    // Keyword filter (in name or description)
    if (keywords.length > 0) {
      const kwConds = keywords.map(
        kw => `(upper(nombre_del_procedimiento) like upper('%${this.sanitize(kw)}%') OR upper(descripci_n_del_procedimiento) like upper('%${this.sanitize(kw)}%'))`
      );
      conditions.push(`(${kwConds.join(' OR ')})`);
    }

    // UNSPSC filter
    if (unspscPrefixes.length > 0) {
      const unspscConds = unspscPrefixes.map(
        p => `codigo_principal_de_categoria like '%${this.sanitize(p)}%'`
      );
      conditions.push(`(${unspscConds.join(' OR ')})`);
    }

    // Modality filter
    if (modalities.length > 0) {
      const modConds = modalities.map(
        m => `modalidad_de_contratacion='${this.sanitize(m)}'`
      );
      conditions.push(`(${modConds.join(' OR ')})`);
    }

    // State filter
    if (states.length > 0) {
      const stateConds = states.map(
        s => `estado_del_procedimiento='${this.sanitize(s)}'`
      );
      conditions.push(`(${stateConds.join(' OR ')})`);
    }

    // Date range
    if (dateFrom) {
      conditions.push(`fecha_de_publicacion_del >= '${dateFrom}'`);
    }
    if (dateTo) {
      conditions.push(`fecha_de_publicacion_del <= '${dateTo}'`);
    }

    // Budget range
    if (minBudget) {
      conditions.push(`precio_base >= '${minBudget}'`);
    }
    if (maxBudget) {
      conditions.push(`precio_base <= '${maxBudget}'`);
    }

    // Contract type
    if (contractTypes.length > 0) {
      const ctConds = contractTypes.map(
        ct => `tipo_de_contrato='${this.sanitize(ct)}'`
      );
      conditions.push(`(${ctConds.join(' OR ')})`);
    }

    if (conditions.length === 0) {
      throw new Error('Debe especificar al menos un criterio de búsqueda.');
    }

    return this.request({
      $where: conditions.join(' AND '),
      $limit: Math.min(limit, MAX_LIMIT),
      $offset: offset,
      $order: orderBy,
    }, { signal });
  }

  /**
   * Get all pages of results
   */
  async fetchAllPages(searchFn, options = {}) {
    const { maxResults = 500, signal } = options;
    const allResults = [];
    let offset = 0;
    const pageSize = Math.min(DEFAULT_LIMIT, maxResults);

    while (allResults.length < maxResults) {
      const { data } = await searchFn(pageSize, offset, signal);

      if (!data || data.length === 0) break;
      allResults.push(...data);
      offset += pageSize;

      if (data.length < pageSize) break;
    }

    return allResults.slice(0, maxResults);
  }

  // ── Sanitization ───────────────────────────────────────
  sanitize(str) {
    if (!str) return '';
    // Escape single quotes for SoDA queries
    return str.replace(/'/g, "''").replace(/[;\-\-]/g, '');
  }

  // ── Data Normalization ─────────────────────────────────
  normalizeProcess(raw) {
    return {
      id: raw.id_del_proceso || '',
      reference: raw.referencia_del_proceso || '',
      entity: raw.entidad || '',
      entityNit: raw.nit_entidad || '',
      entityDepartment: raw.departamento_entidad || '',
      entityCity: raw.ciudad_entidad || '',
      entityOrder: raw.ordenentidad || '',
      name: raw.nombre_del_procedimiento || '',
      description: raw.descripci_n_del_procedimiento || '',
      phase: raw.fase || '',
      publishDate: raw.fecha_de_publicacion_del || '',
      lastPublishDate: raw.fecha_de_ultima_publicaci || '',
      phaseDate: raw.fecha_de_publicacion_fase_3 || '',
      closingDate: raw.fecha_de_recepcion_de || '',
      openingDate: raw.fecha_de_apertura_de_respuesta || '',
      budget: parseFloat(raw.precio_base) || 0,
      modality: raw.modalidad_de_contratacion || '',
      modalityJustification: raw.justificaci_n_modalidad_de || '',
      duration: parseInt(raw.duracion) || 0,
      durationUnit: raw.unidad_de_duracion || '',
      executionCity: raw.ciudad_de_la_unidad_de || '',
      executionUnit: raw.nombre_de_la_unidad_de || '',
      state: raw.estado_del_procedimiento || '',
      stateId: raw.id_estado_del_procedimiento || '',
      openState: raw.estado_de_apertura_del_proceso || '',
      stateSummary: raw.estado_resumen || '',
      isAwarded: raw.adjudicado === 'Sí' || raw.adjudicado === 'Si',
      awardId: raw.id_adjudicacion || '',
      awardValue: parseFloat(raw.valor_total_adjudicacion) || 0,
      awardedTo: raw.nombre_del_proveedor || '',
      awardedNit: raw.nit_del_proveedor_adjudicado || '',
      contractType: raw.tipo_de_contrato || '',
      contractSubtype: raw.subtipo_de_contrato || '',
      unspsc: raw.codigo_principal_de_categoria || '',
      additionalCategories: raw.categorias_adicionales || '',
      url: raw.urlproceso?.url || '',
      entityCode: raw.codigo_entidad || '',
      ppi: raw.ppi || '',
      portfolioId: raw.id_del_portafolio || '',
      providersInvited: parseInt(raw.proveedores_invitados) || 0,
      responses: parseInt(raw.respuestas_al_procedimiento) || 0,
      views: parseInt(raw.visualizaciones_del) || 0,
      lots: parseInt(raw.numero_de_lotes) || 0,
      _raw: raw,
    };
  }

  normalizeResults(rawArray) {
    return (rawArray || []).map(item => this.normalizeProcess(item));
  }
}

// Singleton export
export const secopAPI = new SecopAPI();
export default secopAPI;
