/**
 * Module điều khiển chính: trạng thái ứng dụng, sự kiện UI, gọi /api/analyze và cập nhật DOM.
 * Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
 */

const AppState = {
  currentFile: null,
  currentSample: 'dark.jpg',
  chartInstance: null,
  cachedResult: null,
  cachedCompare: null,
  compareDirty: true,
  debounceTimer: null,
  histChannel: 'luma',
  histScaleMode: 'count',
  histViewMode: 'both',
  lastLumaViewMode: 'both',
  inspectorMode: 'grid',
  splitRatio: 0.5,
};

function buildInputFormData() {
  const fd = new FormData();
  if (AppState.currentFile) fd.append('file', AppState.currentFile);
  else if (AppState.currentSample) fd.append('sample_name', AppState.currentSample);

  fd.append('mode', document.getElementById('modeSelect').value);
  fd.append('gamma', document.getElementById('gammaSlider').value);
  fd.append('log_gain', document.getElementById('logGainSlider')?.value || '20');
  fd.append('canny_low', document.getElementById('cannyLowSlider').value);
  fd.append('canny_high', document.getElementById('cannyHighSlider').value);
  fd.append('canny_auto', String(document.getElementById('cannyAutoToggle')?.checked || false));
  fd.append('clahe_clip', document.getElementById('claheClipSlider')?.value || '2.0');
  fd.append('clahe_tile', document.getElementById('claheTileSelect')?.value || '8');
  fd.append('preserve_color', String(document.getElementById('preserveColorToggle')?.checked ?? true));
  return fd;
}

function setInspectorMode(mode) {
  AppState.inspectorMode = mode;
  document.getElementById('imageGrid').classList.toggle('hidden', mode !== 'grid');
  document.getElementById('splitViewBox').classList.toggle('hidden', mode !== 'split');
  document.getElementById('compareViewBox').classList.toggle('hidden', mode !== 'compare');

  document.getElementById('tabViewGrid').className = mode === 'grid' ? 'seg-btn-lg seg-btn-active' : 'seg-btn-lg';
  document.getElementById('tabViewSplit').className = mode === 'split' ? 'seg-btn-lg seg-btn-active' : 'seg-btn-lg';
  document.getElementById('tabViewCompare').className = mode === 'compare' ? 'seg-btn-lg seg-btn-active' : 'seg-btn-lg';

  const wrapOverlay = document.getElementById('wrapOverlayToggle');
  if (wrapOverlay) {
    wrapOverlay.classList.toggle('opacity-40', mode !== 'grid');
    wrapOverlay.classList.toggle('pointer-events-none', mode !== 'grid');
  }

  if (mode === 'split') updateSplitDivider(AppState.splitRatio);
  else if (mode === 'compare' && (AppState.compareDirty || !AppState.cachedCompare)) fetchComparison();
}

function setupUploadHandlers() {
  const dropzone = document.getElementById('dropzone');
  const fileInput = document.getElementById('fileInput');

  dropzone.addEventListener('click', (e) => {
    if (!e.target.closest('button')) fileInput.click();
  });
  fileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) setUploadedFile(e.target.files[0]);
  });
  dropzone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropzone.classList.add('border-sky-500', 'bg-sky-950/20');
  });
  dropzone.addEventListener('dragleave', () => dropzone.classList.remove('border-sky-500', 'bg-sky-950/20'));
  dropzone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropzone.classList.remove('border-sky-500', 'bg-sky-950/20');
    if (e.dataTransfer.files.length > 0) setUploadedFile(e.dataTransfer.files[0]);
  });
}

function setUploadedFile(file) {
  AppState.currentFile = file;
  AppState.currentSample = null;
  AppState.compareDirty = true;
  clearSampleHighlight();

  document.getElementById('dropzoneDefault')?.classList.add('hidden');
  document.getElementById('dropzonePreview')?.classList.remove('hidden');
  document.getElementById('dropzoneFileName').innerText = file.name;
  document.getElementById('dropzoneFileSize').innerText = (file.size / 1024).toFixed(1) + ' KB';

  const reader = new FileReader();
  reader.onload = (ev) => { document.getElementById('dropzoneThumb').src = ev.target.result; };
  reader.readAsDataURL(file);

  triggerAnalysis();
  if (AppState.inspectorMode === 'compare') fetchComparison();
}

