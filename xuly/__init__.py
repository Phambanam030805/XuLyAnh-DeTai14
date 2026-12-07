"""Package xuly: Các module xử lý ảnh chuẩn hóa cho Đề tài 14 (Nhóm 26)."""

from .anhmau import generate_default_samples
from .luongchinh import process_image_pipeline, resolve_strategy
from .phanloai import classify_image, compute_adaptive_gamma
from .sosanh import compare_all_methods
from .tangcuong import (
    apply_clahe,
    apply_contrast_stretching,
    apply_enhancement,
    apply_gamma_correction,
    apply_histogram_equalization,
    apply_log_transform,
)
from .tepanh import decode_image_bytes, encode_image_bytes, image_to_base64, resize_if_oversized
from .thongke import (
    compute_histogram_and_stats,
    compute_rgb_histograms,
    compute_ssim,
    ensure_grayscale,
)
from .timbien import apply_canny_edges, compute_auto_canny_thresholds, make_edge_overlay

__all__ = [
    "generate_default_samples",
    "process_image_pipeline",
    "resolve_strategy",
    "compare_all_methods",
    "classify_image",
    "compute_adaptive_gamma",
    "apply_gamma_correction",
    "apply_log_transform",
    "apply_contrast_stretching",
    "apply_histogram_equalization",
    "apply_clahe",
    "apply_enhancement",
    "decode_image_bytes",
    "encode_image_bytes",
    "image_to_base64",
    "resize_if_oversized",
    "ensure_grayscale",
    "compute_histogram_and_stats",
    "compute_rgb_histograms",
    "compute_ssim",
    "apply_canny_edges",
    "compute_auto_canny_thresholds",
    "make_edge_overlay",
]
