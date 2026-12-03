let THREE = null;
try {
  THREE = await import('https://cdn.jsdelivr.net/npm/three@0.172.0/build/three.module.js');
} catch {
  // Gradient CSS menjadi fallback visual bila CDN atau WebGL tidak tersedia.
}

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const canvas = document.getElementById('hero-canvas');

function initHeroScene() {
  if (!canvas || !THREE || reducedMotion || !window.WebGLRenderingContext) return;
  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true, powerPreference: 'low-power' });
  } catch { return; }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.5));
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, 0.1, 100);
  camera.position.set(0, 7, 18);
  const group = new THREE.Group();
  scene.add(group);
  const columns = 17;
  const rows = 13;
  const geometry = new THREE.BoxGeometry(0.25, 1, 0.25);
  const material = new THREE.MeshStandardMaterial({ color: 0x7395ef, roughness: 0.42, metalness: 0.16, transparent: true, opacity: 0.85 });
  const accent = new THREE.MeshStandardMaterial({ color: 0x5ce3dc, roughness: 0.4, metalness: 0.15, transparent: true, opacity: 0.9 });
  const bars = [];
  for (let x = 0; x < columns; x += 1) {
    for (let z = 0; z < rows; z += 1) {
      const mesh = new THREE.Mesh(geometry, (x + z) % 7 === 0 ? accent : material);
      mesh.position.set((x - columns / 2) * 0.48, 0, (z - rows / 2) * 0.48);
      group.add(mesh);
      bars.push({ mesh, x, z, phase: Math.random() * Math.PI * 2 });
    }
  }
  group.rotation.x = -0.68;
  group.rotation.z = -0.08;
  scene.add(new THREE.HemisphereLight(0xa8c3ff, 0x101522, 2.1));
  const point = new THREE.PointLight(0x5ce3dc, 36, 30);
  point.position.set(2, 8, 6);
  scene.add(point);
  let pointerX = 0;
  let pointerY = 0;
  let frameId = 0;
  let visible = true;
  let startTime = performance.now();
  const resize = () => {
    const bounds = canvas.getBoundingClientRect();
    if (!bounds.width || !bounds.height) return;
    renderer.setSize(bounds.width, bounds.height, false);
    camera.aspect = bounds.width / bounds.height;
    camera.updateProjectionMatrix();
  };
  const render = (now) => {
    if (!visible || document.hidden) return;
    const seconds = (now - startTime) / 1000;
    bars.forEach(({ mesh, x, z, phase }) => {
      const wave = Math.sin(x * 0.34 + seconds * 0.8 + phase * 0.14) * 0.5
        + Math.cos(z * 0.4 - seconds * 0.56) * 0.34;
      const height = 0.42 + (wave + 0.9) * 0.7;
      mesh.scale.y = height;
      mesh.position.y = height * 0.5 - 0.12;
    });
    group.rotation.y += (pointerX * 0.12 - group.rotation.y) * 0.018;
    group.rotation.x += (-0.68 + pointerY * 0.045 - group.rotation.x) * 0.018;
    renderer.render(scene, camera);
    frameId = requestAnimationFrame(render);
  };
  canvas.parentElement.addEventListener('pointermove', (event) => {
    const rect = canvas.getBoundingClientRect();
    pointerX = (event.clientX - rect.left) / rect.width - 0.5;
    pointerY = (event.clientY - rect.top) / rect.height - 0.5;
  }, { passive: true });
  const observer = new ResizeObserver(resize);
  observer.observe(canvas.parentElement);
  document.addEventListener('visibilitychange', () => {
    visible = !document.hidden;
    if (visible && !frameId) { startTime = performance.now(); frameId = requestAnimationFrame(render); }
    if (!visible) { cancelAnimationFrame(frameId); frameId = 0; }
  });
  resize();
  frameId = requestAnimationFrame(render);
}

