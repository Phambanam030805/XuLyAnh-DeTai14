/**
 * Module đối chứng song song các phương pháp tăng cường trên cùng một ảnh (/api/compare).
 * Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
 */

async function fetchComparison() {
  const loading = document.getElementById('loadingIndicator');
  const overlay = document.getElementById('gridOverlay');
  loading?.classList.remove('hidden');
  overlay?.classList.remove('hidden');

  try {
    const res = await fetch('/api/compare', { method: 'POST', body: buildInputFormData() });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    AppState.cachedCompare = data;
    AppState.compareDirty = false;
    renderComparisonView(data);
  } catch (err) {
    console.error('Lỗi so sánh thuật toán:', err);
  } finally {
    loading?.classList.add('hidden');
    overlay?.classList.add('hidden');
  }
}

function renderComparisonView(data) {
  const cardsGrid = document.getElementById('compareCardsGrid');
  const tbody = document.getElementById('compareTableBody');
  const meta = document.getElementById('compareMeta');
  if (!cardsGrid || !tbody) return;

  if (meta) {
    meta.innerText = `Chẩn đoán: ${data.diagnosis.title} · Thời gian chạy song song: ${data.elapsed_ms.toFixed(1)} ms`;
  }

  cardsGrid.innerHTML = data.items.map(item => {
    const isBest = item.method === data.recommended_best;
    const borderCls = isBest ? 'border-emerald-500/70' : 'border-[#252a34]';
    const badge = isBest
      ? '<span class="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 text-[9px] font-mono">Tối ưu</span>'
      : '';
    return `
      <div class="rounded border ${borderCls} bg-[#0e1116] overflow-hidden flex flex-col">
        <div class="px-2.5 py-1.5 border-b border-[#222730] flex items-center justify-between gap-1 bg-[#161a22]">
          <span class="text-[11px] font-medium text-zinc-200 truncate">${item.label}</span>
          ${badge}
        </div>
        <div class="h-36 flex items-center justify-center p-1.5 img-canvas-box">
          <img src="${item.image}" alt="${item.label}" class="max-h-full max-w-full object-contain">
        </div>
        <div class="px-2.5 py-1 border-t border-[#222730] text-[9.5px] font-mono text-zinc-400 flex justify-between tabular-nums">
          <span>μ=${item.mean.toFixed(1)} σ=${item.std.toFixed(1)}</span>
          <span>SSIM=${item.ssim.toFixed(3)} · CII=${item.cii.toFixed(2)}×</span>
        </div>
      </div>`;
  }).join('');

  tbody.innerHTML = data.items.map(item => {
    const isBest = item.method === data.recommended_best;
    const rowCls = isBest ? 'bg-emerald-950/20 text-zinc-100' : '';
    const clipTotal = (item.black_clip_pct + item.white_clip_pct).toFixed(1);
    return `
      <tr class="${rowCls}">
        <td class="py-1.5 font-sans font-medium ${isBest ? 'text-emerald-300' : 'text-zinc-300'}">${item.label}</td>
        <td class="text-right">${item.mean.toFixed(1)}</td>
        <td class="text-right">${item.std.toFixed(1)}</td>
        <td class="text-right">${item.entropy.toFixed(2)}</td>
        <td class="text-right text-sky-400">${item.cii.toFixed(2)}×</td>
        <td class="text-right">${item.ambe.toFixed(1)}</td>
        <td class="text-right text-emerald-400">${item.ssim.toFixed(3)}</td>
        <td class="text-right">${clipTotal}%</td>
        <td class="text-right">${item.edge_pixels.toLocaleString()}</td>
        <td class="text-right">${item.laplacian_var.toFixed(0)}</td>
      </tr>`;
  }).join('');
}

