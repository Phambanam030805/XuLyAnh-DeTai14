"""Module chuẩn bị 4 ảnh mẫu thực nghiệm có màu sắc thật.

Ưu tiên sử dụng ảnh chụp thực tế từ bộ dữ liệu chuẩn thị giác máy tính (skimage.data:
rocket, astronaut, chelsea, coffee) với các biến đổi quang học chân thực để kiểm chứng
cả histogram độ sáng lẫn khả năng bảo toàn màu sắc trên không gian YCrCb / LAB.
Nếu môi trường đích chưa cài scikit-image và thiếu file mẫu, tự sinh ảnh màu tổng hợp thay thế.

Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import os
import cv2
import numpy as np


def _build_from_skimage(samples_dir: str, force: bool = False) -> bool:
    """Tạo 4 ảnh mẫu màu từ tập ảnh chụp thực tế tích hợp trong scikit-image."""
    try:
        from skimage import data
    except ImportError:
        return False

    paths = {
        "dark": os.path.join(samples_dir, "dark.jpg"),
        "bright": os.path.join(samples_dir, "bright.jpg"),
        "low": os.path.join(samples_dir, "low_contrast.jpg"),
        "normal": os.path.join(samples_dir, "normal.jpg"),
    }

    # 1. dark.jpg — Ảnh phóng tên lửa ban đêm thiếu sáng (rocket, giữ màu ánh lửa & bầu trời)
    if force or not os.path.exists(paths["dark"]):
        rocket_bgr = cv2.cvtColor(data.rocket(), cv2.COLOR_RGB2BGR)
        dark_f = np.power(rocket_bgr.astype(np.float32) / 255.0, 1.45) * 255.0 * 0.85
        dark_bgr = np.clip(dark_f, 0, 255).astype(np.uint8)
        cv2.imwrite(paths["dark"], dark_bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])

    # 2. bright.jpg — Ảnh phi hành gia dư sáng / cháy sáng (astronaut)
    if force or not os.path.exists(paths["bright"]):
        astro_bgr = cv2.cvtColor(data.astronaut(), cv2.COLOR_RGB2BGR)
        bright_f = np.power(astro_bgr.astype(np.float32) / 255.0, 0.35) * 255.0 * 0.92 + 28.0
        bright_bgr = np.clip(bright_f, 0, 255).astype(np.uint8)
        cv2.imwrite(paths["bright"], bright_bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])

    # 3. low_contrast.jpg — Ảnh chụp cận cảnh qua màn sương mờ (chelsea cat)
    if force or not os.path.exists(paths["low"]):
        cat_bgr = cv2.cvtColor(data.chelsea(), cv2.COLOR_RGB2BGR)
        low_f = cat_bgr.astype(np.float32) * 0.62 + 128.0 * 0.38
        low_bgr = np.clip(low_f, 0, 255).astype(np.uint8)
        cv2.imwrite(paths["low"], low_bgr, [cv2.IMWRITE_JPEG_QUALITY, 94])

    # 4. normal.jpg — Ảnh chụp cà phê & bánh tự nhiên cân bằng sáng (coffee)
    if force or not os.path.exists(paths["normal"]):
        coffee_bgr = cv2.cvtColor(data.coffee(), cv2.COLOR_RGB2BGR)
        cv2.imwrite(paths["normal"], coffee_bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])

    return True


def _make_color_fallback_scene(h: int, w: int, rng: np.random.Generator) -> np.ndarray:
    """Ảnh màu dự phòng nếu môi trường không có scikit-image và thiếu file mẫu sẵn."""
    y_grid = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    x_grid = np.linspace(0, 1, w, dtype=np.float32)[None, :]

    # Nền bầu trời ấm / gỗ tự nhiên có màu BGR thực
    b = 110 + 70 * (1 - y_grid) + 20 * np.sin(x_grid * np.pi)
    g = 125 + 45 * y_grid + 25 * np.cos(x_grid * 2 * np.pi)
    r = 155 + 50 * x_grid - 35 * y_grid
    scene = np.stack([b, g, r], axis=-1).astype(np.float32)

    # Thêm các khối cảnh màu ấm / lạnh và nhiễu tự nhiên
    cv2.circle(scene, (w // 2, h // 2), 95, (60, 145, 210), -1)
    cv2.circle(scene, (w // 2, h // 2), 95, (180, 220, 250), 2)
    scene[80:220, 45:190] = scene[80:220, 45:190] * 0.65 + np.array([35, 50, 20], dtype=np.float32)

    noise = cv2.GaussianBlur(rng.normal(0, 12, (h, w, 3)).astype(np.float32), (0, 0), 9)
    fine = rng.normal(0, 5, (h, w, 3)).astype(np.float32)
    return np.clip(scene + noise + fine, 0, 255)


def generate_default_samples(samples_dir: str = "samples", force: bool = False) -> None:
    """Đảm bảo 4 ảnh mẫu thực nghiệm luôn sẵn sàng trong thư mục samples/."""
    os.makedirs(samples_dir, exist_ok=True)
    expected = ["dark.jpg", "bright.jpg", "low_contrast.jpg", "normal.jpg"]
    if not force and all(os.path.exists(os.path.join(samples_dir, name)) for name in expected):
        return

    if _build_from_skimage(samples_dir, force=force):
        return

    # Fallback khi chạy ở môi trường tối giản không có scikit-image
    rng = np.random.default_rng(seed=42)
    base = _make_color_fallback_scene(480, 640, rng)

    specs = {
        "normal.jpg": np.clip(base, 0, 255).astype(np.uint8),
        "dark.jpg": np.clip(np.power(base / 255.0, 2.5) * 255.0 * 0.45, 0, 255).astype(np.uint8),
        "bright.jpg": np.clip(np.power(base / 255.0, 0.35) * 255.0 * 0.90 + 35.0, 0, 255).astype(np.uint8),
        "low_contrast.jpg": np.clip(base * 0.45 + 128.0 * 0.55, 0, 255).astype(np.uint8),
    }
    for fname, img in specs.items():
        path = os.path.join(samples_dir, fname)
        if force or not os.path.exists(path):
            cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 94])
