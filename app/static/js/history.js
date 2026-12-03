const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const rawData = document.getElementById('history-chart-data');
let chartRows = [];
try { chartRows = JSON.parse(rawData?.textContent || '[]'); } catch { chartRows = []; }

if (chartRows.length) {
  const common = {
    responsive: true, maintainAspectRatio: false,
    animation: reducedMotion ? false : { duration: 650 },
    plugins: { legend: { display: false }, tooltip: { backgroundColor: '#101827', borderColor: '#64799d55', borderWidth: 1, titleColor: '#e5ecf8', bodyColor: '#acbad2', padding: 10 } },
    scales: {
      x: { grid: { display: false }, border: { display: false }, ticks: { color: '#68758e', maxTicksLimit: 6, font: { family: 'DM Mono', size: 12 } } },
      y: { grid: { color: '#9aa9d20d' }, border: { display: false }, ticks: { color: '#68758e', maxTicksLimit: 4, font: { family: 'DM Mono', size: 12 }, callback: (value) => `$${(Number(value) / 1000000).toFixed(1)}m` } },
    },
  };
  const byDate = window.aggregateByKey(chartRows, 'date', 'sales').sort((a, b) => a.label.localeCompare(b.label));
  const timeline = document.getElementById('history-time-chart');
  if (timeline && window.Chart) new Chart(timeline, { type: 'line', data: { labels: byDate.map((row) => row.label), datasets: [{
    data: byDate.map((row) => row.value), borderColor: '#6f9dff', backgroundColor: '#6f9dff', borderWidth: 1.7,
    tension: 0.34, pointRadius: 2, pointHoverRadius: 4, fill: false,
  }] }, options: common });
  else if (timeline) window.renderFallbackChart(timeline, byDate.map((row) => row.label), [{ data: byDate.map((row) => row.value), borderColor: '#6f9dff' }]);

  const byStore = window.aggregateByKey(chartRows, 'store', 'sales').sort((a, b) => Number(a.label) - Number(b.label));
  const storeChart = document.getElementById('history-store-chart');
  if (storeChart && window.Chart) new Chart(storeChart, { type: 'bar', data: { labels: byStore.map((row) => `S${row.label}`), datasets: [{
    data: byStore.map((row) => row.value), backgroundColor: byStore.map((_, index) => index % 2 ? '#5ce3dcaa' : '#8b9dffaa'), borderRadius: 4, maxBarThickness: 18,
  }] }, options: common });
  else if (storeChart) window.renderFallbackChart(storeChart, byStore.map((row) => `S${row.label}`), [{ data: byStore.map((row) => row.value), backgroundColor: '#5ce3dc' }], 'bar');
}

const modal = document.getElementById('delete-modal');
const confirmButton = document.getElementById('confirm-delete');
let pendingId = null;
document.querySelectorAll('[data-delete-id]').forEach((button) => button.addEventListener('click', () => {
  pendingId = button.dataset.deleteId;
  modal.hidden = false;
  confirmButton.focus();
}));
document.getElementById('cancel-delete')?.addEventListener('click', () => { modal.hidden = true; pendingId = null; });
modal?.addEventListener('click', (event) => { if (event.target === modal) { modal.hidden = true; pendingId = null; } });
document.addEventListener('keydown', (event) => { if (event.key === 'Escape' && modal && !modal.hidden) { modal.hidden = true; pendingId = null; } });

confirmButton?.addEventListener('click', async () => {
  if (!pendingId) return;
  confirmButton.disabled = true;
  try {
    const response = await fetch(`/api/predictions/${pendingId}`, { method: 'DELETE' });
    if (!response.ok) throw new Error(await window.readApiError(response));
    const row = document.querySelector(`[data-row-id="${pendingId}"]`);
    modal.hidden = true;
    row?.animate([{ opacity: 1, transform: 'translateX(0)', height: `${row.offsetHeight}px` }, { opacity: 0, transform: 'translateX(18px)', height: '0px' }], { duration: reducedMotion ? 1 : 260, easing: 'ease-in', fill: 'forwards' });
    sessionStorage.setItem('retailcast-toast', `Prediksi #${pendingId} berhasil dihapus.`);
    window.setTimeout(() => window.location.reload(), reducedMotion ? 20 : 300);
  } catch (error) { window.showToast(error.message, 'error'); }
  finally { confirmButton.disabled = false; pendingId = null; }
});
