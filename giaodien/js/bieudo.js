/**
 * Module biểu đồ Histogram, PDF và đường phân phối tích lũy CDF (Chart.js).
 * Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
 */

function toPDF(counts) {
  const total = counts.reduce((s, v) => s + v, 0) || 1;
  return counts.map(v => +(v / total).toFixed(6));
}

function initChart() {
  const ctx = document.getElementById('histogramChart').getContext('2d');
  const labels = Array.from({ length: 256 }, (_, i) => i);

  AppState.chartInstance = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Gốc (Y)',
          data: [],
          borderColor: 'rgba(156, 163, 175, 0.85)',
          backgroundColor: 'rgba(156, 163, 175, 0.10)',
          borderWidth: 1.5,
          fill: true,
          pointRadius: 0,
          tension: 0.15,
          yAxisID: 'y',
        },
        {
          label: 'Sau xử lý (Y)',
          data: [],
          borderColor: 'rgba(56, 189, 248, 0.95)',
          backgroundColor: 'rgba(56, 189, 248, 0.14)',
          borderWidth: 1.5,
          fill: true,
          pointRadius: 0,
          tension: 0.15,
          yAxisID: 'y',
        },
        {
          label: 'CDF Gốc (%)',
          data: [],
          borderColor: 'rgba(161, 161, 170, 0.55)',
          borderWidth: 1.2,
          borderDash: [4, 3],
          fill: false,
          pointRadius: 0,
          tension: 0.1,
          yAxisID: 'y2',
          hidden: true,
        },
        {
          label: 'CDF Sau (%)',
          data: [],
          borderColor: 'rgba(245, 158, 11, 0.9)',
          borderWidth: 1.5,
          fill: false,
          pointRadius: 0,
          tension: 0.1,
          yAxisID: 'y2',
          hidden: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 180 },
      interaction: { intersect: false, mode: 'index' },
      plugins: {
        legend: {
          labels: { color: '#9ca3af', font: { size: 10, family: 'JetBrains Mono, monospace' }, boxWidth: 10 },
        },
        tooltip: {
          backgroundColor: '#13161c',
          titleColor: '#e5e7eb',
          bodyColor: '#93c5fd',
          borderColor: '#2e3440',
          borderWidth: 1,
          titleFont: { family: 'JetBrains Mono, monospace', size: 10 },
          bodyFont: { family: 'JetBrains Mono, monospace', size: 10 },
        },
        annotation: {
          annotations: {
            lineDark: _buildThresholdLine(85, 'μ=85', 'rgba(251, 191, 36, 0.6)', '#fbbf24'),
            lineBright: _buildThresholdLine(170, 'μ=170', 'rgba(249, 115, 22, 0.6)', '#f97316'),
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: 'Mức cường độ (0–255)', color: '#71717a', font: { size: 10, family: 'JetBrains Mono, monospace' } },
          grid: { color: 'rgba(63, 63, 70, 0.28)' },
          ticks: { color: '#71717a', font: { size: 9, family: 'JetBrains Mono, monospace' }, maxTicksLimit: 10 },
        },
        y: {
          position: 'left',
          title: { display: true, text: 'Số điểm ảnh', color: '#71717a', font: { size: 10, family: 'JetBrains Mono, monospace' } },
          grid: { color: 'rgba(63, 63, 70, 0.28)' },
          ticks: { color: '#71717a', font: { size: 9, family: 'JetBrains Mono, monospace' }, maxTicksLimit: 6 },
        },
        y2: {
          position: 'right',
          display: false,
          min: 0,
          max: 100,
          title: { display: true, text: 'CDF (%)', color: '#f59e0b', font: { size: 10, family: 'JetBrains Mono, monospace' } },
          grid: { drawOnChartArea: false },
          ticks: { color: '#d97706', font: { size: 9, family: 'JetBrains Mono, monospace' }, stepSize: 25 },
        },
      },
    },
  });
}

function _buildThresholdLine(value, label, borderColor, textColor) {
  return {
    type: 'line',
    scaleID: 'x',
    value,
    borderColor,
    borderWidth: 1,
    borderDash: [4, 3],
    label: {
      display: true,
      content: label,
      position: 'start',
      color: textColor,
      font: { size: 9, family: 'JetBrains Mono, monospace' },
      backgroundColor: 'rgba(12, 14, 18, 0.75)',
      padding: { x: 3, y: 1 },
    },
  };
}

