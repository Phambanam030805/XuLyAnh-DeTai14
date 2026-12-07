/**
 * Module đối chiếu trực tiếp (Split Slider Trước/Sau) và Pixel Probe soi tọa độ RGB/Y.
 * Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
 */

const probeOrigCanvas = document.createElement('canvas');
const probeEnhCanvas = document.createElement('canvas');
let probeReady = false;
let isDraggingSplit = false;

function updateSplitDivider(ratio) {
  AppState.splitRatio = Math.max(0.0, Math.min(1.0, ratio));
  const pct = (AppState.splitRatio * 100).toFixed(2);
  const clipEl = document.getElementById('splitOrigClip');
  const divEl = document.getElementById('splitDivider');
  if (clipEl) clipEl.style.clipPath = `inset(0 ${(100 - parseFloat(pct)).toFixed(2)}% 0 0)`;
  if (divEl) divEl.style.left = `${pct}%`;
}

function setupSplitInteractions() {
  const frame = document.getElementById('splitFrame');
  const stage = document.getElementById('splitStage');
  const probeEl = document.getElementById('pixelProbe');
  if (!frame || !stage) return;

  const updateFromClientX = (clientX) => {
    const rect = frame.getBoundingClientRect();
    if (rect.width > 0) updateSplitDivider((clientX - rect.left) / rect.width);
  };

  stage.addEventListener('mousedown', (e) => { isDraggingSplit = true; updateFromClientX(e.clientX); });
  window.addEventListener('mouseup', () => { isDraggingSplit = false; });
  window.addEventListener('mousemove', (e) => { if (isDraggingSplit) updateFromClientX(e.clientX); });

  stage.addEventListener('touchstart', (e) => {
    isDraggingSplit = true;
    if (e.touches[0]) updateFromClientX(e.touches[0].clientX);
  }, { passive: true });
  window.addEventListener('touchend', () => { isDraggingSplit = false; });
  window.addEventListener('touchmove', (e) => {
    if (isDraggingSplit && e.touches[0]) updateFromClientX(e.touches[0].clientX);
  }, { passive: true });

  frame.addEventListener('mousemove', (e) => {
    if (!probeReady || !probeEl) return;
    const rect = frame.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) return;

    const nx = Math.floor(((e.clientX - rect.left) / rect.width) * probeOrigCanvas.width);
    const ny = Math.floor(((e.clientY - rect.top) / rect.height) * probeOrigCanvas.height);
    if (nx < 0 || ny < 0 || nx >= probeOrigCanvas.width || ny >= probeOrigCanvas.height) return;

    const p1 = probeOrigCanvas.getContext('2d').getImageData(nx, ny, 1, 1).data;
    const p2 = probeEnhCanvas.getContext('2d').getImageData(nx, ny, 1, 1).data;
    const y1 = Math.round(0.299 * p1[0] + 0.587 * p1[1] + 0.114 * p1[2]);
    const y2 = Math.round(0.299 * p2[0] + 0.587 * p2[1] + 0.114 * p2[2]);

    probeEl.innerText = `(${nx}, ${ny}) | Gốc: RGB(${p1[0]},${p1[1]},${p1[2]}) Y=${y1} → Sau: RGB(${p2[0]},${p2[1]},${p2[2]}) Y=${y2}`;
  });
}

function loadProbeCanvases(origSrc, enhSrc) {
  probeReady = false;
  const imgA = new Image();
  const imgB = new Image();
  let loaded = 0;

  const done = () => {
    loaded += 1;
    if (loaded < 2) return;
    probeOrigCanvas.width = imgA.naturalWidth;
    probeOrigCanvas.height = imgA.naturalHeight;
    probeOrigCanvas.getContext('2d').drawImage(imgA, 0, 0);

    probeEnhCanvas.width = imgB.naturalWidth;
    probeEnhCanvas.height = imgB.naturalHeight;
    probeEnhCanvas.getContext('2d').drawImage(imgB, 0, 0);
    probeReady = true;
  };

  imgA.onload = done;
  imgB.onload = done;
  imgA.src = origSrc;
  imgB.src = enhSrc;
}

