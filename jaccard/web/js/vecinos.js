/**
 * vecinos.js — Panel de vecinos más cercanos
 */
const VecinosPanel = {
  data: null,
  async load(basePath) {
    if (this.data) return this.data;
    const res = await fetch(basePath + '/output/vecinos.json');
    this.data = await res.json();
    return this.data;
  },
  show(containerId, commentId, vecinosData) {
    const c = document.getElementById(containerId);
    if (!c) return;
    const item = vecinosData.find(v => v.id === commentId);
    if (!item) { c.innerHTML = '<p class="text-muted">Comentario no encontrado</p>'; return; }
    let html = `<div class="vecinos-panel">
      <div class="card-title">Vecinos más cercanos <span class="badge">k=${item.vecinos.length}</span></div>
      <div style="padding:0.5rem;background:var(--bg-glass);border-radius:var(--radius-sm);margin-bottom:1rem;font-size:0.85rem;border-left:3px solid var(--accent)">
        <strong>#${item.id}</strong>: ${escapeHtml(item.texto)}
      </div>`;
    item.vecinos.forEach(v => {
      html += `<div class="vecino-item">
        <span><strong>#${v.id}</strong> ${escapeHtml(v.texto)}</span>
        <span class="dist">${v.distancia.toFixed(4)}</span>
      </div>`;
    });
    html += '</div>';
    c.innerHTML = html;
  },
  search(query, vecinosData, limit=20) {
    const q = query.toLowerCase();
    return vecinosData.filter(v => v.texto.toLowerCase().includes(q)).slice(0, limit);
  }
};
function escapeHtml(t) {
  const d = document.createElement('div'); d.textContent = t; return d.innerHTML;
}
