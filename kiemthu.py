"""Script kiem thu va benchmark toan dien cho De tai 14 - Nhom 26.
Chay: python kiemthu.py
"""

import os

import cv2
import numpy as np

from xuly import (
    apply_gamma_correction,
    apply_log_transform,
    compare_all_methods,
    compute_histogram_and_stats,
    compute_ssim,
    decode_image_bytes,
    encode_image_bytes,
    generate_default_samples,
    process_image_pipeline,
)
from xuly.phanloai import classify_image


def run_benchmark() -> None:
    generate_default_samples("samples")
    files = ["dark.jpg", "bright.jpg", "low_contrast.jpg", "normal.jpg"]

    print("=" * 108)
    print("  1. BENCHMARK THONG KE & CHAN DOAN HISTOGRAM - De tai 14 Nhom 26")
    print("=" * 108)
    print(f"{'Ten file':18} | {'Size':10} | {'Mean':6} | {'Std':6} | {'H(X)':5} | {'CII':5} | {'SSIM':6} | Chan doan")
    print("-" * 108)

    for filename in files:
        path = os.path.join("samples", filename)
        img = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        assert img is not None, f"Khong doc duoc {filename}"
        res = process_image_pipeline(img, mode="auto")
        s = res["original_stats"]
        d = res["diagnosis"]
        qm = res["quality_metrics"]
        info = res["image_info"]
        size_str = f"{info['width']}x{info['height']}"
        print(
            f"{filename:18} | {size_str:10} | {s['mean']:6.1f} | {s['std']:6.1f} | "
            f"{s['entropy']:5.2f} | {qm['cii']:5.2f} | {qm['ssim']:6.3f} | "
            f"{d['title']} (mode={res['applied_mode']}, g={res['applied_gamma']:.2f})"
        )

    print("\n  2. DOI CHUNG CAC PHUONG PHAP TREN low_contrast.jpg")
    print("-" * 108)
    img_lc = cv2.imread("samples/low_contrast.jpg")
    cmp_res = compare_all_methods(img_lc)
    for item in cmp_res["items"]:
        mark = " *" if item["method"] == cmp_res["recommended_best"] else "  "
        clip_t = item["black_clip_pct"] + item["white_clip_pct"]
        print(
            f"{mark} {item['label']:20s} | u={item['mean']:5.1f} | s={item['std']:5.1f} | "
            f"H={item['entropy']:4.2f} | CII={item['cii']:4.2f} | SSIM={item['ssim']:.3f} | "
            f"Clip={clip_t:4.1f}% | Canny={item['edge_pixels']:6,}"
        )


def run_unit_tests() -> None:
    print("\n  3. KIEM THU BAT BIEN TOAN HOC & CAC TRUONG HOP BIEN")
    print("-" * 108)

    sample = cv2.imread("samples/normal.jpg", cv2.IMREAD_GRAYSCALE)
    st = compute_histogram_and_stats(sample)
    pdf_sum = sum(st["histogram"]) / st["total_pixels"]
    assert abs(pdf_sum - 1.0) < 1e-6, f"PDF sum != 1: {pdf_sum}"
    assert abs(st["cdf"][-1] - 100.0) < 0.05, f"CDF[-1] != 100: {st['cdf'][-1]}"

    color = cv2.imread("samples/normal.jpg")
    g1 = apply_gamma_correction(color, gamma=1.0)
    assert np.array_equal(color, g1), "Gamma=1.0 khong duoc thay doi pixel"
    assert compute_ssim(sample, sample) == 1.0, "SSIM cua 2 anh giong nhau phai = 1.0"

    dark = cv2.imread("samples/dark.jpg")
    logged = apply_log_transform(dark, log_gain=20.0, preserve_color=True)
    assert logged.mean() > dark.mean(), "Log transform phai tang do sang anh toi"

    gray2d = np.random.default_rng(7).integers(30, 200, (90, 120), dtype=np.uint8)
    ok, buf_gray = cv2.imencode(".png", gray2d)
    assert ok
    dec_gray, alpha_g, has_alpha_g = decode_image_bytes(buf_gray.tobytes())
    assert dec_gray is not None and dec_gray.ndim == 2 and not has_alpha_g and alpha_g is None
    res_gray = process_image_pipeline(dec_gray, mode="he")
    assert res_gray["image_info"]["color_space"] == "Grayscale 8-bit"
    assert "rgb_histograms" not in res_gray["original_stats"]

    rgba = np.full((60, 80, 4), 100, dtype=np.uint8)
    rgba[:, :, 3] = 128
    ok, buf_rgba = cv2.imencode(".png", rgba)
    assert ok
    dec_bgr, alpha, has_alpha = decode_image_bytes(buf_rgba.tobytes())
    assert has_alpha and alpha is not None and alpha.shape == (60, 80)
    re_encoded = encode_image_bytes(dec_bgr, ext=".png", alpha=alpha)
    dec_back = cv2.imdecode(np.frombuffer(re_encoded, np.uint8), cv2.IMREAD_UNCHANGED)
    assert dec_back.shape == (60, 80, 4) and int(dec_back[0, 0, 3]) == 128

    tiny = np.full((8, 8, 3), 120, dtype=np.uint8)
    tiny[2:6, 2:6] = 200
    assert process_image_pipeline(tiny, mode="clahe", clahe_tile=16)["image_info"]["width"] == 8
    assert classify_image(210.0, 15.0)["status_key"] == "OVEREXPOSED_LOW_CONTRAST"
    assert process_image_pipeline(dark, mode="auto")["enhanced_diagnosis"]["status_key"] == "BALANCED"

    blank = np.zeros((64, 64, 3), dtype=np.uint8)
    res_blank = process_image_pipeline(blank, mode="auto")
    assert res_blank["edge_metrics"]["percentage_gain"] is None
    bad_img, _, _ = decode_image_bytes(b"corrupt-binary-data")
    assert bad_img is None

    print("  [OK] Tat ca 6 nhom unit test & edge-case PASS (100%).")
    print("=" * 108)


if __name__ == "__main__":
    run_benchmark()
    run_unit_tests()
