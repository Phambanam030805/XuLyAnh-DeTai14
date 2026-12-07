"""Thuật toán tăng cường độ sáng và độ tương phản ảnh:
1. Hiệu chỉnh Gamma (Power-Law LUT).
2. Biến đổi Logarit (Log Transformation LUT): s = 255 * ln(1 + k*r/255) / ln(1 + k).
3. Kéo giãn tương phản tuyến tính (Contrast Stretching — Percentile 2%–98%).
4. Cân bằng Histogram toàn cục (Global Histogram Equalization — CDF).
5. CLAHE (Contrast Limited Adaptive Histogram Equalization — không gian LAB).

Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import numpy as np
import cv2


def _is_color(image: np.ndarray) -> bool:
    return image.ndim == 3 and image.shape[2] >= 3


def _apply_lut(image: np.ndarray, table: np.ndarray, preserve_color: bool = True) -> np.ndarray:
    """Áp dụng Look-Up Table 256 mức lên kênh độ chói Y (YCrCb) hoặc từng kênh BGR."""
    if preserve_color and _is_color(image):
        ycrcb = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2YCrCb)
        ycrcb[:, :, 0] = cv2.LUT(ycrcb[:, :, 0], table)
        return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
    if _is_color(image):
        return cv2.LUT(image[:, :, :3], table)
    return cv2.LUT(image, table)


def apply_gamma_correction(
    image: np.ndarray,
    gamma: float = 1.0,
    preserve_color: bool = True,
) -> np.ndarray:
    """Biến đổi Gamma (Power-Law): s = 255 * (r / 255)^gamma."""
    gamma_val = max(0.05, min(float(gamma), 4.0))
    if abs(gamma_val - 1.0) < 1e-6:
        return image[:, :, :3].copy() if _is_color(image) else image.copy()

    table = np.array([
        np.clip(round(((i / 255.0) ** gamma_val) * 255.0), 0, 255)
        for i in range(256)
    ], dtype=np.uint8)
    return _apply_lut(image, table, preserve_color=preserve_color)


def apply_log_transform(
    image: np.ndarray,
    log_gain: float = 20.0,
    preserve_color: bool = True,
) -> np.ndarray:
    """Biến đổi Logarit chuẩn hóa [0, 255]: s = 255 * ln(1 + k * (r/255)) / ln(1 + k).

    Hiệu quả để mở rộng chi tiết vùng rất tối và nén dải động vùng sáng gắt.
    """
    k = max(1.0, min(float(log_gain), 255.0))
    denom = float(np.log1p(k))
    table = np.array([
        np.clip(round(255.0 * float(np.log1p(k * (i / 255.0))) / denom), 0, 255)
        for i in range(256)
    ], dtype=np.uint8)
    return _apply_lut(image, table, preserve_color=preserve_color)


def apply_contrast_stretching(
    image: np.ndarray,
    low_pct: float = 2.0,
    high_pct: float = 98.0,
    preserve_color: bool = True,
) -> np.ndarray:
    """Kéo giãn tương phản tuyến tính loại bỏ nhiễu ngoại lai hai đầu (Percentile 2%–98%)."""
    if _is_color(image) and preserve_color:
        ycrcb = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2YCrCb)
        y = ycrcb[:, :, 0].astype(np.float32)

        p_low = float(np.percentile(y, low_pct))
        p_high = float(np.percentile(y, high_pct))
        if p_high > p_low:
            ycrcb[:, :, 0] = np.clip((y - p_low) * (255.0 / (p_high - p_low)), 0, 255).astype(np.uint8)
            return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
        return image[:, :, :3].copy()

    if _is_color(image):
        out = image[:, :, :3].astype(np.float32)
        for c in range(3):
            ch = out[:, :, c]
            p_low = float(np.percentile(ch, low_pct))
            p_high = float(np.percentile(ch, high_pct))
            if p_high > p_low:
                out[:, :, c] = np.clip((ch - p_low) * (255.0 / (p_high - p_low)), 0, 255)
        return out.astype(np.uint8)

    img_f = image.astype(np.float32)
    p_low = float(np.percentile(img_f, low_pct))
    p_high = float(np.percentile(img_f, high_pct))
    if p_high > p_low:
        return np.clip((img_f - p_low) * (255.0 / (p_high - p_low)), 0, 255).astype(np.uint8)
    return image.copy()


def apply_histogram_equalization(
    image: np.ndarray,
    preserve_color: bool = True,
) -> np.ndarray:
    """Cân bằng Histogram toàn cục (Global HE) dựa trên hàm phân phối tích lũy CDF."""
    if _is_color(image):
        if preserve_color:
            ycrcb = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2YCrCb)
            ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
            return cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
        b, g, r = cv2.split(image[:, :, :3])
        return cv2.merge([cv2.equalizeHist(b), cv2.equalizeHist(g), cv2.equalizeHist(r)])

    gray = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return cv2.equalizeHist(gray)


def apply_clahe(
    image: np.ndarray,
    clip_limit: float = 2.0,
    tile_size: int = 8,
    preserve_color: bool = True,
) -> np.ndarray:
    """CLAHE — Contrast Limited Adaptive Histogram Equalization."""
    safe_clip = max(0.5, min(float(clip_limit), 10.0))
    safe_tile = max(2, min(int(tile_size), 32))
    clahe = cv2.createCLAHE(clipLimit=safe_clip, tileGridSize=(safe_tile, safe_tile))

    if _is_color(image):
        if preserve_color:
            lab = cv2.cvtColor(image[:, :, :3], cv2.COLOR_BGR2LAB)
            l_ch, a_ch, b_ch = cv2.split(lab)
            return cv2.cvtColor(cv2.merge([clahe.apply(l_ch), a_ch, b_ch]), cv2.COLOR_LAB2BGR)
        b, g, r = cv2.split(image[:, :, :3])
        return cv2.merge([clahe.apply(b), clahe.apply(g), clahe.apply(r)])

    gray = image if image.ndim == 2 else cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return clahe.apply(gray)


def apply_enhancement(
    image: np.ndarray,
    mode: str = "none",
    gamma: float = 1.0,
    log_gain: float = 20.0,
    clahe_clip: float = 2.0,
    clahe_tile: int = 8,
    preserve_color: bool = True,
) -> np.ndarray:
    """Điểm điều phối chung duy nhất cho mọi thuật toán tăng cường (dùng cho pipeline, compare và export)."""
    if mode == "gamma":
        return apply_gamma_correction(image, gamma, preserve_color=preserve_color)
    if mode == "log":
        return apply_log_transform(image, log_gain=log_gain, preserve_color=preserve_color)
    if mode == "stretch":
        return apply_contrast_stretching(image, 2.0, 98.0, preserve_color=preserve_color)
    if mode == "he":
        return apply_histogram_equalization(image, preserve_color=preserve_color)
    if mode == "both":
        temp = apply_gamma_correction(image, gamma, preserve_color=preserve_color)
        return apply_contrast_stretching(temp, 2.0, 98.0, preserve_color=preserve_color)
    if mode == "clahe":
        return apply_clahe(image, clip_limit=clahe_clip, tile_size=clahe_tile, preserve_color=preserve_color)
    return image[:, :, :3].copy() if _is_color(image) else image.copy()
