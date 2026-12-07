"""Module điều phối luồng xử lý và phân tích ảnh chính (Pipeline 1 ảnh).
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import time
from typing import Any, Dict, Optional, Tuple

import numpy as np

from .phanloai import classify_image
from .tangcuong import apply_enhancement
from .tepanh import image_to_base64, resize_if_oversized
from .thongke import compute_histogram_and_stats, compute_ssim, ensure_grayscale
from .timbien import apply_canny_edges, compute_auto_canny_thresholds, make_edge_overlay


def resolve_strategy(diagnosis: Dict[str, Any], mode: str, gamma: float) -> Tuple[str, float]:
    """Xác định phương pháp và hệ số Gamma thực thi từ chế độ Auto hoặc thủ công."""
    if mode != "auto":
        return mode, float(gamma)
    rec_mode = diagnosis["recommended_mode"]
    if rec_mode in ("gamma", "both"):
        return rec_mode, float(diagnosis["recommended_gamma"])
    if rec_mode == "stretch":
        return "stretch", float(gamma)
    return "none", 1.0


def process_image_pipeline(
    image_bgr: np.ndarray,
    mode: str = "auto",
    gamma: float = 1.0,
    canny_low: int = 50,
    canny_high: int = 150,
    canny_auto: bool = False,
    clahe_clip: float = 2.0,
    clahe_tile: int = 8,
    log_gain: float = 20.0,
    preserve_color: bool = True,
    max_dim: Optional[int] = 1400,
    has_alpha: bool = False,
) -> Dict[str, Any]:
    """Thực thi 5 bước xử lý: Chuẩn hóa -> Chẩn đoán -> Tăng cường -> Canny -> Đóng gói."""
    t0 = time.perf_counter()

    # 1. Thu gọn bản xem trước nếu ảnh quá lớn
    orig_h, orig_w = image_bgr.shape[:2]
    work_img, was_resized = resize_if_oversized(image_bgr, max_dim=max_dim)
    h, w = work_img.shape[:2]
    channels = 1 if work_img.ndim == 2 else int(work_img.shape[2])

    # 2. Thống kê và chẩn đoán ảnh gốc
    gray_orig = ensure_grayscale(work_img)
    orig_stats = compute_histogram_and_stats(gray_orig, color_img=work_img if channels >= 3 else None)
    diagnosis = classify_image(orig_stats["mean"], orig_stats["std"])

    # 3. Áp dụng thuật toán tăng cường
    chosen_mode, actual_gamma = resolve_strategy(diagnosis, mode, gamma)
    enhanced_img = apply_enhancement(
        work_img,
        mode=chosen_mode,
        gamma=actual_gamma,
        log_gain=log_gain,
        clahe_clip=clahe_clip,
        clahe_tile=clahe_tile,
        preserve_color=preserve_color,
    )
    gray_enh = ensure_grayscale(enhanced_img)
    enh_stats = compute_histogram_and_stats(gray_enh, color_img=enhanced_img if channels >= 3 else None)

    # 4. Phát hiện biên Canny & tạo ảnh phủ biên
    if canny_auto:
        eff_low, eff_high = compute_auto_canny_thresholds(gray_orig)
    else:
        eff_low = max(1, min(int(canny_low), 254))
        eff_high = max(eff_low + 1, min(int(canny_high), 255))

    canny_orig_img, canny_orig_m = apply_canny_edges(gray_orig, eff_low, eff_high)
    canny_enh_img, canny_enh_m = apply_canny_edges(gray_enh, eff_low, eff_high)

    overlay_orig = make_edge_overlay(work_img, canny_orig_img, color=(56, 189, 248))
    overlay_enh = make_edge_overlay(enhanced_img, canny_enh_img, color=(153, 211, 52))

    # 5. Tổng hợp chỉ số đánh giá (Edge Gain, AMBE, CII, SSIM)
    p_orig, p_enh = canny_orig_m["edge_pixels"], canny_enh_m["edge_pixels"]
    pct_gain = None if p_orig < 100 else round(((p_enh - p_orig) / p_orig) * 100.0, 1)

    color_label = "RGBA 8-bit" if has_alpha else ("RGB 8-bit" if channels >= 3 else "Grayscale 8-bit")

    return {
        "image_info": {
            "width": w,
            "height": h,
            "original_width": orig_w,
            "original_height": orig_h,
            "was_resized": was_resized,
            "channels": channels,
            "has_alpha": has_alpha,
            "color_space": color_label,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        },
        "applied_mode": chosen_mode,
        "applied_gamma": actual_gamma,
        "applied_log_gain": round(float(log_gain), 1),
        "applied_canny_low": eff_low,
        "applied_canny_high": eff_high,
        "preserve_color": preserve_color,
        "clahe_clip": round(float(clahe_clip), 1),
        "clahe_tile": int(clahe_tile),
        "diagnosis": diagnosis,
        "enhanced_diagnosis": classify_image(enh_stats["mean"], enh_stats["std"]),
        "original_stats": orig_stats,
        "enhanced_stats": enh_stats,
        "quality_metrics": {
            "ambe": round(abs(enh_stats["mean"] - orig_stats["mean"]), 2),
            "cii": round(enh_stats["std"] / max(orig_stats["std"], 1e-6), 2),
            "ssim": compute_ssim(gray_orig, gray_enh),
            "entropy_gain": round(enh_stats["entropy"] - orig_stats["entropy"], 3),
        },
        "edge_metrics": {
            "original_pixels": p_orig,
            "original_density": canny_orig_m["edge_density_percent"],
            "enhanced_pixels": p_enh,
            "enhanced_density": canny_enh_m["edge_density_percent"],
            "delta_pixels": p_enh - p_orig,
            "percentage_gain": pct_gain,
        },
        "images": {
            "original": image_to_base64(work_img),
            "enhanced": image_to_base64(enhanced_img),
            "canny_original": image_to_base64(canny_orig_img, ".png"),
            "canny_enhanced": image_to_base64(canny_enh_img, ".png"),
            "canny_original_overlay": image_to_base64(overlay_orig),
            "canny_enhanced_overlay": image_to_base64(overlay_enh),
        },
    }
