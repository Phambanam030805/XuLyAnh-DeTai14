"""Module đối chứng song song 6 phương pháp tăng cường (7 trạng thái) trên cùng một ảnh.
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import time
from typing import Any, Dict

import numpy as np

from .phanloai import classify_image, compute_adaptive_gamma
from .tangcuong import apply_enhancement
from .tepanh import image_to_base64, resize_if_oversized
from .thongke import compute_histogram_and_stats, compute_ssim, ensure_grayscale
from .timbien import apply_canny_edges, compute_auto_canny_thresholds


def compare_all_methods(
    image_bgr: np.ndarray,
    canny_low: int = 50,
    canny_high: int = 150,
    canny_auto: bool = False,
    clahe_clip: float = 2.0,
    clahe_tile: int = 8,
    log_gain: float = 20.0,
    preserve_color: bool = True,
) -> Dict[str, Any]:
    """Chạy song song Gốc + Gamma thích nghi + Logarit + Stretch + Global HE + CLAHE."""
    t0 = time.perf_counter()
    work_img, _ = resize_if_oversized(image_bgr, max_dim=900)
    gray_orig = ensure_grayscale(work_img)
    orig_stats = compute_histogram_and_stats(gray_orig)
    diagnosis = classify_image(orig_stats["mean"], orig_stats["std"])

    adaptive_g = compute_adaptive_gamma(orig_stats["mean"], target_mean=128.0)

    if canny_auto:
        eff_low, eff_high = compute_auto_canny_thresholds(gray_orig)
    else:
        eff_low = max(1, min(int(canny_low), 254))
        eff_high = max(eff_low + 1, min(int(canny_high), 255))

    specs = [
        ("none", "Ảnh gốc"),
        ("gamma", f"Gamma (γ={adaptive_g:.2f})"),
        ("log", f"Logarit (k={int(round(log_gain))})"),
        ("stretch", "Stretch 2%–98%"),
        ("both", f"Gamma ({adaptive_g:.2f}) + Stretch"),
        ("he", "Global HE"),
        ("clahe", f"CLAHE ({clahe_clip:.1f}, {clahe_tile}×{clahe_tile})"),
    ]

    items = []
    best_method = "none"
    best_score = -1e9

    for m_key, m_label in specs:
        enh = apply_enhancement(
            work_img,
            mode=m_key,
            gamma=adaptive_g,
            log_gain=log_gain,
            clahe_clip=clahe_clip,
            clahe_tile=clahe_tile,
            preserve_color=preserve_color,
        )
        g_enh = ensure_grayscale(enh)
        st = compute_histogram_and_stats(g_enh)
        _, cm = apply_canny_edges(g_enh, eff_low, eff_high)

        ambe = round(abs(st["mean"] - orig_stats["mean"]), 2)
        cii = round(st["std"] / max(orig_stats["std"], 1e-6), 2)
        ssim_val = compute_ssim(gray_orig, g_enh)
        clip_total = st["black_clip_pct"] + st["white_clip_pct"]

        if m_key != "none":
            brightness_penalty = abs(st["mean"] - 128.0) * 0.03
            score = st["entropy"] + min(cii, 3.0) * 0.6 + ssim_val * 2.0 - clip_total * 0.25 - brightness_penalty
            if score > best_score:
                best_score = score
                best_method = m_key

        items.append({
            "method": m_key,
            "label": m_label,
            "image": image_to_base64(enh),
            "mean": st["mean"],
            "std": st["std"],
            "entropy": st["entropy"],
            "dynamic_range": st["dynamic_range"],
            "black_clip_pct": st["black_clip_pct"],
            "white_clip_pct": st["white_clip_pct"],
            "laplacian_var": st["laplacian_var"],
            "edge_pixels": cm["edge_pixels"],
            "edge_density": cm["edge_density_percent"],
            "ambe": ambe,
            "cii": cii,
            "ssim": ssim_val,
        })

    if diagnosis["status_key"] == "BALANCED":
        best_method = "none"

    return {
        "diagnosis": diagnosis,
        "recommended_best": best_method,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "items": items,
    }

