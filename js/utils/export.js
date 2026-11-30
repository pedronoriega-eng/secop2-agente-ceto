// ═══════════════════════════════════════════════════════════════
// SECOPP II — Exportación CSV y PDF
// ═══════════════════════════════════════════════════════════════

import { formatCurrencyFull, formatDate, formatDateShort } from './formatter.js';

/**
 * Exporta el ranking TOP de oportunidades a CSV
 */
export function exportRankingCSV(evaluatedResults) {
  const headers = [
    'Ranking', 'Entidad', 'Proceso', 'Objeto', 'Presupuesto',
    'Fecha Cierre', 'IO-IES', 'Clasificación', 'Estrategia', 'Modalidad',
    'Estado', 'UNSPSC', 'URL SECOP II',
  ];

  const rows = evaluatedResults.map((r, i) => [
    i + 1,
    `"${(r.process.entity || '').replace(/"/g, '""')}"`,
    `"${(r.process.reference || r.process.id || '').replace(/"/g, '""')}"`,
    `"${(r.process.name || '').replace(/"/g, '""')}"`,
    r.process.budget || 0,
    r.process.closingDate ? formatDateShort(r.process.closingDate) : 'N/D',
    r.ioIES,
    `"${r.classification.label}"`,
    `"${r.strategy?.label || 'N/D'}"`,
    `"${(r.process.modality || '').replace(/"/g, '""')}"`,
    `"${(r.process.state || '').replace(/"/g, '""')}"`,
    `"${(r.process.unspsc || '').replace(/"/g, '""')}"`,
    `"${(r.process.url || '').replace(/"/g, '""')}"`,
  ]);

  const csv = [headers.join(','), ...rows.map(r => r.join(','))].join('\n');
  downloadFile(csv, `SECOPP_II_Ranking_${getDateStr()}.csv`, 'text/csv;charset=utf-8;');
}

/**
 * Exporta una ficha técnica completa a PDF (via html2pdf.js)
 */
