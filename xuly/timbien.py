"""Module phát hiện biên Canny, tính ngưỡng tự động theo Median và tạo ảnh phủ biên.
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

from typing import Tuple, Dict, Any
import numpy as np
import cv2
from .thongke import ensure_grayscale


def compute_auto_canny_thresholds(gray: np.ndarray, sigma: float = 0.33) -> Tuple[int, int]:
    """Ước lượng ngưỡng kép Canny tự động dựa trên trung vị mức xám (Otsu/Median heuristic)."""
    v = float(np.median(gray))
    low = int(max(10, (1.0 - sigma) * v))
    high = int(min(255, max(low + 20, (1.0 + sigma) * v)))
    return low, high


def apply_canny_edges(
    image: np.ndarray,
    low_thresh: int = 50,
    high_thresh: int = 150,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Phát hiện biên Canny và đo lường số pixel biên, mật độ biên (%).

    Quy trình:
    1. Chuyển ảnh sang mức xám và làm mịn bằng GaussianBlur (5x5, sigma=1.0).
    2. cv2.Canny với ngưỡng kép low_thresh và high_thresh.
    3. Đếm số điểm ảnh biên (pixel khác 0).
    """
    gray = ensure_grayscale(image)
    blurred = cv2.GaussianBlur(gray, (5, 5), 1.0)
    edges = cv2.Canny(blurred, int(low_thresh), int(high_thresh))

    edge_pixels = int(np.count_nonzero(edges))
    total_pixels = int(edges.size)
    edge_density = round((edge_pixels / total_pixels) * 100.0, 2)

    return edges, {
        "edge_pixels": edge_pixels,
        "edge_density_percent": edge_density,
        "total_pixels": total_pixels,
    }


def make_edge_overlay(
    base_bgr: np.ndarray,
    edges: np.ndarray,
    color: Tuple[int, int, int] = (232, 189, 56),
) -> np.ndarray:
    """Phủ trực tiếp các điểm biên Canny lên ảnh nền đã hạ nhẹ độ sáng để kiểm chứng biên thật vs nhiễu."""
    if base_bgr.ndim == 2:
        canvas = cv2.cvtColor(base_bgr, cv2.COLOR_GRAY2BGR)
    else:
        canvas = base_bgr[:, :, :3].copy()

    # Giảm nhẹ độ sáng nền xuống 45% để đường biên nổi rõ
    overlay = (canvas.astype(np.float32) * 0.45).astype(np.uint8)
    mask = edges > 0
    overlay[mask] = color  # Mặc định BGR ~(232, 189, 56) tương ứng cyan/sky nổi bật
    return overlay
