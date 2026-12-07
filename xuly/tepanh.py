"""Module xử lý tệp ảnh: giải mã EXIF/RGBA/Gray/16-bit, thu gọn kích thước và mã hóa.
Học phần: Xử lý ảnh và thị giác máy tính
Sinh viên: Phạm Bá Nam - MSV: 20233745 - Lớp: DCCNTT14.10 (Nhóm 26 - Đề tài 14)
"""

import base64
import io
from typing import Optional, Tuple

import cv2
import numpy as np


def _normalize_decoded_array(arr: np.ndarray) -> Tuple[np.ndarray, Optional[np.ndarray]]:
    """Chuẩn hóa mảng ảnh về uint8, giữ ảnh xám 1 kênh và tách kênh Alpha nếu có."""
    if arr.dtype == np.uint16:
        arr = (arr / 256).astype(np.uint8)
    elif arr.dtype != np.uint8:
        arr = np.clip(arr, 0, 255).astype(np.uint8)

    if arr.ndim == 2:
        return arr, None
    if arr.ndim == 3 and arr.shape[2] == 1:
        return arr[:, :, 0], None
    if arr.ndim == 3 and arr.shape[2] == 4:
        return arr[:, :, :3], arr[:, :, 3]
    return arr[:, :, :3], None


def decode_image_bytes(content: bytes) -> Tuple[Optional[np.ndarray], Optional[np.ndarray], bool]:
    """Giải mã bytes ảnh hỗ trợ xoay đúng EXIF, Grayscale 1 kênh, 16-bit và PNG RGBA.

    Trả về: (image_array, alpha_channel, has_alpha)
    """
    if not content:
        return None, None, False

    try:
        from PIL import Image, ImageOps

        with Image.open(io.BytesIO(content)) as pil_img:
            exif = pil_img.getexif()
            orientation = exif.get(274, 1) if exif else 1
            if orientation != 1 or pil_img.mode in ("P", "LA", "RGBA", "CMYK", "I;16"):
                pil_img = ImageOps.exif_transpose(pil_img)
                if pil_img.mode == "L":
                    return np.asarray(pil_img, dtype=np.uint8), None, False
                if pil_img.mode in ("LA", "RGBA"):
                    rgba = np.asarray(pil_img.convert("RGBA"), dtype=np.uint8)
                    bgr = cv2.cvtColor(rgba[:, :, :3], cv2.COLOR_RGB2BGR)
                    return bgr, rgba[:, :, 3].copy(), True
                rgb = np.asarray(pil_img.convert("RGB"), dtype=np.uint8)
                return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), None, False
    except Exception:
        pass

    raw = cv2.imdecode(np.frombuffer(content, np.uint8), cv2.IMREAD_UNCHANGED)
    if raw is None:
        return None, None, False
    img, alpha = _normalize_decoded_array(raw)
    return img, alpha, alpha is not None


def encode_image_bytes(
    img: np.ndarray,
    ext: str = ".png",
    alpha: Optional[np.ndarray] = None,
    quality: int = 95,
) -> bytes:
    """Mã hóa ma trận OpenCV ra bytes (.png hoặc .jpg), tự ghép kênh Alpha nếu là PNG."""
    ext_norm = ext.lower() if ext.startswith(".") else f".{ext.lower()}"
    if ext_norm == ".png":
        out = img
        if alpha is not None and img.ndim == 3 and img.shape[2] == 3 and alpha.shape[:2] == img.shape[:2]:
            out = cv2.merge([img[:, :, 0], img[:, :, 1], img[:, :, 2], alpha])
        ok, buf = cv2.imencode(".png", out)
    else:
        ok, buf = cv2.imencode(".jpg", img, [int(cv2.IMWRITE_JPEG_QUALITY), int(quality)])
    if not ok:
        raise ValueError("Không thể mã hóa ảnh đầu ra.")
    return buf.tobytes()


def image_to_base64(img: np.ndarray, ext: str = ".jpg") -> str:
    """Chuyển ảnh sang chuỗi Base64 Data URI để hiển thị trực tiếp trên trình duyệt."""
    raw = encode_image_bytes(img, ext=ext, quality=90)
    mime = "image/jpeg" if ext.lower() in (".jpg", ".jpeg") else "image/png"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('utf-8')}"


def resize_if_oversized(image: np.ndarray, max_dim: Optional[int] = 1400) -> Tuple[np.ndarray, bool]:
    """Thu gọn ảnh vượt quá max_dim để tăng tốc độ phân tích trên giao diện web."""
    if max_dim is None:
        return image, False
    h, w = image.shape[:2]
    longest = max(h, w)
    if longest <= max_dim:
        return image, False
    scale = max_dim / float(longest)
    new_w, new_h = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA), True

