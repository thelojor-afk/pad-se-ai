"""Optional ONNX classifier adapter based on Let-It-Chessify's digital pipeline.

This module is deliberately lazy: Pad SE AI remains usable when OpenCV or
ONNX Runtime is unavailable. It classifies 64 already-cropped digital-board
squares; board localization/grid extraction is a separate stage.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODEL = ROOT / "models" / "chess_vision" / "square_classifier.onnx"
DEFAULT_LABELS = ROOT / "models" / "chess_vision" / "label_map.json"

LABEL_TO_FEN = {
    "Empty": "", "wK": "K", "wQ": "Q", "wR": "R", "wB": "B",
    "wN": "N", "wP": "P", "bK": "k", "bQ": "q", "bR": "r",
    "bB": "b", "bN": "n", "bP": "p",
}
DEFAULT_LABEL_MAP = {
    "Empty": 0, "wK": 1, "wQ": 2, "wR": 3, "wB": 4, "wN": 5,
    "wP": 6, "bK": 7, "bQ": 8, "bR": 9, "bB": 10, "bN": 11, "bP": 12,
}


def backend_status(model_path=None):
    """Report optional runtime/model readiness without importing heavy modules."""
    model = Path(model_path or os.environ.get("PADSE_CHESS_ONNX_MODEL", DEFAULT_MODEL))
    try:
        import cv2  # noqa: F401
        opencv = True
    except Exception:
        opencv = False
    try:
        import numpy  # noqa: F401
        numpy_ready = True
    except Exception:
        numpy_ready = False
    try:
        import onnxruntime  # noqa: F401
        onnx = True
    except Exception:
        onnx = False
    return {
        "ok": bool(opencv and numpy_ready and onnx and model.is_file()),
        "opencv": opencv,
        "numpy": numpy_ready,
        "onnxruntime": onnx,
        "model": str(model),
        "model_found": model.is_file(),
        "mode": "digital_screenshot",
    }


def _preprocess_crop(image, file_index, rank_index):
    """Match upstream digital-model preprocessing; input is a PIL image."""
    import cv2
    import numpy as np
    from PIL import Image

    if not isinstance(image, Image.Image):
        raise TypeError("Setiap crop harus berupa objek PIL.Image.")
    gray = np.asarray(image.convert("L"), dtype=np.float32)
    if gray.ndim != 2 or gray.size == 0:
        raise ValueError("Crop petak catur kosong atau tidak valid.")
    h, w = gray.shape
    if h < 8 or w < 8:
        raise ValueError("Crop petak minimal berukuran 8x8 piksel.")
    corners = np.concatenate((
        gray[:4, :4].ravel(), gray[:4, -4:].ravel(),
        gray[-4:, :4].ravel(), gray[-4:, -4:].ravel(),
    ))
    is_light = (file_index + rank_index) % 2 == 1
    target = 200.0 if is_light else 100.0
    gray = np.clip(gray + (target - float(corners.mean())), 0, 255).astype("uint8")
    gray = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4)).apply(gray)
    # The upstream training pipeline uses Pillow LANCZOS after CLAHE.
    # Keep this exact resize path; OpenCV Lanczos4 is not pixel-identical.
    resized = Image.fromarray(gray, mode="L").resize(
        (64, 64), resample=Image.Resampling.LANCZOS
    )
    arr = np.asarray(resized, dtype="float32") / 255.0
    arr = (arr - 0.5) / 0.5
    return arr[np.newaxis, np.newaxis, :, :]


def classify_digital_crops(crops_by_square, model_path=None, label_map_path=None):
    """Classify a mapping of python-chess square indexes to PIL square crops.

    Returns labels/confidences only. It does not invent turn, castling or
    en-passant history; callers must set those game-state fields separately.
    """
    import numpy as np
    import onnxruntime as ort

    model = Path(model_path or os.environ.get("PADSE_CHESS_ONNX_MODEL", DEFAULT_MODEL))
    labels_file = Path(label_map_path or os.environ.get("PADSE_CHESS_LABEL_MAP", DEFAULT_LABELS))
    if not model.is_file():
        raise FileNotFoundError(f"Model ONNX belum tersedia: {model}")
    label_map = DEFAULT_LABEL_MAP
    if labels_file.is_file():
        label_map = json.loads(labels_file.read_text(encoding="utf-8"))
    if set(label_map) != set(LABEL_TO_FEN):
        raise ValueError("Label map model tidak cocok dengan 13 kelas Chess Vision.")
    idx_to_label = {int(index): label for label, index in label_map.items()}

    session = ort.InferenceSession(
        str(model),
        providers=["CPUExecutionProvider"],
    )
    input_name = session.get_inputs()[0].name
    ordered = sorted(crops_by_square)
    if any(not isinstance(sq, int) or sq < 0 or sq > 63 for sq in ordered):
        raise ValueError("Kunci crops harus indeks petak python-chess (0..63).")
    batch = np.concatenate([
        _preprocess_crop(crops_by_square[sq], sq % 8, sq // 8)
        for sq in ordered
    ], axis=0)
    logits = session.run(None, {input_name: batch})[0]
    logits = logits - logits.max(axis=1, keepdims=True)
    probs = np.exp(logits)
    probs = probs / probs.sum(axis=1, keepdims=True)

    result = {}
    for row, square in enumerate(ordered):
        index = int(np.argmax(probs[row]))
        label = idx_to_label[index]
        result[square] = {
            "label": label,
            "fen_piece": LABEL_TO_FEN[label],
            "confidence": float(probs[row, index]),
            "needs_review": float(probs[row, index]) < 0.70,
        }
    return result