function clearFile(e) {
  e.stopPropagation();
  AppState.currentFile = null;
  document.getElementById('fileInput').value = '';
  document.getElementById('dropzoneDefault')?.classList.remove('hidden');
  document.getElementById('dropzonePreview')?.classList.add('hidden');
  loadSample('dark.jpg');
}

function clearSampleHighlight() {
  ['btnDark', 'btnBright', 'btnLow', 'btnNormal'].forEach(id => {
    document.getElementById(id)?.classList.remove('border-sky-500', 'bg-[#202632]');
  });
}

function loadSample(sampleName) {
  const btnMap = { 'dark.jpg': 'btnDark', 'bright.jpg': 'btnBright', 'low_contrast.jpg': 'btnLow', 'normal.jpg': 'btnNormal' };
  AppState.currentFile = null;
  AppState.currentSample = sampleName;
  AppState.compareDirty = true;

  document.getElementById('dropzoneDefault')?.classList.remove('hidden');
  document.getElementById('dropzonePreview')?.classList.add('hidden');
  clearSampleHighlight();
  document.getElementById(btnMap[sampleName])?.classList.add('border-sky-500', 'bg-[#202632]');

  triggerAnalysis();
  if (AppState.inspectorMode === 'compare') fetchComparison();
}

function onModeChange() {
  const mode = document.getElementById('modeSelect').value;
  document.getElementById('panelGamma')?.classList.toggle('hidden', !(mode === 'auto' || mode === 'gamma' || mode === 'both'));
  document.getElementById('panelLog')?.classList.toggle('hidden', mode !== 'log');
  document.getElementById('panelClahe')?.classList.toggle('hidden', mode !== 'clahe');
  triggerAnalysis();
}

function onParamChangeImmediate() {
  AppState.compareDirty = true;
  triggerAnalysis();
  if (AppState.inspectorMode === 'compare') fetchComparison();
}

function onLogChange(val) {
  document.getElementById('logGainDisplay').innerText = val;
  AppState.compareDirty = true;
  debouncedTrigger(true);
}

function onClaheChange() {
  const clipEl = document.getElementById('claheClipSlider');
  if (clipEl) document.getElementById('claheClipDisplay').innerText = parseFloat(clipEl.value).toFixed(1);
  AppState.compareDirty = true;
  debouncedTrigger(true);
}

function onGammaChange(val) {
  document.getElementById('gammaValDisplay').innerText = parseFloat(val).toFixed(2);
  const modeSelect = document.getElementById('modeSelect');
  if (modeSelect.value !== 'gamma' && modeSelect.value !== 'both') {
    modeSelect.value = 'gamma';
    onModeChange();
    return;
  }
  debouncedTrigger(false);
}

function onCannyAutoToggle() {
  const isAuto = document.getElementById('cannyAutoToggle').checked;
  document.getElementById('cannyLowSlider').disabled = isAuto;
  document.getElementById('cannyHighSlider').disabled = isAuto;
  AppState.compareDirty = true;
  triggerAnalysis();
  if (AppState.inspectorMode === 'compare') fetchComparison();
}

function onCannyChange(source = 'low') {
  const lowSlider = document.getElementById('cannyLowSlider');
  const highSlider = document.getElementById('cannyHighSlider');
  let low = parseInt(lowSlider.value, 10);
  let high = parseInt(highSlider.value, 10);

  if (source === 'low' && low > high - 10) {
    high = Math.min(255, low + 10);
    highSlider.value = high;
  } else if (source === 'high' && high < low + 10) {
    low = Math.max(10, high - 10);
    lowSlider.value = low;
  }

  document.getElementById('cannyLowDisplay').innerText = lowSlider.value;
  document.getElementById('cannyHighDisplay').innerText = highSlider.value;
  AppState.compareDirty = true;
  debouncedTrigger(true);
}

