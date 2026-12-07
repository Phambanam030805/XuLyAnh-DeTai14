# Đề tài 14 — Nhóm 26
## Phân tích độ sáng và độ tương phản của ảnh bằng Histogram

| Thông tin | Chi tiết |
|-----------|----------|
| **Học phần** | Xử lý ảnh và Thị giác máy tính |
| **Mã đề tài** | 14 |
| **Nhóm** | 26 |
| **Sinh viên** | Phạm Bá Nam (MSV: 20233745 — Lớp: DCCNTT14.10) |
| **Giảng viên hướng dẫn** | Lê Đức Huy |

---

## Cấu trúc mã nguồn

```text
XuLyAnh/
├── main.py                  # FastAPI server (/api/analyze, /api/compare, /api/export-image)
├── kiemthu.py               # Benchmark thực nghiệm + Unit test bất biến toán học
├── requirements.txt         # Thư viện cần thiết (pinned versions)
├── README.md
│
├── xuly/                    # Package xử lý ảnh (tách gọn theo trách nhiệm)
│   ├── __init__.py          # Export công khai toàn bộ API
│   ├── tepanh.py            # Đọc/ghi ảnh, EXIF Orientation, Grayscale/RGBA/16-bit, Resize, Base64
│   ├── thongke.py           # Histogram, CDF, RGB, Mean (μ), Std (σ), Entropy, Clipping, Laplacian, SSIM
│   ├── phanloai.py          # Hệ luật chẩn đoán + Gamma thích nghi
│   ├── tangcuong.py         # Gamma LUT, Log Transform, Stretch (2%–98%), Global HE, CLAHE
│   ├── timbien.py           # Phát hiện biên Canny, Auto-threshold Median, Overlay biên
│   ├── anhmau.py            # Chuẩn bị 4 ảnh mẫu thực nghiệm (skimage.data hoặc fallback)
│   ├── luongchinh.py        # Pipeline phân tích chính 1 ảnh
│   └── sosanh.py            # Đối chứng song song 5 phương pháp
│
├── giaodien/                # Giao diện Web (HTML/CSS/JS module hóa)
│   ├── index.html           # Bố cục Workstation
│   ├── giaodien.css         # Stylesheet, scrollbar, slider và segmented button
│   └── js/
│       ├── bieudo.js        # Chart.js: Luma/RGB, Counts/PDF, đường CDF, ngưỡng 85/170
│       ├── keososanh.js     # Thanh kéo so sánh Trước/Sau + Pixel Probe (x, y, RGB, Y)
│       ├── sosanh.js        # Render tab So sánh 5 phương pháp
│       ├── xuatbaocao.js    # Xuất PNG Full-Res, Biểu đồ PNG, Ghép 2×2 PNG, CSV, Markdown
│       └── dieukhien.js     # Trạng thái AppState, upload, điều khiển tham số & DOM
│
└── samples/                 # 4 ảnh mẫu thực nghiệm có màu sắc thật
    ├── dark.jpg             # Rocket (640×427)       — μ ≈ 29.2, σ ≈ 23.6
    ├── bright.jpg           # Astronaut (512×512)    — μ ≈ 181.4, σ ≈ 70.4
    ├── low_contrast.jpg     # Chelsea haze (451×300) — μ ≈ 122.2, σ ≈ 19.9
    └── normal.jpg           # Coffee (600×400)       — μ ≈ 103.6, σ ≈ 58.1
```

---

## Công thức toán học áp dụng

### 1. Histogram, CDF & Thống kê ảnh

- **PDF chuẩn hóa:** $p(r_k) = \frac{n_k}{M \cdot N}$
- **Hàm phân phối tích lũy (CDF):** $c(r_k) = \sum_{j=0}^{k} p(r_j) \times 100\%$
- **Mean ($\mu$):** $\mu = \sum_{k=0}^{255} r_k \cdot p(r_k)$
- **Std ($\sigma$):** $\sigma = \sqrt{\sum_{k=0}^{255} (r_k - \mu)^2 \cdot p(r_k)}$
- **Shannon Entropy:** $H(X) = -\sum_{k=0}^{255} p(r_k)\log_2 p(r_k)$
- **Độ nét Laplacian:** $\text{Var}(\nabla^2 I)$
- **Chỉ số đánh giá chất lượng:** $\text{AMBE} = |\mu_{out} - \mu_{in}|$, $\text{CII} = \frac{\sigma_{out}}{\sigma_{in}}$, $\text{SSIM}(x, y) \in [0, 1]$

### 2. Hệ luật phân loại & Gamma thích nghi

| Điều kiện | Nhãn chẩn đoán | Đề xuất xử lý |
|-----------|----------------|---------------|
| $\mu < 85$ và $\sigma < 40$ | Tối & Tương phản thấp | Gamma thích nghi + Kéo giãn 2%–98% |
| $\mu > 170$ và $\sigma < 40$ | Quá sáng & Tương phản thấp | Gamma thích nghi + Kéo giãn 2%–98% |
| $\mu < 85$ | Ảnh thiếu sáng | Gamma thích nghi ($\gamma < 1$) |
| $\mu > 170$ | Ảnh quá sáng | Gamma thích nghi ($\gamma > 1$) |
| $\sigma < 40$ | Tương phản thấp | Kéo giãn tuyến tính 2%–98% |
| Còn lại | Ảnh đạt chuẩn | Không can thiệp |

$$\gamma_{\text{adaptive}} = \text{clip}\left(\frac{\ln(128 / 255)}{\ln(\max(\mu_{in}, 5) / 255)},\; 0.35,\; 2.40\right)$$

### 3. Năm thuật toán tăng cường hỗ trợ

1. **Gamma Correction (Power-Law LUT):** $s = 255 \cdot (r/255)^\gamma$ trên kênh độ chói $Y$ (`YCrCb`) hoặc RGB.
2. **Logarithmic Transform:** $s = 255 \cdot \frac{\ln(1 + k \cdot r/255)}{\ln(1 + k)}$ mở rộng chi tiết vùng tối.
3. **Contrast Stretching (Percentile 2%–98%):** $s = \frac{Y - p_2}{p_{98} - p_2} \times 255$ loại bỏ ngoại lai hai biên.
4. **Global Histogram Equalization (Global HE):** Cân bằng toàn cục dựa trên CDF trên kênh $Y$.
5. **CLAHE:** Cân bằng cục bộ theo lưới `tileGridSize` với giới hạn khuếch đại `clipLimit` trên kênh $L^*$ (`LAB`).

---

## Cài đặt, Chạy server & Kiểm thử

```bash
pip install -r requirements.txt
python main.py
```

Mở trình duyệt tại: **http://127.0.0.1:8000**

Chạy benchmark & toàn bộ unit test:

```bash
python kiemthu.py
```