function chartOptions() {
  return {
    responsive: true, maintainAspectRatio: false,
    animation: reducedMotion ? false : { duration: 850, easing: 'easeOutQuart' },
    interaction: { intersect: false, mode: 'index' },
    plugins: { legend: { display: false }, tooltip: {
      backgroundColor: '#101827', borderColor: '#64799d55', borderWidth: 1, titleColor: '#e5ecf8', bodyColor: '#acbad2',
      padding: 11, displayColors: true,
    } },
    scales: {
      x: { grid: { display: false }, border: { display: false }, ticks: { color: '#68758e', maxTicksLimit: 7, font: { family: 'DM Mono', size: 12 } } },
      y: { grid: { color: '#9aa9d20d' }, border: { display: false }, ticks: { color: '#68758e', maxTicksLimit: 5, font: { family: 'DM Mono', size: 12 }, callback: (value) => `$${(Number(value) / 1000000).toFixed(1)}m` } },
    },
  };
}

async function renderModelCharts() {
  try {
    const response = await fetch('/api/model-info');
    if (!response.ok) throw new Error('Model metadata is unavailable.');
    const info = await response.json();
    const trendCanvas = document.getElementById('trend-chart');
    if (trendCanvas && window.Chart) {
      const trend = info.dataset_summary.weekly_trend;
      new Chart(trendCanvas, { type: 'line', data: { labels: trend.map((row) => row.date), datasets: [{
        data: trend.map((row) => row.mean_sales), borderColor: '#5ce3dc', backgroundColor: (context) => {
          const { chart } = context; const area = chart.chartArea;
          if (!area) return 'rgba(92,227,220,.08)';
          const gradient = chart.ctx.createLinearGradient(0, area.top, 0, area.bottom);
          gradient.addColorStop(0, 'rgba(92,227,220,.2)'); gradient.addColorStop(1, 'rgba(92,227,220,0)'); return gradient;
        }, fill: true, tension: 0.32, pointRadius: 0, pointHoverRadius: 4, borderWidth: 1.6,
      }] }, options: chartOptions() });
    } else if (trendCanvas) {
      window.renderFallbackChart(trendCanvas, info.dataset_summary.weekly_trend.map((row) => row.date),
        [{ data: info.dataset_summary.weekly_trend.map((row) => row.mean_sales), borderColor: '#5ce3dc' }]);
    }
    const evalCanvas = document.getElementById('evaluation-chart');
    if (evalCanvas) {
      const groups = new Map();
      info.eval_plot_data.forEach((item) => {
        const group = groups.get(item.date) || { date: item.date, actual: 0, predicted: 0, count: 0 };
        group.actual += item.actual;
        group.predicted += item.predicted;
        group.count += 1;
        groups.set(item.date, group);
      });
      const rows = [...groups.values()].map((row) => ({ date: row.date, actual: row.actual / row.count, predicted: row.predicted / row.count }));
      if (!window.Chart) {
        window.renderFallbackChart(evalCanvas, rows.map((row) => row.date), [
          { data: rows.map((row) => row.actual), borderColor: '#5ce3dc' },
          { data: rows.map((row) => row.predicted), borderColor: '#a48dff', borderDash: [4, 4] },
        ]);
      } else {
        new Chart(evalCanvas, { type: 'line', data: { labels: rows.map((row) => row.date), datasets: [
          { label: 'Actual', data: rows.map((row) => row.actual), borderColor: '#5ce3dc', backgroundColor: '#5ce3dc', tension: 0.28, pointRadius: 0, borderWidth: 1.7 },
          { label: 'Predicted', data: rows.map((row) => row.predicted), borderColor: '#a48dff', backgroundColor: '#a48dff', tension: 0.28, pointRadius: 0, borderWidth: 1.7, borderDash: [4, 4] },
      ] }, options: { ...chartOptions(), plugins: { ...chartOptions().plugins, legend: { display: true, position: 'bottom', labels: { color: '#8d9ab0', boxWidth: 12, boxHeight: 3, usePointStyle: true, font: { size: 12 } } } } } });
      }
    }
  } catch (error) { console.error('RetailCast charts could not load:', error); }
}

initHeroScene();
renderModelCharts();