function applyHistData() {
  const chart = AppState.chartInstance;
  const result = AppState.cachedResult;
  if (!chart || !result) return;

  const orig = result.original_stats;
  const enh = result.enhanced_stats;
  const showCdf = document.getElementById('showCdfToggle')?.checked || false;
  const isPdf = AppState.histScaleMode === 'pdf';
  const hasRgb = Boolean(orig.rgb_histograms && enh.rgb_histograms);

  chart.options.scales.y.title.text = isPdf ? 'Xác suất PDF p(r)' : 'Số điểm ảnh';

  if (AppState.histChannel === 'rgb' && hasRgb) {
    const src = AppState.histViewMode === 'orig' ? orig.rgb_histograms : enh.rgb_histograms;
    const tag = AppState.histViewMode === 'orig' ? 'Gốc' : 'Sau';
    const colors = [
      ['R', 'rgba(248, 113, 113, 0.9)', 'rgba(248, 113, 113, 0.08)', src.r],
      ['G', 'rgba(52, 211, 153, 0.9)', 'rgba(52, 211, 153, 0.08)', src.g],
      ['B', 'rgba(96, 165, 250, 0.9)', 'rgba(96, 165, 250, 0.08)', src.b],
    ];
    colors.forEach(([chName, bd, bg, arr], idx) => {
      chart.data.datasets[idx].label = `${chName} (${tag})`;
      chart.data.datasets[idx].borderColor = bd;
      chart.data.datasets[idx].backgroundColor = bg;
      chart.data.datasets[idx].borderDash = [];
      chart.data.datasets[idx].yAxisID = 'y';
      chart.data.datasets[idx].fill = true;
      chart.data.datasets[idx].data = isPdf ? toPDF(arr) : arr;
      chart.data.datasets[idx].hidden = false;
    });
    chart.data.datasets[3].data = [];
    chart.data.datasets[3].hidden = true;
    chart.options.scales.y2.display = false;
  } else {
    chart.data.datasets[0].label = 'Gốc (Y)';
    chart.data.datasets[0].borderColor = 'rgba(156, 163, 175, 0.85)';
    chart.data.datasets[0].backgroundColor = 'rgba(156, 163, 175, 0.10)';
    chart.data.datasets[0].data = isPdf ? toPDF(orig.histogram) : orig.histogram;
    chart.data.datasets[0].hidden = AppState.histViewMode === 'enh';

    chart.data.datasets[1].label = 'Sau xử lý (Y)';
    chart.data.datasets[1].borderColor = 'rgba(56, 189, 248, 0.95)';
    chart.data.datasets[1].backgroundColor = 'rgba(56, 189, 248, 0.14)';
    chart.data.datasets[1].data = isPdf ? toPDF(enh.histogram) : enh.histogram;
    chart.data.datasets[1].hidden = AppState.histViewMode === 'orig';

    chart.data.datasets[2].label = 'CDF Gốc (%)';
    chart.data.datasets[2].borderColor = 'rgba(161, 161, 170, 0.6)';
    chart.data.datasets[2].borderDash = [4, 3];
    chart.data.datasets[2].yAxisID = 'y2';
    chart.data.datasets[2].fill = false;
    chart.data.datasets[2].data = orig.cdf || [];
    chart.data.datasets[2].hidden = !(showCdf && AppState.histViewMode !== 'enh');

    chart.data.datasets[3].label = 'CDF Sau (%)';
    chart.data.datasets[3].data = enh.cdf || [];
    chart.data.datasets[3].hidden = !(showCdf && AppState.histViewMode !== 'orig');
    chart.options.scales.y2.display = showCdf;
  }

  chart.update();
}

function setHistChannel(channel) {
  if (channel === 'rgb' && AppState.cachedResult && !AppState.cachedResult.original_stats.rgb_histograms) {
    return;
  }
  AppState.histChannel = channel;
  const bLuma = document.getElementById('btnChanLuma');
  const bRgb = document.getElementById('btnChanRgb');
  const wrapCdf = document.getElementById('wrapCdfToggle');
  const btnBoth = document.getElementById('btnHistBoth');

  if (channel === 'rgb') {
    AppState.lastLumaViewMode = AppState.histViewMode;
    bRgb.className = 'seg-btn seg-btn-active';
    bLuma.className = 'seg-btn';
    wrapCdf?.classList.add('opacity-40', 'pointer-events-none');
    btnBoth?.classList.add('hidden');
    if (AppState.histViewMode === 'both') toggleHistView('enh');
    else applyHistData();
  } else {
    bLuma.className = 'seg-btn seg-btn-active';
    bRgb.className = 'seg-btn';
    wrapCdf?.classList.remove('opacity-40', 'pointer-events-none');
    btnBoth?.classList.remove('hidden');
    toggleHistView(AppState.lastLumaViewMode || 'both');
  }
}

function toggleHistScale(mode) {
  AppState.histScaleMode = mode;
  document.getElementById('btnScaleCount').className = mode === 'count' ? 'seg-btn seg-btn-active' : 'seg-btn';
  document.getElementById('btnScalePdf').className = mode === 'pdf' ? 'seg-btn seg-btn-active' : 'seg-btn';
  applyHistData();
}

function toggleHistView(view) {
  AppState.histViewMode = view;
  if (AppState.histChannel === 'luma') AppState.lastLumaViewMode = view;

  const bBoth = document.getElementById('btnHistBoth');
  const bOrig = document.getElementById('btnHistOrig');
  const bEnh = document.getElementById('btnHistEnh');

  if (bBoth) bBoth.className = `${AppState.histChannel === 'rgb' ? 'hidden ' : ''}seg-btn${view === 'both' ? ' seg-btn-active' : ''}`;
  if (bOrig) bOrig.className = `seg-btn${view === 'orig' ? ' seg-btn-active' : ''}`;
  if (bEnh) bEnh.className = `seg-btn${view === 'enh' ? ' seg-btn-active' : ''}`;
  applyHistData();
}

