/**
 * Module xuất dữ liệu và hình ảnh phục vụ Báo cáo BTL (PNG Full-Res, Biểu đồ, 2x2, CSV, Markdown).
 * Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
 */

async function downloadFullResImage() {
  const fd = buildInputFormData();
  fd.append('fmt', 'png');
  try {
    const res = await fetch('/api/export-image', { method: 'POST', body: fd });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `detai14-fullres-${AppState.cachedResult?.applied_mode || 'out'}.png`;
    link.click();
    URL.revokeObjectURL(url);
  } catch (err) {
    alert('Không thể tải ảnh độ phân giải gốc: ' + err.message);
  }
}

function exportHistogramPng() {
  const chart = AppState.chartInstance;
  const result = AppState.cachedResult;
  if (!chart) return;

  const chartCanvas = chart.canvas;
  const out = document.createElement('canvas');
  const pad = 18;
  const headerH = 42;
  out.width = chartCanvas.width + pad * 2;
  out.height = chartCanvas.height + headerH + pad;

  const ctx = out.getContext('2d');
  ctx.fillStyle = '#0c0e12';
  ctx.fillRect(0, 0, out.width, out.height);

  ctx.fillStyle = '#f4f4f5';
  ctx.font = "bold 14px 'JetBrains Mono', monospace";
  const appliedText = document.getElementById('tagEnhMode')?.innerText || '';
  ctx.fillText(`Đồ thị Histogram (${AppState.histChannel === 'rgb' ? 'R-G-B' : 'Luminance Y'}) · ${appliedText}`, pad, 24);

  if (result) {
    ctx.fillStyle = '#9ca3af';
    ctx.font = "11px 'JetBrains Mono', monospace";
    const o = result.original_stats;
    const e = result.enhanced_stats;
    ctx.fillText(
      `Trước: μ=${o.mean.toFixed(1)}, σ=${o.std.toFixed(1)}, H=${o.entropy.toFixed(2)} | Sau: μ=${e.mean.toFixed(1)}, σ=${e.std.toFixed(1)}, H=${e.entropy.toFixed(2)}`,
      pad,
      40
    );
  }

  ctx.drawImage(chartCanvas, pad, headerH);
  _triggerDownload(`detai14-histogram-${AppState.histChannel}.png`, out.toDataURL('image/png'));
}

function copyMetricsMarkdown() {
  const r = AppState.cachedResult;
  if (!r) return;
  const o = r.original_stats;
  const e = r.enhanced_stats;
  const em = r.edge_metrics;
  const qm = r.quality_metrics;
  const md = [
    `| Đại lượng | Trước | Sau | Chênh lệch |`,
    `|---|---:|---:|---:|`,
    `| Độ sáng TB (μ) | ${o.mean.toFixed(1)} | ${e.mean.toFixed(1)} | ${(e.mean - o.mean).toFixed(1)} |`,
    `| Tương phản (σ) | ${o.std.toFixed(1)} | ${e.std.toFixed(1)} | ${(e.std - o.std).toFixed(1)} |`,
    `| Entropy H(X) (bits) | ${o.entropy.toFixed(2)} | ${e.entropy.toFixed(2)} | ${(e.entropy - o.entropy).toFixed(2)} |`,
    `| Điểm biên Canny (px) | ${em.original_pixels} | ${em.enhanced_pixels} | ${em.delta_pixels} |`,
    `| Mật độ biên (%) | ${em.original_density}% | ${em.enhanced_density}% | ${(em.enhanced_density - em.original_density).toFixed(2)}% |`,
    `| Dải động [min, max] | [${o.min}, ${o.max}] | [${e.min}, ${e.max}] | ${e.dynamic_range - o.dynamic_range} |`,
    `| Bão hòa ≤2 / ≥253 (%) | ${o.black_clip_pct}% / ${o.white_clip_pct}% | ${e.black_clip_pct}% / ${e.white_clip_pct}% | - |`,
    `| Độ nét Laplacian | ${o.laplacian_var.toFixed(1)} | ${e.laplacian_var.toFixed(1)} | ${(e.laplacian_var - o.laplacian_var).toFixed(1)} |`,
    `\n> CII = ${qm.cii.toFixed(2)}× · AMBE = ${qm.ambe.toFixed(1)} · SSIM = ${qm.ssim.toFixed(4)}`,
  ].join('\n');

  navigator.clipboard.writeText(md).then(() => flashBtnText('btnCopyMetricsMd', 'OK!'));
}

