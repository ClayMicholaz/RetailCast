const form = document.getElementById('prediction-form');
const message = document.getElementById('form-message');
const submitButton = document.getElementById('submit-button');
const rangeInputs = document.querySelectorAll('.range-control');

rangeInputs.forEach((slider) => {
  const number = document.getElementById(slider.dataset.for);
  slider.addEventListener('input', () => { number.value = slider.value; });
  number.addEventListener('input', () => {
    const value = Number(number.value);
    if (value >= Number(slider.min) && value <= Number(slider.max)) slider.value = String(value);
  });
});

function showFormError(text) {
  message.textContent = text;
  message.classList.add('is-visible');
}

document.getElementById('autofill-button')?.addEventListener('click', async (event) => {
  const storeId = document.getElementById('store_id').value;
  if (!storeId) { showFormError('Pilih toko terlebih dahulu untuk mengisi nilai historis.'); return; }
  const button = event.currentTarget;
  button.disabled = true;
  message.classList.remove('is-visible');
  try {
    const response = await fetch(`/api/stores/${storeId}/latest`);
    if (!response.ok) throw new Error(await window.readApiError(response));
    const data = await response.json();
    document.getElementById('week_date').value = data.week_date;
    document.getElementById('holiday_flag').checked = data.holiday_flag;
    for (const [key, field] of Object.entries({ temperature: 'temperature', fuel_price: 'fuel_price', cpi: 'cpi', unemployment: 'unemployment' })) {
      const input = document.getElementById(key);
      input.value = Number(data[field]).toFixed(key === 'temperature' ? 2 : 3);
      const slider = document.querySelector(`.range-control[data-for="${key}"]`);
      if (slider && Number(input.value) >= Number(slider.min) && Number(input.value) <= Number(slider.max)) slider.value = input.value;
    }
    window.showToast(`Kondisi historis Store ${storeId} berhasil diisi.`);
  } catch (error) { showFormError(error.message); }
  finally { button.disabled = false; }
});

function animateCurrency(element, value) {
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!window.anime || reduced) { element.textContent = window.formatUsd(value, 0); return; }
  const state = { value: 0 };
  anime({ targets: state, value, round: 1, duration: 950, easing: 'easeOutExpo',
    update: () => { element.textContent = window.formatUsd(state.value, 0); } });
}

function displayResult(data) {
  document.getElementById('result-placeholder').hidden = true;
  const result = document.getElementById('result-content');
  result.hidden = false;
  document.getElementById('result-store-label').textContent = `STORE ${data.store_id}`;
  document.getElementById('result-date-label').textContent = data.week_date;
  animateCurrency(document.getElementById('result-value'), Number(data.predicted_sales));
  document.getElementById('result-interval').textContent = `${window.formatUsd(data.lower_bound)} — ${window.formatUsd(data.upper_bound)}`;
  document.getElementById('demand-level').textContent = data.demand_level;
  const demandCard = document.getElementById('demand-card');
  demandCard.className = `demand-card ${data.demand_level.toLowerCase()}`;
  document.getElementById('demand-caption').textContent = `Rata-rata toko ${window.formatUsd(data.store_avg_sales)}`;
  const ranks = { Rendah: 'LOW SIGNAL', Sedang: 'MID SIGNAL', Tinggi: 'HIGH SIGNAL' };
  document.getElementById('demand-rank').textContent = ranks[data.demand_level] || data.demand_level.toUpperCase();
  const gauge = document.getElementById('gauge-value');
  gauge.style.strokeDashoffset = data.demand_level === 'Tinggi' ? '35' : data.demand_level === 'Sedang' ? '112' : '191';
  const diff = Number(data.difference_percent);
  const diffLabel = `${diff > 0 ? '+' : ''}${diff.toFixed(1)}%`;
  const diffNode = document.getElementById('difference-percent');
  diffNode.textContent = diffLabel;
  diffNode.style.color = diff >= 0 ? '#56d8a0' : '#ff7c89';
  document.getElementById('store-average').textContent = window.formatUsd(data.store_avg_sales);
  document.getElementById('predicted-short').textContent = window.formatUsd(data.predicted_sales);
  const ratio = Number(data.store_avg_sales) > 0 ? Number(data.predicted_sales) / Number(data.store_avg_sales) : 1;
  document.getElementById('average-bar').style.width = `${Math.max(5, Math.min(100, ratio / 1.8 * 100))}%`;
  const warningBox = document.getElementById('result-warnings');
  warningBox.hidden = !(data.warnings || []).length;
  warningBox.replaceChildren();
  if ((data.warnings || []).length) {
    const list = document.createElement('ul');
    data.warnings.forEach((warning) => { const item = document.createElement('li'); item.textContent = warning; list.append(item); });
    warningBox.append(list);
  }
  document.getElementById('saved-message').textContent = `Tersimpan ke database #${data.id}`;
  document.getElementById('result-model-version').textContent = `${data.model_name} · ${data.model_version}`;
  document.querySelector('.live-badge').innerHTML = '<i></i> SAVED';
  result.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'nearest' });
}

form?.addEventListener('submit', async (event) => {
  event.preventDefault();
  message.classList.remove('is-visible');
  if (!form.reportValidity()) return;
  const payload = {
    store_id: Number(form.elements.store_id.value), week_date: form.elements.week_date.value,
    holiday_flag: form.elements.holiday_flag.checked, temperature: Number(form.elements.temperature.value),
    fuel_price: Number(form.elements.fuel_price.value), cpi: Number(form.elements.cpi.value),
    unemployment: Number(form.elements.unemployment.value),
  };
  submitButton.classList.add('is-loading');
  try {
    const response = await fetch('/api/predictions', {
      method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error(await window.readApiError(response));
    const result = await response.json();
    displayResult(result);
    window.showToast(`Prediksi #${result.id} tersimpan.`);
  } catch (error) { showFormError(error.message); window.showToast(error.message, 'error'); }
  finally { submitButton.classList.remove('is-loading'); }
});