function debouncedTrigger(refreshCompare = false) {
  clearTimeout(AppState.debounceTimer);
  AppState.debounceTimer = setTimeout(() => {
    triggerAnalysis();
    if (refreshCompare && AppState.inspectorMode === 'compare') fetchComparison();
  }, 180);
}

async function triggerAnalysis() {
  const loading = document.getElementById('loadingIndicator');
  const overlay = document.getElementById('gridOverlay');
  loading?.classList.remove('hidden');
  overlay?.classList.remove('hidden');

  try {
    const res = await fetch('/api/analyze', { method: 'POST', body: buildInputFormData() });
    if (!res.ok) {
      const errData = await res.json().catch(() => ({}));
      throw new Error(errData.detail || `HTTP ${res.status}`);
    }
    const data = await res.json();
    AppState.cachedResult = data;
    renderResults(data);
  } catch (err) {
    console.error('Lỗi phân tích:', err);
    const desc = document.getElementById('diagDesc');
    if (desc) desc.innerText = `Lỗi: ${err.message}`;
  } finally {
    loading?.classList.add('hidden');
    overlay?.classList.add('hidden');
  }
}

function renderEdgeImages() {
  const r = AppState.cachedResult;
  if (!r) return;
  const useOverlay = document.getElementById('edgeOverlayToggle')?.checked || false;
  const img3 = document.getElementById('imgCannyOrig');
  const img4 = document.getElementById('imgCannyEnh');
  if (img3) { img3.src = useOverlay ? r.images.canny_original_overlay : r.images.canny_original; img3.classList.remove('hidden'); }
  if (img4) { img4.src = useOverlay ? r.images.canny_enhanced_overlay : r.images.canny_enhanced; img4.classList.remove('hidden'); }
}

function renderResults(data) {
  _updateHeaderMeta(data);
  _updateDiagnosisPanel(data);
  _updateImagePanels(data);
  _updateMetricsTable(data);
  applyHistData();
}

function _updateHeaderMeta(data) {
  const info = data.image_info;
  if (info) {
    document.getElementById('metaResolution').innerText = info.was_resized
      ? `${info.width}×${info.height} px (gốc ${info.original_width}×${info.original_height})`
      : `${info.width}×${info.height} px`;
    document.getElementById('metaColorSpace').innerText = info.color_space;
    document.getElementById('metaTiming').innerText = `${info.elapsed_ms.toFixed(1)} ms`;
  }

  const hasRgb = Boolean(data.original_stats.rgb_histograms);
  const bRgb = document.getElementById('btnChanRgb');
  if (bRgb) {
    bRgb.classList.toggle('opacity-40', !hasRgb);
    bRgb.classList.toggle('pointer-events-none', !hasRgb);
    bRgb.title = hasRgb ? 'Xem phổ 3 kênh màu R, G, B' : 'Ảnh xám 1 kênh không có phổ R·G·B';
  }
  if (!hasRgb && AppState.histChannel === 'rgb') setHistChannel('luma');
}

function _updateDiagnosisPanel(data) {
  const diag = data.diagnosis;
  const orig = data.original_stats;
  const badge = document.getElementById('badgeStatus');
  badge.innerText = diag.title;
  badge.className = `px-2 py-0.5 rounded text-[10px] font-mono font-medium border ${getBadgeClass(diag.badge_color)}`;

  document.getElementById('diagMean').innerText = orig.mean.toFixed(1);
  document.getElementById('diagStd').innerText = orig.std.toFixed(1);
  document.getElementById('diagEnt').innerText = `${orig.entropy.toFixed(2)} bits`;
  document.getElementById('diagClip').innerText = `${orig.black_clip_pct.toFixed(1)}% / ${orig.white_clip_pct.toFixed(1)}%`;
  document.getElementById('diagDesc').innerText = diag.description;

  if (document.getElementById('modeSelect').value === 'auto') {
    document.getElementById('gammaSlider').value = data.applied_gamma;
    document.getElementById('gammaValDisplay').innerText = parseFloat(data.applied_gamma).toFixed(2);
  }
  if (document.getElementById('cannyAutoToggle')?.checked) {
    document.getElementById('cannyLowSlider').value = data.applied_canny_low;
    document.getElementById('cannyHighSlider').value = data.applied_canny_high;
    document.getElementById('cannyLowDisplay').innerText = data.applied_canny_low;
    document.getElementById('cannyHighDisplay').innerText = data.applied_canny_high;
  }
}

