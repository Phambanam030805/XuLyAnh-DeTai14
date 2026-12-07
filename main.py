"""FastAPI Server - Đề tài 14, Nhóm 26, SV: Phạm Bá Nam (MSV: 20233745 - DCCNTT14.10)"""

import os
from typing import Optional, Tuple

import numpy as np
from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from xuly import (
    apply_enhancement,
    classify_image,
    compare_all_methods,
    compute_histogram_and_stats,
    decode_image_bytes,
    encode_image_bytes,
    ensure_grayscale,
    generate_default_samples,
    process_image_pipeline,
    resolve_strategy,
)

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB

app = FastAPI(title="Histogram & Contrast Analysis Lab - Đề tài 14", version="2.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("samples", exist_ok=True)
generate_default_samples("samples")

app.mount("/giaodien", StaticFiles(directory="giaodien"), name="giaodien")
app.mount("/samples", StaticFiles(directory="samples"), name="samples")


class ImageParams:
    """Gom nhóm tham số thuật toán dùng chung cho các API xử lý ảnh."""

    def __init__(
        self,
        sample_name: Optional[str] = Form(None),
        mode: str = Form("auto"),
        gamma: float = Form(1.0),
        log_gain: float = Form(20.0),
        canny_low: int = Form(50),
        canny_high: int = Form(150),
        canny_auto: bool = Form(False),
        clahe_clip: float = Form(2.0),
        clahe_tile: int = Form(8),
        preserve_color: bool = Form(True),
    ) -> None:
        self.sample_name = sample_name
        self.mode = mode
        self.gamma = gamma
        self.log_gain = log_gain
        self.canny_low = canny_low
        self.canny_high = canny_high
        self.canny_auto = canny_auto
        self.clahe_clip = clahe_clip
        self.clahe_tile = clahe_tile
        self.preserve_color = preserve_color


async def _load_input_image(
    file: Optional[UploadFile],
    sample_name: Optional[str],
) -> Tuple[np.ndarray, Optional[np.ndarray], bool]:
    """Đọc ảnh đầu vào từ tệp tải lên hoặc thư mục samples/."""
    if file and file.filename:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="Tệp ảnh vượt quá giới hạn 25 MB.")
        img, alpha, has_alpha = decode_image_bytes(content)
        if img is None:
            raise HTTPException(status_code=422, detail="Tệp ảnh không hợp lệ hoặc bị hỏng.")
        return img, alpha, has_alpha

    target = os.path.basename(sample_name) if sample_name else "normal.jpg"
    sample_path = os.path.join("samples", target)
    if not os.path.exists(sample_path):
        raise HTTPException(status_code=404, detail=f"Không tìm thấy ảnh mẫu: {target}")

    with open(sample_path, "rb") as f:
        img, alpha, has_alpha = decode_image_bytes(f.read())
    if img is None:
        raise HTTPException(status_code=500, detail=f"Không thể đọc ảnh mẫu: {target}")
    return img, alpha, has_alpha


@app.get("/favicon.ico", include_in_schema=False)
async def favicon() -> Response:
    return Response(status_code=204)


@app.get("/")
async def root() -> FileResponse:
    return FileResponse(os.path.join("giaodien", "index.html"))


@app.get("/api/samples")
async def get_sample_list():
    generate_default_samples("samples")
    return {
        "samples": [
            {"id": "dark.jpg", "name": "Thiếu sáng (Rocket)", "url": "/samples/dark.jpg"},
            {"id": "bright.jpg", "name": "Quá sáng (Astronaut)", "url": "/samples/bright.jpg"},
            {"id": "low_contrast.jpg", "name": "Tương phản thấp (Chelsea)", "url": "/samples/low_contrast.jpg"},
            {"id": "normal.jpg", "name": "Đạt chuẩn (Coffee)", "url": "/samples/normal.jpg"},
        ]
    }


@app.post("/api/analyze")
async def analyze_image(
    file: Optional[UploadFile] = File(None),
    p: ImageParams = Depends(),
):
    """Phân tích Histogram, chẩn đoán, tăng cường ảnh và phát hiện biên Canny."""
    image_in, _, has_alpha = await _load_input_image(file, p.sample_name)
    try:
        result = process_image_pipeline(
            image_in,
            mode=p.mode,
            gamma=p.gamma,
            canny_low=p.canny_low,
            canny_high=p.canny_high,
            canny_auto=p.canny_auto,
            clahe_clip=p.clahe_clip,
            clahe_tile=p.clahe_tile,
            log_gain=p.log_gain,
            preserve_color=p.preserve_color,
            has_alpha=has_alpha,
        )
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xử lý: {str(e)}")


@app.post("/api/compare")
async def compare_methods(
    file: Optional[UploadFile] = File(None),
    p: ImageParams = Depends(),
):
    """Chạy đối chứng song song 6 phương pháp tăng cường trên cùng một ảnh."""
    image_in, _, _ = await _load_input_image(file, p.sample_name)
    try:
        result = compare_all_methods(
            image_in,
            canny_low=p.canny_low,
            canny_high=p.canny_high,
            canny_auto=p.canny_auto,
            clahe_clip=p.clahe_clip,
            clahe_tile=p.clahe_tile,
            log_gain=p.log_gain,
            preserve_color=p.preserve_color,
        )
        return JSONResponse(content=result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi so sánh thuật toán: {str(e)}")


@app.post("/api/export-image")
async def export_full_resolution_image(
    file: Optional[UploadFile] = File(None),
    fmt: str = Form("png"),
    p: ImageParams = Depends(),
):
    """Xuất tệp ảnh kết quả ở đúng độ phân giải gốc ban đầu."""
    image_in, alpha, _ = await _load_input_image(file, p.sample_name)
    try:
        if p.mode == "auto":
            stats = compute_histogram_and_stats(ensure_grayscale(image_in))
            diagnosis = classify_image(stats["mean"], stats["std"])
            chosen_mode, actual_gamma = resolve_strategy(diagnosis, p.mode, p.gamma)
        else:
            chosen_mode, actual_gamma = p.mode, float(p.gamma)

        enhanced = apply_enhancement(
            image_in,
            mode=chosen_mode,
            gamma=actual_gamma,
            log_gain=p.log_gain,
            clahe_clip=p.clahe_clip,
            clahe_tile=p.clahe_tile,
            preserve_color=p.preserve_color,
        )
        ext = ".jpg" if fmt.lower() in ("jpg", "jpeg") else ".png"
        out_bytes = encode_image_bytes(enhanced, ext=ext, alpha=alpha, quality=96)
        media_type = "image/jpeg" if ext == ".jpg" else "image/png"
        return Response(
            content=out_bytes,
            media_type=media_type,
            headers={"Content-Disposition": f'attachment; filename="anh-sau-xu-ly-{chosen_mode}{ext}"'},
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Lỗi xuất ảnh: {str(e)}")


if __name__ == "__main__":
    import uvicorn

    print("Khoi chay tai http://127.0.0.1:8000 ...")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
