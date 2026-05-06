/**
 * dendrogram.js — Motor D3 para dendrogramas con zoom semántico horizontal
 * - Zoom solo horizontal (scroll) → el eje Y NUNCA se mueve
 * - Pan deshabilitado → ejes siempre alineados
 * - Etiquetas se muestran/ocultan progresivamente según espacio disponible
 */
const DendroRenderer = {
  render(containerId, data, opts = {}) {
    const container = document.getElementById(containerId);
    if (!container || !data || !data.icoord) {
      container.innerHTML = '<p style="color:#94a3b8;text-align:center;padding:2rem">Sin datos de dendrograma</p>';
      return;
    }
    container.innerHTML = '';
    const { icoord, dcoord, labels } = data;
    const onClick = opts.onClick || null;
    const W = opts.width || container.clientWidth || 1200;
    const nLeaves = labels.length;
    const H = opts.height || Math.max(500, Math.min(1200, nLeaves * 3 + 120));

    // ─── Data bounds ───
    let xMin = Infinity, xMax = -Infinity, yMax = -Infinity;
    for (let i = 0; i < icoord.length; i++) {
      for (let j = 0; j < 4; j++) {
        xMin = Math.min(xMin, icoord[i][j]);
        xMax = Math.max(xMax, icoord[i][j]);
        yMax = Math.max(yMax, dcoord[i][j]);
      }
    }

    const pad = { top: 20, right: 40, bottom: 120, left: 60 };
    const iW = W - pad.left - pad.right;
    const iH = H - pad.top - pad.bottom;

    // ─── Scales ───
    // sxBase: referencia original para rescaleX
    // sx:     escala activa (se actualiza con zoom)
    // sy:     FIJA, nunca cambia
    const sxBase = d3.scaleLinear().domain([xMin, xMax]).range([0, iW]);
    let sx = sxBase.copy();
    const sy = d3.scaleLinear().domain([0, yMax * 1.05]).range([iH, 0]);

    // Precomputar coordenada X en espacio de datos para cada hoja
    const leafPixelStep = iW / nLeaves;
    const leafDataX = labels.map((_, i) => sxBase.invert(leafPixelStep * i + leafPixelStep / 2));

    // ─── SVG ───
    const svg = d3.select(container).append('svg')
      .attr('width', W).attr('height', H)
      .style('background', 'transparent')
      .style('display', 'block');

    // Clip — recorta contenido al area interna
    svg.append('defs').append('clipPath').attr('id', 'clip-' + containerId)
      .append('rect').attr('width', iW).attr('height', iH + pad.bottom).attr('x', 0).attr('y', 0);

    const gRoot = svg.append('g').attr('transform', `translate(${pad.left},${pad.top})`);
    const gClip = gRoot.append('g').attr('clip-path', `url(#clip-${containerId})`);

    // ─── Y Axis (estático, nunca se mueve) ───
    const yAxisGen = d3.axisLeft(sy).ticks(6).tickSize(-iW);
    const gAxis = gRoot.append('g');
    function styleAxis() {
      gAxis.call(yAxisGen);
      gAxis.selectAll('text').attr('fill', '#64748b').attr('font-size', '10px');
      gAxis.selectAll('.domain').attr('stroke', '#1e293b');
      gAxis.selectAll('.tick line').attr('stroke', 'rgba(255,255,255,0.04)');
    }
    styleAxis();

    // ─── Colors ───
    const colors = [
      '#6366f1','#10b981','#f59e0b','#ef4444','#8b5cf6',
      '#06b6d4','#f97316','#ec4899','#14b8a6','#a855f7'
    ];

    // ─── Links (paths) ───
    const pathEls = [];
    for (let i = 0; i < icoord.length; i++) {
      const el = gClip.append('path')
        .attr('fill', 'none')
        .attr('stroke', colors[i % colors.length])
        .attr('stroke-width', 1.5)
        .attr('opacity', 0.75);
      pathEls.push(el);
    }

    // ─── Leaf groups ───
    const baseFontSize = nLeaves > 100 ? 7 : (nLeaves > 40 ? 9 : 10);
    const gLabels = gClip.append('g').attr('class', 'leaf-labels');
    const leafEls = [];

    labels.forEach((lbl, i) => {
      const g = gLabels.append('g')
        .attr('data-idx', i)
        .style('cursor', onClick ? 'pointer' : 'default');

      g.append('circle')
        .attr('r', nLeaves > 100 ? 3 : 4)
        .attr('fill', colors[i % colors.length])
        .attr('opacity', 0.85);

      const displayLabel = lbl.length > 20 ? lbl.slice(0, 17) + '…' : lbl;
      g.append('text')
        .attr('x', 0).attr('y', 8)
        .attr('text-anchor', 'end')
        .attr('transform', 'rotate(-65)')
        .attr('fill', '#94a3b8')
        .attr('font-size', baseFontSize + 'px')
        .attr('font-family', 'Inter, sans-serif')
        .text(displayLabel);

      g.append('title').text(lbl);

      g.on('mouseenter', function() {
        d3.select(this).select('circle')
          .transition().duration(120).attr('r', nLeaves > 100 ? 5 : 7).attr('opacity', 1);
        d3.select(this).select('text')
          .transition().duration(120).attr('fill', '#e2e8f0').attr('font-weight', '600');
      }).on('mouseleave', function() {
        d3.select(this).select('circle')
          .transition().duration(120).attr('r', nLeaves > 100 ? 3 : 4).attr('opacity', 0.85);
        d3.select(this).select('text')
          .transition().duration(120).attr('fill', '#94a3b8').attr('font-weight', 'normal');
      });

      if (onClick) {
        g.on('click', () => onClick(lbl, i));
      }

      leafEls.push(g);
    });

    // ─── Redraw: actualiza posiciones usando sx actual (Y fijo) ───
    function redraw() {
      for (let i = 0; i < icoord.length; i++) {
        const ic = icoord[i], dc = dcoord[i];
        pathEls[i].attr('d',
          `M${sx(ic[0])},${sy(dc[0])} L${sx(ic[1])},${sy(dc[1])} L${sx(ic[2])},${sy(dc[2])} L${sx(ic[3])},${sy(dc[3])}`
        );
      }
      leafEls.forEach((g, i) => {
        g.attr('transform', `translate(${sx(leafDataX[i])},${iH})`);
      });
    }

    // Dibujo inicial
    redraw();

    // ─── Label visibility por espacio ───
    function updateLabelVisibility(k) {
      const pxPerLabel = leafPixelStep * k;
      const minPx = 18;
      leafEls.forEach((g, i) => {
        const textEl = g.select('text');
        if (pxPerLabel >= minPx) {
          textEl.attr('opacity', 1);
        } else {
          const nth = Math.ceil(minPx / pxPerLabel);
          textEl.attr('opacity', (i % nth === 0) ? 1 : 0);
        }
      });
    }
    updateLabelVisibility(1);

    // ─── Zoom (solo horizontal, sin pan) ───
    const zoom = d3.zoom()
      .scaleExtent([1, 30])
      .filter((e) => e.type === 'wheel' || e.type === 'dblclick')
      .on('zoom', (e) => {
        // rescaleX: zoom horizontal centrado en puntero, Y intacto
        sx = e.transform.rescaleX(sxBase);
        redraw();
        updateLabelVisibility(e.transform.k);
      });

    svg.call(zoom);

    // ─── Reset zoom ───
    d3.select(container).append('button')
      .attr('class', 'btn')
      .style('position', 'absolute')
      .style('top', '8px').style('right', '8px')
      .style('font-size', '0.75rem').style('padding', '0.3rem 0.7rem')
      .style('z-index', '10')
      .text('⟳ Reset Zoom')
      .on('click', () => {
        svg.transition().duration(500).call(zoom.transform, d3.zoomIdentity);
      });

    // Hint
    d3.select(container).append('div')
      .style('position', 'absolute')
      .style('bottom', '6px').style('left', '12px')
      .style('font-size', '0.7rem').style('color', '#475569')
      .style('pointer-events', 'none')
      .text('Scroll para zoom horizontal • Click en cluster para drill-down');

    return svg.node();
  }
};