function _updateImagePanels(data) {
  const useOverlay = document.getElementById('edgeOverlayToggle')?.checked || false;
  const imgIds = ['imgOriginal', 'imgEnhanced', 'imgCannyOrig', 'imgCannyEnh'];
  const phIds = ['ph1', 'ph2', 'ph3', 'ph4'];
  const srcs = [
    data.images.original,
    data.images.enhanced,
    useOverlay ? data.images.canny_original_overlay : data.images.canny_original,
    useOverlay ? data.images.canny_enhanced_overlay : data.images.canny_enhanced,
  ];
  imgIds.forEach((id, i) => {
    const img = document.getElementById(id);
    if (img) {
      img.style.opacity = '0';
      img.classList.remove('hidden');
      img.src = srcs[i];
      img.onload = () => { img.style.opacity = '1'; };
      img.onerror = () => { img.style.opacity = '1'; };
    }
    document.getElementById(phIds[i])?.classList.add('hidden');
  });

  document.getElementById('splitImgOrig').src = data.images.original;
  document.getElementById('splitImgEnh').src = data.images.enhanced;
  loadProbeCanvases(data.images.original, data.images.enhanced);

  const orig = data.original_stats;
  document.getElementById('tagOrigStats').innerText = `μ=${orig.mean.toFixed(1)} | σ=${orig.std.toFixed(1)}`;

  const gVal = data.applied_gamma.toFixed(2);
  const labels = {
    gamma: `Gamma (γ = ${gVal})`,
    log: `Logarit (k = ${data.applied_log_gain})`,
    stretch: 'Stretch 2%–98%',
    he: 'Global HE (CDF)',
    both: `Gamma (${gVal}) + Stretch`,
    clahe: `CLAHE (clip=${data.clahe_clip.toFixed(1)}, ${data.clahe_tile}×${data.clahe_tile})`,
  };
  document.getElementById('tagEnhMode').innerText = labels[data.applied_mode] || 'Giữ nguyên gốc';

  const autoHint = document.getElementById('autoGammaHint');
  if (autoHint) {
    const showHint = document.getElementById('modeSelect').value === 'auto' && data.applied_mode !== 'none';
    if (showHint) {
      autoHint.innerText = data.applied_mode === 'stretch'
        ? 'Hệ luật chọn: Kéo giãn tương phản 2%–98%'
        : `Hệ luật tính: γ = ${gVal} · chiến lược = ${data.applied_mode}`;
    } else {
      autoHint.innerText = '';
    }
    autoHint.classList.toggle('hidden', !showHint);
  }

  const edge = data.edge_metrics;
  document.getElementById('tagCannyOrig').innerText = `${edge.original_pixels.toLocaleString()} px (${edge.original_density}%)`;
  document.getElementById('tagCannyEnh').innerText = `${edge.enhanced_pixels.toLocaleString()} px (${edge.enhanced_density}%)`;

  const badgeGain = document.getElementById('badgeGain');
  const gain = edge.percentage_gain;
  if (gain === null || gain === undefined) {
    badgeGain.innerText = 'N/A';
    badgeGain.className = 'text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#181c24] text-zinc-500 border border-[#2e3440]';
  } else {
    badgeGain.innerText = `${gain >= 0 ? '+' : ''}${gain.toFixed(1)}%`;
    badgeGain.className = gain > 0
      ? 'text-[10px] font-mono px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 font-semibold'
      : 'text-[10px] font-mono px-1.5 py-0.5 rounded bg-[#181c24] text-zinc-400 border border-[#2e3440]';
  }
}

