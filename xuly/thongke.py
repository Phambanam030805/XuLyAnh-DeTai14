"""Module tính toán lược đồ mức xám (Histogram), CDF, thống kê cấp 1 và chỉ số SSIM.
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

from typing import Dict, Any, List, Optional
import numpy as np
import cv2


def ensure_grayscale(image: np.ndarray) -> np.ndarray:
    """Chuyển đổi ảnh BGR/BGRA sang mức xám uint8 2D theo chuẩn ITU-R BT.601."""
    if image is None:
        raise ValueError("Ảnh đầu vào không hợp lệ (None).")
    if image.ndim == 3:
        if image.shape[2] == 4:
            return cv2.cvtColor(image, cv2.COLOR_BGRA2GRAY)
        elif image.shape[2] == 3:
            return cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    return image.copy()


def compute_rgb_histograms(image: np.ndarray) -> Optional[Dict[str, List[int]]]:
    """Tính histogram 256 mức cho từng kênh màu R, G, B (nếu là ảnh màu)."""
    if image is None or image.ndim != 3 or image.shape[2] < 3:
        return None
    b_ch, g_ch, r_ch = cv2.split(image[:, :, :3])
    return {
        "r": [int(c) for c in np.histogram(r_ch, bins=256, range=(0, 256))[0]],
        "g": [int(c) for c in np.histogram(g_ch, bins=256, range=(0, 256))[0]],
        "b": [int(c) for c in np.histogram(b_ch, bins=256, range=(0, 256))[0]],
    }


def compute_ssim(gray_orig: np.ndarray, gray_enh: np.ndarray) -> float:
    """Tính chỉ số tương đồng cấu trúc SSIM (Wang et al., 2004) trên thang [0, 1].

    Dùng cửa sổ Gaussian 11×11 (sigma = 1.5), C1 = (0.01*255)^2, C2 = (0.03*255)^2.
    Tự động co kích thước cửa sổ nếu ảnh nhỏ hơn 11 px.
    """
    img1 = gray_orig.astype(np.float64)
    img2 = gray_enh.astype(np.float64)
    if img1.shape != img2.shape:
        img2 = cv2.resize(img2, (img1.shape[1], img1.shape[0]), interpolation=cv2.INTER_AREA)

    h, w = img1.shape[:2]
    k = min(11, h, w)
    if k % 2 == 0:
        k = max(3, k - 1)
    if min(h, w) < 3:
        return 1.0 if np.array_equal(gray_orig, gray_enh) else 0.0

    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2

    mu1 = cv2.GaussianBlur(img1, (k, k), 1.5)
    mu2 = cv2.GaussianBlur(img2, (k, k), 1.5)

    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu1_mu2 = mu1 * mu2

    sigma1_sq = np.maximum(0.0, cv2.GaussianBlur(img1 * img1, (k, k), 1.5) - mu1_sq)
    sigma2_sq = np.maximum(0.0, cv2.GaussianBlur(img2 * img2, (k, k), 1.5) - mu2_sq)
    sigma12 = cv2.GaussianBlur(img1 * img2, (k, k), 1.5) - mu1_mu2

    num = (2.0 * mu1_mu2 + c1) * (2.0 * sigma12 + c2)
    den = (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2)
    ssim_map = num / np.maximum(den, 1e-12)
    return round(float(np.clip(np.mean(ssim_map), 0.0, 1.0)), 4)


def compute_histogram_and_stats(
    gray_img: np.ndarray,
    color_img: Optional[np.ndarray] = None,
) -> Dict[str, Any]:
    """Tính Histogram, CDF (%), Mean, Std, Dải động, Entropy, tỷ lệ bão hòa và độ nét Laplacian."""
    gray = ensure_grayscale(gray_img)
    total_pixels = int(gray.size)

    hist_raw, _ = np.histogram(gray, bins=256, range=(0, 256))
    hist_counts: List[int] = [int(c) for c in hist_raw]
    pdf = hist_raw.astype(np.float64) / total_pixels
    cdf_pct: List[float] = [round(float(v), 2) for v in np.cumsum(pdf) * 100.0]

    gray_levels = np.arange(256, dtype=np.float64)
    mean_val = float(np.sum(gray_levels * pdf))

    variance = float(np.sum(((gray_levels - mean_val) ** 2) * pdf))
    std_val = float(np.sqrt(variance))

    min_val = int(np.min(gray))
    max_val = int(np.max(gray))
    dynamic_range = max_val - min_val

    nonzero_pdf = pdf[pdf > 0]
    entropy = float(-np.sum(nonzero_pdf * np.log2(nonzero_pdf)))

    black_clip_pct = round(float(np.count_nonzero(gray <= 2) / total_pixels * 100.0), 2)
    white_clip_pct = round(float(np.count_nonzero(gray >= 253) / total_pixels * 100.0), 2)
    laplacian_var = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 1)

    result: Dict[str, Any] = {
        "histogram": hist_counts,
        "cdf": cdf_pct,
        "mean": round(mean_val, 2),
        "std": round(std_val, 2),
        "min": min_val,
        "max": max_val,
        "dynamic_range": dynamic_range,
        "entropy": round(entropy, 3),
        "black_clip_pct": black_clip_pct,
        "white_clip_pct": white_clip_pct,
        "laplacian_var": laplacian_var,
        "total_pixels": total_pixels,
    }

    rgb_hist = compute_rgb_histograms(color_img) if color_img is not None else None
    if rgb_hist is not None:
        result["rgb_histograms"] = rgb_hist

    return result
