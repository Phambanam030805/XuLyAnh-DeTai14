"""Module hệ quy tắc nhận biết chất lượng ảnh và tính Gamma thích nghi.
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import math
from typing import Dict, Any


def compute_adaptive_gamma(mean_val: float, target_mean: float = 128.0) -> float:
    """Tính hệ số Gamma thích nghi theo mục tiêu đưa độ sáng trung bình về target_mean (128).

    Công thức: gamma = ln(target_mean / 255) / ln(mean_val / 255)
    Giới hạn trong đoạn [0.35, 2.40] để tránh khuếch đại nhiễu hoặc bệt quá mức.
    """
    safe_mean = max(5.0, min(float(mean_val), 250.0))
    raw_gamma = math.log(target_mean / 255.0) / math.log(safe_mean / 255.0)
    clamped = max(0.35, min(raw_gamma, 2.40))
    return round(clamped, 2)


def classify_image(mean_val: float, std_val: float) -> Dict[str, Any]:
    """Quy tắc nhận biết trạng thái ảnh định lượng:
    - Ảnh tối: mu < 85
    - Ảnh quá sáng: mu > 170
    - Tương phản thấp: sigma < 40
    - Kết hợp tối & tương phản thấp: mu < 85 và sigma < 40
    - Ảnh đạt chuẩn: Nằm ngoài các ngưỡng cảnh báo trên.
    """
    is_dark = mean_val < 85.0
    is_bright = mean_val > 170.0
    is_low_contrast = std_val < 40.0

    if is_dark and is_low_contrast:
        rec_gamma = compute_adaptive_gamma(mean_val, target_mean=128.0)
        return {
            "status_key": "DARK_LOW_CONTRAST",
            "title": "Tối & Tương phản thấp",
            "badge_color": "rose",
            "recommended_mode": "both",
            "recommended_gamma": rec_gamma,
            "description": (
                f"Độ sáng trung bình thấp (μ={mean_val:.1f} < 85) và độ lệch chuẩn hẹp "
                f"(σ={std_val:.1f} < 40). Hệ luật tính γ thích nghi = {rec_gamma:.2f} "
                f"kết hợp kéo giãn tương phản 2%–98%."
            ),
        }
    elif is_dark:
        rec_gamma = compute_adaptive_gamma(mean_val, target_mean=128.0)
        return {
            "status_key": "DARK",
            "title": "Ảnh thiếu sáng",
            "badge_color": "amber",
            "recommended_mode": "gamma",
            "recommended_gamma": rec_gamma,
            "description": (
                f"Phổ histogram lệch trái (μ={mean_val:.1f} < 85). "
                f"Áp dụng Gamma thích nghi γ = {rec_gamma:.2f} trên kênh độ chói để kéo sáng."
            ),
        }
    elif is_bright and is_low_contrast:
        rec_gamma = compute_adaptive_gamma(mean_val, target_mean=128.0)
        return {
            "status_key": "OVEREXPOSED_LOW_CONTRAST",
            "title": "Quá sáng & Tương phản thấp",
            "badge_color": "orange",
            "recommended_mode": "both",
            "recommended_gamma": rec_gamma,
            "description": (
                f"Độ sáng trung bình cao (μ={mean_val:.1f} > 170) và dải tương phản hẹp "
                f"(σ={std_val:.1f} < 40). Kết hợp Gamma ghìm sáng γ = {rec_gamma:.2f} và kéo giãn 2%–98%."
            ),
        }
    elif is_bright:
        rec_gamma = compute_adaptive_gamma(mean_val, target_mean=128.0)
        return {
            "status_key": "OVEREXPOSED",
            "title": "Ảnh quá sáng",
            "badge_color": "orange",
            "recommended_mode": "gamma",
            "recommended_gamma": rec_gamma,
            "description": (
                f"Phổ histogram lệch phải (μ={mean_val:.1f} > 170), nguy cơ cháy sáng vùng cao. "
                f"Áp dụng Gamma thích nghi γ = {rec_gamma:.2f} để ghìm sáng và phục hồi chi tiết."
            ),
        }
    elif is_low_contrast:
        return {
            "status_key": "LOW_CONTRAST",
            "title": "Tương phản thấp",
            "badge_color": "sky",
            "recommended_mode": "stretch",
            "recommended_gamma": 1.0,
            "description": (
                f"Histogram co cụm quanh vùng giữa (σ={std_val:.1f} < 40). "
                "Khuyến nghị kéo giãn tương phản tuyến tính (Percentile 2%–98%) trên kênh độ chói."
            ),
        }
    else:
        return {
            "status_key": "BALANCED",
            "title": "Ảnh đạt chuẩn",
            "badge_color": "emerald",
            "recommended_mode": "none",
            "recommended_gamma": 1.0,
            "description": (
                f"Độ sáng (μ={mean_val:.1f}) và độ tương phản (σ={std_val:.1f}) phân bố cân đối "
                "trong dải động, không bắt buộc phải can thiệp."
            ),
        }