function _updateMetricsTable(data) {
  const orig = data.original_stats;
  const enh = data.enhanced_stats;
  const edge = data.edge_metrics;
  const qm = data.quality_metrics;

  document.getElementById('valAmbe').innerText = qm.ambe.toFixed(1);
  document.getElementById('valCii').innerText = `${qm.cii.toFixed(2)}×`;
  document.getElementById('valSsim').innerText = qm.ssim.toFixed(3);

  document.getElementById('tblMeanOrig').innerText = orig.mean.toFixed(1);
  document.getElementById('tblMeanEnh').innerText = enh.mean.toFixed(1);
  _setDelta('tblMeanDelta', enh.mean - orig.mean, 'f1', 1);

  document.getElementById('tblStdOrig').innerText = orig.std.toFixed(1);
  document.getElementById('tblStdEnh').innerText = enh.std.toFixed(1);
  _setDelta('tblStdDelta', enh.std - orig.std, 'f1', 1);

  document.getElementById('tblEntOrig').innerText = orig.entropy.toFixed(2);
  document.getElementById('tblEntEnh').innerText = enh.entropy.toFixed(2);
  _setDelta('tblEntDelta', enh.entropy - orig.entropy, 'f2', 0.05);

  document.getElementById('tblEdgeOrig').innerText = edge.original_pixels.toLocaleString();
  document.getElementById('tblEdgeEnh').innerText = edge.enhanced_pixels.toLocaleString();
  _setDelta('tblEdgeDelta', edge.delta_pixels, 'loc', 10);

  document.getElementById('tblDensOrig').innerText = `${edge.original_density}%`;
  document.getElementById('tblDensEnh').innerText = `${edge.enhanced_density}%`;
  const dDens = +(edge.enhanced_density - edge.original_density).toFixed(2);
  const dDensEl = document.getElementById('tblDensDelta');
  if (dDensEl) {
    dDensEl.innerText = `${dDens >= 0 ? '+' : ''}${dDens}%`;
    dDensEl.className = Math.abs(dDens) < 0.1
      ? 'text-right font-semibold text-zinc-500'
      : dDens > 0 ? 'text-right font-semibold text-emerald-400' : 'text-right font-semibold text-rose-400';
  }

  document.getElementById('tblDynOrig').innerText = orig.dynamic_range;
  document.getElementById('tblDynEnh').innerText = enh.dynamic_range;
  _setDelta('tblDynDelta', enh.dynamic_range - orig.dynamic_range, 'loc', 2);

  document.getElementById('tblRangeOrig').innerText = `[${orig.min}, ${orig.max}]`;
  document.getElementById('tblRangeEnh').innerText = `[${enh.min}, ${enh.max}]`;

  document.getElementById('tblClipOrig').innerText = `${orig.black_clip_pct.toFixed(1)} / ${orig.white_clip_pct.toFixed(1)}`;
  document.getElementById('tblClipEnh').innerText = `${enh.black_clip_pct.toFixed(1)} / ${enh.white_clip_pct.toFixed(1)}`;

  document.getElementById('tblLapOrig').innerText = orig.laplacian_var.toFixed(1);
  document.getElementById('tblLapEnh').innerText = enh.laplacian_var.toFixed(1);
  _setDelta('tblLapDelta', enh.laplacian_var - orig.laplacian_var, 'f1', 5);

  const enhDiag = data.enhanced_diagnosis;
  const enhBadge = document.getElementById('enhStatusBadge');
  if (enhBadge && enhDiag) {
    enhBadge.innerText = enhDiag.title;
    enhBadge.className = `px-1.5 py-0.5 rounded text-[10px] font-mono border ${getBadgeClass(enhDiag.badge_color)}`;
  }

  const conclBadge = document.getElementById('conclusionBadge');
  const totalClip = enh.black_clip_pct + enh.white_clip_pct;
  const gain = edge.percentage_gain;
  if (totalClip > 12) {
    conclBadge.innerText = `Cảnh báo: ${totalClip.toFixed(1)}% điểm ảnh bị bão hòa mất chi tiết`;
    conclBadge.className = 'text-amber-400 font-medium text-right';
  } else if (gain === null || gain === undefined) {
    conclBadge.innerText = 'Ảnh gốc quá ít biên để tính % tăng trưởng';
    conclBadge.className = 'text-amber-400 font-medium text-right';
  } else if (gain > 5 && qm.cii > 1.05) {
    conclBadge.innerText = `Tương phản ${qm.cii.toFixed(2)}×, SSIM=${qm.ssim.toFixed(3)}, biên +${gain.toFixed(1)}%`;
    conclBadge.className = 'text-emerald-400 font-medium text-right';
  } else if (gain >= -5) {
    conclBadge.innerText = `Cấu trúc biên ổn định (SSIM = ${qm.ssim.toFixed(3)})`;
    conclBadge.className = 'text-zinc-300 font-medium text-right';
  } else {
    conclBadge.innerText = 'Mật độ biên giảm theo biến đổi độ sáng/ngưỡng';
    conclBadge.className = 'text-amber-400 font-medium text-right';
  }
}