function exportMetricsCsv() {
  const r = AppState.cachedResult;
  if (!r) return;
  const o = r.original_stats;
  const e = r.enhanced_stats;
  const em = r.edge_metrics;
  const qm = r.quality_metrics;
  const rows = [
    ['Chi so', 'Truoc', 'Sau', 'Chenh lech'],
    ['Mean (mu)', o.mean, e.mean, (e.mean - o.mean).toFixed(2)],
    ['Std (sigma)', o.std, e.std, (e.std - o.std).toFixed(2)],
    ['Entropy H(X)', o.entropy, e.entropy, (e.entropy - o.entropy).toFixed(3)],
    ['Canny (px)', em.original_pixels, em.enhanced_pixels, em.delta_pixels],
    ['Mat do bien (%)', em.original_density, em.enhanced_density, (em.enhanced_density - em.original_density).toFixed(2)],
    ['Dynamic Range', o.dynamic_range, e.dynamic_range, e.dynamic_range - o.dynamic_range],
    ['Laplacian Var', o.laplacian_var, e.laplacian_var, (e.laplacian_var - o.laplacian_var).toFixed(1)],
    ['CII', '', qm.cii, ''],
    ['AMBE', '', qm.ambe, ''],
    ['SSIM', '', qm.ssim, ''],
  ];
  const csv = '\uFEFF' + rows.map(row => row.join(',')).join('\n');
  _triggerDownload('detai14-solieu-do-luong.csv', 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv));
}

function copyCompareMarkdown() {
  const cmp = AppState.cachedCompare;
  if (!cmp) return;
  const header = `| Phương pháp | μ | σ | H(X) | CII | AMBE | SSIM | Clip % | Canny px | Laplacian |\n|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|`;
  const lines = cmp.items.map(i => {
    const clip = (i.black_clip_pct + i.white_clip_pct).toFixed(1);
    const mark = i.method === cmp.recommended_best ? ' **(Tối ưu)**' : '';
    return `| ${i.label}${mark} | ${i.mean.toFixed(1)} | ${i.std.toFixed(1)} | ${i.entropy.toFixed(2)} | ${i.cii.toFixed(2)} | ${i.ambe.toFixed(1)} | ${i.ssim.toFixed(3)} | ${clip}% | ${i.edge_pixels} | ${i.laplacian_var.toFixed(0)} |`;
  });
  navigator.clipboard.writeText([header, ...lines].join('\n')).then(() => flashBtnText('btnCopyCompareMd', 'Đã sao chép!'));
}

function exportCompareCsv() {
  const cmp = AppState.cachedCompare;
  if (!cmp) return;
  const head = ['Phuong phap', 'Mean', 'Std', 'Entropy', 'CII', 'AMBE', 'SSIM', 'Clip %', 'Canny px', 'Laplacian'];
  const rows = cmp.items.map(i => [
    `"${i.label}"`, i.mean, i.std, i.entropy, i.cii, i.ambe, i.ssim,
    (i.black_clip_pct + i.white_clip_pct).toFixed(2), i.edge_pixels, i.laplacian_var,
  ]);
  const csv = '\uFEFF' + [head, ...rows].map(row => row.join(',')).join('\n');
  _triggerDownload('detai14-so-sanh-thuat-toan.csv', 'data:text/csv;charset=utf-8,' + encodeURIComponent(csv));
}

async function export2x2Grid() {
  const r = AppState.cachedResult;
  if (!r) {
    alert('Vui lòng đợi quá trình phân tích hoàn tất trước khi xuất ảnh.');
    return;
  }

  const layout = { cellW: 520, cellH: 440, headerH: 76, labelH: 34, footerH: 26, margin: 16 };
  const canvas = document.createElement('canvas');
  canvas.width = layout.margin * 3 + layout.cellW * 2;
  canvas.height = layout.headerH + layout.margin * 3 + (layout.cellH + layout.labelH) * 2 + layout.footerH;

  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#0c0e12';
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  const appliedText = document.getElementById('tagEnhMode').innerText;
  _drawReportHeader(ctx, canvas.width, layout.margin, r, appliedText);

  const useOverlay = document.getElementById('edgeOverlayToggle')?.checked || false;
  const edge = r.edge_metrics;
  const gainText = edge.percentage_gain === null || edge.percentage_gain === undefined
    ? 'N/A'
    : `${edge.percentage_gain >= 0 ? '+' : ''}${edge.percentage_gain.toFixed(1)}%`;

  try {
    const [imgOrig, imgEnh, imgCannyOrig, imgCannyEnh] = await Promise.all([
      _loadImageAsync(r.images.original),
      _loadImageAsync(r.images.enhanced),
      _loadImageAsync(useOverlay ? r.images.canny_original_overlay : r.images.canny_original),
      _loadImageAsync(useOverlay ? r.images.canny_enhanced_overlay : r.images.canny_enhanced),
    ]);

    const orig = r.original_stats;
    const enh = r.enhanced_stats;
    const panels = [
      { title: `1. Ảnh gốc (μ=${orig.mean.toFixed(1)}, σ=${orig.std.toFixed(1)})`, img: imgOrig, col: 0, row: 0, bg: '#090b0e', color: '#d4d4d8' },
      { title: `2. Sau xử lý: ${appliedText} (μ=${enh.mean.toFixed(1)}, σ=${enh.std.toFixed(1)})`, img: imgEnh, col: 1, row: 0, bg: '#090b0e', color: '#38bdf8' },
      { title: `3. Biên Canny gốc (${edge.original_pixels.toLocaleString()} px | ${edge.original_density}%)`, img: imgCannyOrig, col: 0, row: 1, bg: '#050608', color: '#fbbf24' },
      { title: `4. Biên Canny sau xử lý (${edge.enhanced_pixels.toLocaleString()} px | ${gainText})`, img: imgCannyEnh, col: 1, row: 1, bg: '#050608', color: '#34d399' },
    ];
    panels.forEach(p => _drawReportPanel(ctx, p, layout));

    ctx.fillStyle = '#71717a';
    ctx.font = "10px 'JetBrains Mono', monospace";
    ctx.fillText(
      `Xuất lúc: ${new Date().toLocaleString('vi-VN')} · Độ phân giải: ${r.image_info.width}×${r.image_info.height} px · Entropy: ${orig.entropy.toFixed(2)} → ${enh.entropy.toFixed(2)} bits`,
      layout.margin,
      canvas.height - 10
    );
    _triggerDownload('detai14-nhom26-baocao-2x2.png', canvas.toDataURL('image/png'));
  } catch (err) {
    console.error('Lỗi xuất ảnh:', err);
    alert('Không thể tạo ảnh báo cáo PNG. Vui lòng thử lại.');
  }
}

