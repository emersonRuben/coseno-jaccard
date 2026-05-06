/**
 * app.js — App controller: carga datos, navegacion, busqueda
 */
const BASE = '..';
let comentariosData = null;
let clusterInfo = null;
let vecinosData = null;

async function loadJSON(path) {
  const r = await fetch(path);
  if (!r.ok) throw new Error(`Error cargando ${path}: ${r.status}`);
  return r.json();
}
async function initIndex() {
  try {
    clusterInfo = await loadJSON(BASE+'/output/cluster_info.json');
    comentariosData = await loadJSON(BASE+'/output/comentarios.json');
    // Stats
    const totalComments = comentariosData.length;
    const totalClusters = clusterInfo.length;
    const canales = [...new Set(comentariosData.map(c=>c.canal))].length;
    document.getElementById('stat-comments').textContent = totalComments.toLocaleString();
    document.getElementById('stat-clusters').textContent = totalClusters;
    document.getElementById('stat-canales').textContent = canales;
    document.getElementById('stat-method').textContent = 'Jaccard';
    // Cluster grid
    renderClusterGrid(clusterInfo);
    // Global dendro
    const globalData = await loadJSON(BASE+'/output/dendrogramas/global.json');
    DendroRenderer.render('dendro-global', globalData, {
      onClick: (label) => {
        const cid = parseInt(label.replace('C',''));
        window.location.href = 'clusters/cluster_'+cid+'.html';
      }
    });
    // Search
    document.getElementById('search-input').addEventListener('input', async (e) => {
      const q = e.target.value.trim();
      if (q.length < 2) { document.getElementById('search-results').innerHTML=''; return; }
      if (!vecinosData) vecinosData = await loadJSON(BASE+'/output/vecinos.json');
      const results = VecinosPanel.search(q, vecinosData, 15);
      let html = '';
      results.forEach(r => {
        html += `<div class="comment-item" onclick="showVecino(${r.id})">
          <strong>#${r.id}</strong> [C${comentariosData[r.id]?.cluster}] ${escapeHtml(r.texto)}
        </div>`;
      });
      document.getElementById('search-results').innerHTML = html || '<p style="padding:1rem;color:var(--text-muted)">Sin resultados</p>';
    });
  } catch(e) {
    console.error(e);
    document.querySelector('.main').innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${e.message}. Ejecuta primero 02_clustering_dendrograma.py</p></div>`;
  }
}
function renderClusterGrid(info) {
  const grid = document.getElementById('cluster-grid');
  if (!grid) return;
  grid.innerHTML = info.map(c =>
    `<a class="cluster-card" href="clusters/cluster_${c.id}.html">
      <div class="cid">Cluster ${c.id}</div>
      <div class="csize">${c.size.toLocaleString()} comentarios</div>
    </a>`
  ).join('');
}
async function showVecino(id) {
  if (!vecinosData) vecinosData = await loadJSON(BASE+'/output/vecinos.json');
  VecinosPanel.show('vecinos-detail', id, vecinosData);
  document.getElementById('vecinos-detail').scrollIntoView({behavior:'smooth'});
}
async function initCluster(clusterId) {
  try {
    const data = await loadJSON(BASE+'/output/dendrogramas/clusters/cluster_'+clusterId+'.json');
    document.getElementById('cluster-title').textContent = `Cluster ${clusterId}`;
    document.getElementById('cluster-size').textContent = `${data.total_size.toLocaleString()} comentarios`;
    if(data.sampled) document.getElementById('cluster-sampled').textContent = `(muestra de ${data.n_leaves.toLocaleString()})`;
    DendroRenderer.render('dendro-local', data, {
      height: Math.max(500, data.n_leaves * 2),
      onClick: async (label, idx) => {
        const cid = data.comment_ids[idx];
        if(cid !== undefined) await showVecinoCluster(cid);
      }
    });
    // Comment list
    const comentarios = await loadJSON(BASE+'/output/comentarios.json');
    const filtered = comentarios.filter(c => c.cluster === clusterId);
    const list = document.getElementById('comment-list');
    list.innerHTML = filtered.slice(0,200).map(c =>
      `<div class="comment-item" onclick="showVecinoCluster(${c.id})">
        <strong>#${c.id}</strong> ${escapeHtml(c.texto.slice(0,100))}
      </div>`
    ).join('');
    if(filtered.length>200) list.innerHTML += `<p style="padding:0.5rem;color:var(--text-muted)">... y ${filtered.length-200} más</p>`;
  } catch(e) {
    console.error(e);
    document.querySelector('.main').innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${e.message}</p></div>`;
  }
}
async function showVecinoCluster(id) {
  if (!vecinosData) vecinosData = await loadJSON(BASE+'/output/vecinos.json');
  VecinosPanel.show('vecinos-detail', id, vecinosData);
}
async function initGlobal() {
  try {
    const data = await loadJSON(BASE+'/output/dendrogramas/global.json');
    DendroRenderer.render('dendro-global-full', data, {
      height: 800,
      onClick: (label) => {
        const cid = parseInt(label.replace('C',''));
        window.location.href = '../clusters/cluster_'+cid+'.html';
      }
    });
  } catch(e) {
    document.querySelector('.main').innerHTML = `<div class="card"><p style="color:var(--danger)">Error: ${e.message}</p></div>`;
  }
}
