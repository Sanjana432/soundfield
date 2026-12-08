const field = (id) => document.getElementById(id);
const form = field('settings');
const run = form.querySelector('button');
const colors = ['#2d405f', '#a44c2f', '#208475'];
const display = (number, digits = 2) => number === null ? '—' : number.toFixed(digits);

function make(tag, text) {
  const element = document.createElement(tag);
  element.textContent = text;
  return element;
}

function draw(canvas, rows, xUnit, spectral) {
  const context = canvas.getContext('2d');
  const { width, height } = canvas;
  const margin = { left: 61, right: width - 17, top: 20, bottom: height - 35 };
  const values = rows.flatMap((row) => row.slice(1));
  const ymin = Math.min(...values);
  const ymax = Math.max(...values);
  const xmax = Math.max(rows.at(-1)[0], 1);
  const x = (value) => margin.left + value / xmax * (margin.right - margin.left);
  const y = (value) => margin.bottom - (value - ymin) / Math.max(1e-5, ymax - ymin) * (margin.bottom - margin.top);
  context.clearRect(0, 0, width, height);
  context.font = '14px system-ui';
  context.fillStyle = '#384d62';
  context.strokeStyle = '#d9e2eb';
  context.lineWidth = 1;
  for (let index = 0; index <= 4; index++) {
    const value = ymin + index / 4 * (ymax - ymin);
    const line = margin.bottom - index / 4 * (margin.bottom - margin.top);
    context.beginPath();
    context.moveTo(margin.left, line);
    context.lineTo(margin.right, line);
    context.stroke();
    context.fillText(value.toFixed(spectral ? 0 : 2), 8, line + 5);
  }
  for (let index = 0; index <= 4; index++) {
    const value = xmax * index / 4;
    context.fillText(value.toFixed(0) + (index === 4 ? xUnit : ''), Math.min(x(value) - 4, width - 68), height - 12);
  }
  for (const column of [2, 1, 3]) {
    context.strokeStyle = colors[column - 1];
    context.lineWidth = column === 3 ? 2.2 : 1.35;
    context.setLineDash(column === 1 ? [5, 3] : []);
    context.beginPath();
    rows.forEach((row, index) => {
      if (index) context.lineTo(x(row[0]), y(row[column]));
      else context.moveTo(x(row[0]), y(row[column]));
    });
    context.stroke();
  }
  context.setLineDash([]);
}

function render(report, params) {
  const metrics = {
    'Input SNR': display(report.before.snrDb) + ' dB',
    'Filtered SNR': display(report.after.snrDb) + ' dB',
    'RMSE before / after': display(report.before.rmse, 3) + ' / ' + display(report.after.rmse, 3),
  };
  field('metrics').replaceChildren(...Object.entries(metrics).map(([label, value]) => {
    const card = make('article', '');
    card.append(make('span', label), make('strong', value));
    return card;
  }));
  draw(field('wave'), report.waveform, ' ms', false);
  draw(field('spectrum'), report.spectrum, ' Hz', true);
  field('raw-audio').src = '/api/audio?kind=noisy&' + params;
  field('clean-audio').src = '/api/audio?kind=filtered&' + params;
  field('status').textContent = report.samplesCompared.toLocaleString() + ' interior samples compared at ' + report.rate + ' Hz.';
  field('report').hidden = false;
}

async function compare() {
  run.disabled = true;
  field('status').dataset.error = 'false';
  const params = new URLSearchParams({ cutoff: field('cutoff').value, taps: field('taps').value, seed: field('seed').value });
  try {
    const response = await fetch('/api/compare?' + params);
    const report = await response.json();
    if (!response.ok) throw new Error(report.error || 'The filter could not be evaluated.');
    render(report, params);
  } catch (error) {
    field('status').dataset.error = 'true';
    field('status').textContent = error.message;
  } finally {
    run.disabled = false;
  }
}

form.addEventListener('submit', (event) => { event.preventDefault(); compare(); });
compare();