function _drawReportHeader(ctx, width, margin, r, appliedText) {
  ctx.fillStyle = '#f4f4f5';
  ctx.font = "bold 15px 'JetBrains Mono', monospace";
  ctx.fillText('ĐỀ TÀI 14 · NHÓM 26 — PHÂN TÍCH HISTOGRAM (ĐỘ SÁNG & TƯƠNG PHẢN)', margin, 26);

  ctx.fillStyle = '#9ca3af';
  ctx.font = "11px 'JetBrains Mono', monospace";
  ctx.fillText('Học phần: Xử lý ảnh & Thị giác máy tính · SV: Phạm Bá Nam (20233745 - DCCNTT14.10)', margin, 44);

  ctx.strokeStyle = '#252a34';
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(margin, 54);
  ctx.lineTo(width - margin, 54);
  ctx.stroke();

  const qm = r.quality_metrics;
  ctx.fillStyle = '#38bdf8';
  ctx.font = "11px 'JetBrains Mono', monospace";
  ctx.fillText(
    `Chẩn đoán: ${r.diagnosis.title} | ${appliedText} | CII=${qm.cii.toFixed(2)}x | SSIM=${qm.ssim.toFixed(3)} | AMBE=${qm.ambe.toFixed(1)}`,
    margin,
    70
  );
}

function _drawReportPanel(ctx, p, layout) {
  const { cellW, cellH, headerH, labelH, margin } = layout;
  const x = margin + p.col * (cellW + margin);
  const y = headerH + margin + p.row * (cellH + labelH + margin);

  ctx.fillStyle = '#161a22';
  ctx.fillRect(x, y, cellW, labelH);

  ctx.fillStyle = p.color;
  ctx.font = "bold 11.5px 'JetBrains Mono', monospace";
  const labelTxt = ctx.measureText(p.title).width > cellW - 20 ? p.title.slice(0, 62) + '…' : p.title;
  ctx.fillText(labelTxt, x + 10, y + 21);

  ctx.fillStyle = p.bg;
  ctx.fillRect(x, y + labelH, cellW, cellH);

  const aspect = p.img.width / p.img.height;
  const boxAspect = cellW / cellH;
  let dw = cellW;
  let dh = cellH;
  let ox = 0;
  let oy = 0;
  if (aspect > boxAspect) {
    dh = cellW / aspect;
    oy = (cellH - dh) / 2;
  } else {
    dw = cellH * aspect;
    ox = (cellW - dw) / 2;
  }
  ctx.drawImage(p.img, x + ox, y + labelH + oy, dw, dh);

  ctx.strokeStyle = '#252a34';
  ctx.lineWidth = 1;
  ctx.strokeRect(x, y, cellW, cellH + labelH);
}

function _loadImageAsync(src) {
  return new Promise((resolve, reject) => {
    const img = new Image();
    img.onload = () => resolve(img);
    img.onerror = reject;
    img.src = src;
  });
}

function _triggerDownload(filename, href) {
  const link = document.createElement('a');
  link.download = filename;
  link.href = href;
  link.click();
}