export async function exportDetailPDF(evaluation) {
  const { process, ioIES, classification, matrix, explanation } = evaluation;
  const strategy = evaluation.strategy || {};
  const barriers = evaluation.barriers || [];

  const html = `
    <div style="font-family: 'Inter', Arial, sans-serif; color: #1a1a2e; padding: 30px; max-width: 800px;">
      <div style="text-align: center; margin-bottom: 30px;">
        <h1 style="color: #6366f1; margin: 0; font-size: 20px;">SECOPP II — Ficha de Oportunidad</h1>
        <p style="color: #666; font-size: 12px; margin: 5px 0;">Sistema de Inteligencia para Contratación Pública IES</p>
        <p style="color: #999; font-size: 11px;">Generado: ${new Date().toLocaleDateString('es-CO', { year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit' })}</p>
      </div>

      <div style="background: ${classification.color}15; border: 1px solid ${classification.color}40; border-radius: 8px; padding: 15px; margin-bottom: 20px; text-align: center;">
        <span style="font-size: 28px; font-weight: 800; color: ${classification.color};">${ioIES}</span>
        <span style="font-size: 14px; color: ${classification.color};">/100</span>
        <div style="font-size: 12px; font-weight: 600; color: ${classification.color}; margin-top: 4px;">${classification.label}</div>
      </div>

      <h2 style="color: #1a1a2e; font-size: 16px; border-bottom: 2px solid #6366f1; padding-bottom: 6px;">📋 FICHA TÉCNICA</h2>
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px; font-size: 12px;">
        ${fichaRow('Entidad', process.entity)}
        ${fichaRow('Proceso', process.reference || process.id)}
        ${fichaRow('Modalidad', process.modality)}
        ${fichaRow('Estado', process.state)}
        ${fichaRow('Objeto contractual', process.name)}
        ${fichaRow('Presupuesto oficial', formatCurrencyFull(process.budget))}
        ${fichaRow('Fecha de publicación', formatDate(process.publishDate))}
        ${fichaRow('Fecha de cierre', formatDate(process.closingDate))}
        ${fichaRow('Plazo de ejecución', `${process.duration} ${process.durationUnit}`)}
        ${fichaRow('Lugar de ejecución', process.executionCity || 'No especificado')}
        ${fichaRow('UNSPSC', process.unspsc)}
        ${fichaRow('Fuente oficial', process.url || 'No disponible')}
      </table>

      <h2 style="color: #1a1a2e; font-size: 16px; border-bottom: 2px solid #6366f1; padding-bottom: 6px;">📊 MATRIZ DE IDONEIDAD</h2>
      <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px; font-size: 11px;">
        <tr style="background: #f0f0f8;">
          <th style="padding: 6px 10px; text-align: left; border: 1px solid #ddd;">Dimensión</th>
          <th style="padding: 6px 10px; text-align: left; border: 1px solid #ddd;">Hallazgo</th>
          <th style="padding: 6px 10px; text-align: center; border: 1px solid #ddd;">Nivel</th>
        </tr>
        ${matrix.map(m => `
          <tr>
            <td style="padding: 6px 10px; border: 1px solid #eee; font-weight: 500;">${m.dimension}</td>
            <td style="padding: 6px 10px; border: 1px solid #eee; color: #555;">${m.finding}</td>
            <td style="padding: 6px 10px; border: 1px solid #eee; text-align: center; font-weight: 600; color: ${m.level === 'Alto' ? '#10b981' : m.level === 'Medio' ? '#f59e0b' : '#ef4444'};">${m.level}</td>
          </tr>
        `).join('')}
      </table>

      <h2 style="color: #1a1a2e; font-size: 16px; border-bottom: 2px solid #6366f1; padding-bottom: 6px;">🎯 ANÁLISIS ESTRATÉGICO</h2>
      <div style="font-size: 12px; margin-bottom: 20px;">
        ${explanation.strengths.length > 0 ? `<p><strong>Fortalezas:</strong> ${explanation.strengths.join(', ')}</p>` : ''}
        ${explanation.weaknesses.length > 0 ? `<p><strong>Debilidades:</strong> ${explanation.weaknesses.join(', ')}</p>` : ''}
        ${explanation.recommendations.length > 0 ? `<p><strong>Recomendaciones:</strong></p><ul>${explanation.recommendations.map(r => `<li>${r}</li>`).join('')}</ul>` : ''}
      </div>

      <h2 style="color: #1a1a2e; font-size: 16px; border-bottom: 2px solid #6366f1; padding-bottom: 6px;">✅ DECISIÓN RECOMENDADA</h2>
      <div style="background: ${classification.color}10; border: 1px solid ${classification.color}30; border-radius: 8px; padding: 15px; margin-bottom: 20px;">
        <p style="font-size: 16px; font-weight: 700; margin: 0 0 6px 0;">${explanation.verdict.icon} ${explanation.verdict.decision}</p>
        <p style="font-size: 12px; color: #555; margin: 0;">${explanation.verdict.text}</p>
      </div>

      <div style="text-align: center; margin-top: 30px; padding-top: 15px; border-top: 1px solid #ddd;">
        <p style="font-size: 10px; color: #999;">SECOPP II — Sistema de Inteligencia para Contratación Pública IES Colombia</p>
        <p style="font-size: 10px; color: #999;">Este documento es una herramienta de apoyo a la decisión. Toda información debe verificarse con fuentes oficiales.</p>
      </div>
    </div>
  `;

  // Use html2pdf.js if available
  if (typeof html2pdf !== 'undefined') {
    const element = document.createElement('div');
    element.innerHTML = html;
    document.body.appendChild(element);

    try {
      await html2pdf().set({
        margin: 10,
        filename: `SECOPP_II_Ficha_${process.reference || process.id}_${getDateStr()}.pdf`,
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2 },
        jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' },
      }).from(element).save();
    } finally {
      document.body.removeChild(element);
    }
  } else {
    // Fallback: open in new window for printing
    const win = window.open('', '_blank');
    win.document.write(`<html><head><title>Ficha SECOPP II</title></head><body>${html}</body></html>`);
    win.document.close();
    win.print();
  }
}

function fichaRow(label, value) {
  return `
    <tr>
      <td style="padding: 6px 10px; border: 1px solid #eee; font-weight: 600; width: 180px; background: #f8f8fc;">${label}</td>
      <td style="padding: 6px 10px; border: 1px solid #eee;">${value || 'No disponible'}</td>
    </tr>
  `;
}

function downloadFile(content, filename, type) {
  const blob = new Blob(['\ufeff' + content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

function getDateStr() {
  return new Date().toISOString().split('T')[0];
}

export default { exportRankingCSV, exportDetailPDF };
