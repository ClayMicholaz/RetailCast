window.showToast = (message, kind = 'success') => {
  const region = document.getElementById('toast-region');
  if (!region) return;
  const toast = document.createElement('div');
  toast.className = `toast${kind === 'error' ? ' error' : ''}`;
  const icon = document.createElement('i');
  icon.textContent = kind === 'error' ? '!' : '✓';
  const text = document.createElement('span');
  text.textContent = message;
  toast.append(icon, text);
  region.append(toast);
  window.setTimeout(() => toast.remove(), 3800);
};

window.readApiError = async (response) => {
  let body;
  try { body = await response.json(); } catch { return `Permintaan gagal (${response.status}).`; }
  const error = body?.error;
  if (error?.details?.length) return error.details.map((item) => `${item.field}: ${item.message}`).join(' · ');
  return error?.message || body?.detail || `Permintaan gagal (${response.status}).`;
};

window.formatUsd = (value, decimals = 0) => new Intl.NumberFormat('en-US', {
  style: 'currency', currency: 'USD', maximumFractionDigits: decimals, minimumFractionDigits: decimals,
}).format(Number(value) || 0);

window.aggregateByKey = (rows, key, value) => {
  const buckets = new Map();
  rows.forEach((row) => {
    const label = row[key];
    if (!buckets.has(label)) buckets.set(label, []);
    buckets.get(label).push(Number(row[value]));
  });
  return [...buckets.entries()].map(([label, values]) => ({
    label, value: values.reduce((sum, number) => sum + number, 0) / values.length,
  }));
};

window.renderFallbackChart = (canvas, labels, datasets, kind = 'line') => {
  if (!canvas || !labels.length) return;
  // SVG sederhana menjaga informasi grafik tetap terlihat saat CDN sedang offline.
  const namespace = 'http://www.w3.org/2000/svg';
  const width = 680;
  const height = 270;
  const margin = { top: 12, right: 14, bottom: 35, left: 58 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const values = datasets.flatMap((dataset) => dataset.data.map(Number)).filter(Number.isFinite);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || Math.abs(max) * 0.1 || 1;
  const svg = document.createElementNS(namespace, 'svg');
  svg.setAttribute('viewBox', `0 0 ${width} ${height}`);
  svg.setAttribute('class', 'fallback-chart');
  svg.setAttribute('role', 'img');
  svg.setAttribute('aria-label', canvas.getAttribute('aria-label') || 'Data grafik');
  const add = (tag, attrs, text = '') => {
    const element = document.createElementNS(namespace, tag);
    Object.entries(attrs).forEach(([key, value]) => element.setAttribute(key, String(value)));
    if (text) element.textContent = text;
    svg.append(element);
    return element;
  };
  const y = (value) => margin.top + (max - Number(value)) / span * plotHeight;
  for (let tick = 0; tick <= 4; tick += 1) {
    const value = min + span * (tick / 4);
    const position = y(value);
    add('line', { x1: margin.left, x2: width - margin.right, y1: position, y2: position, stroke: '#9aa9d21a', 'stroke-width': 1 });
    add('text', { x: margin.left - 8, y: position + 3, fill: '#74819a', 'font-size': 18, 'font-family': 'DM Mono', 'text-anchor': 'end' }, `$${(value / 1000000).toFixed(1)}m`);
  }
  const step = labels.length > 1 ? plotWidth / (labels.length - 1) : plotWidth;
  const labelStride = Math.max(1, Math.ceil(labels.length / 6));
  labels.forEach((label, index) => {
    if (index % labelStride !== 0 && index !== labels.length - 1) return;
    const x = margin.left + index * step;
    add('text', { x, y: height - 9, fill: '#74819a', 'font-size': 18, 'font-family': 'DM Mono', 'text-anchor': 'middle' }, String(label).slice(2));
  });
  datasets.forEach((dataset, datasetIndex) => {
    const color = dataset.borderColor || dataset.backgroundColor || '#6f9dff';
    if (kind === 'bar') {
      const barStep = plotWidth / Math.max(labels.length, 1);
      dataset.data.forEach((value, index) => {
        const barHeight = Math.max(1, margin.top + plotHeight - y(value));
        add('rect', { x: margin.left + index * barStep + barStep * 0.18, y: y(value), width: barStep * 0.64, height: barHeight, rx: 3, fill: color, opacity: 0.78 });
      });
      return;
    }
    const points = dataset.data.map((value, index) => `${margin.left + index * step},${y(value)}`).join(' ');
    add('polyline', { points, fill: 'none', stroke: color, 'stroke-width': 2, 'stroke-linejoin': 'round', 'stroke-linecap': 'round', ...(dataset.borderDash ? { 'stroke-dasharray': '5 5' } : {}) });
  });
  canvas.replaceWith(svg);
};

const storedToast = sessionStorage.getItem('retailcast-toast');
if (storedToast) {
  sessionStorage.removeItem('retailcast-toast');
  window.showToast(storedToast, 'success');
}