function _setDelta(elId, val, fmt = 'f1', threshold = 0) {
  const el = document.getElementById(elId);
  if (!el) return;
  const sign = val >= 0 ? '+' : '';
  el.innerText = `${sign}${fmt === 'f1' ? val.toFixed(1) : fmt === 'f2' ? val.toFixed(2) : Math.round(val).toLocaleString()}`;
  el.className = Math.abs(val) < threshold
    ? 'text-right font-semibold text-zinc-500'
    : val > 0 ? 'text-right font-semibold text-emerald-400' : 'text-right font-semibold text-rose-400';
}

function resetControls() {
  document.getElementById('modeSelect').value = 'auto';
  document.getElementById('preserveColorToggle').checked = true;
  document.getElementById('gammaSlider').value = '1.00';
  document.getElementById('gammaValDisplay').innerText = '1.00';
  document.getElementById('logGainSlider').value = '20';
  document.getElementById('logGainDisplay').innerText = '20';

  document.getElementById('cannyAutoToggle').checked = false;
  document.getElementById('cannyLowSlider').disabled = false;
  document.getElementById('cannyHighSlider').disabled = false;
  document.getElementById('cannyLowSlider').value = '50';
  document.getElementById('cannyHighSlider').value = '150';
  document.getElementById('cannyLowDisplay').innerText = '50';
  document.getElementById('cannyHighDisplay').innerText = '150';

  document.getElementById('claheClipSlider').value = '2.0';
  document.getElementById('claheClipDisplay').innerText = '2.0';
  document.getElementById('claheTileSelect').value = '8';
  document.getElementById('edgeOverlayToggle').checked = false;

  AppState.compareDirty = true;
  onModeChange();
  if (AppState.inspectorMode === 'compare') fetchComparison();
}

function flashBtnText(btnId, newText) {
  const btn = document.getElementById(btnId);
  if (!btn) return;
  const old = btn.innerText;
  btn.innerText = newText;
  setTimeout(() => { btn.innerText = old; }, 1400);
}

function getBadgeClass(color) {
  const map = {
    rose: 'bg-rose-500/15 text-rose-300 border-rose-500/35',
    amber: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
    orange: 'bg-orange-500/15 text-orange-300 border-orange-500/35',
    sky: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
    emerald: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  };
  return map[color] || map.emerald;
}

window.addEventListener('DOMContentLoaded', () => {
  initChart();
  setupUploadHandlers();
  setupSplitInteractions();
  loadSample('dark.jpg');
});

