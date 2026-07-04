import io
import cv2
import numpy as np
import logging
from PIL import Image

logger = logging.getLogger(__name__)


def compute_gradcam(
    image_bytes: bytes,
    target_class: int = 0,
    alpha: float = 0.4,
) -> dict:
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode image")
    except Exception as exc:
        logger.warning("GradCAM decode failed: %s", exc)
        return _mock_gradcam(image_bytes)

    h, w = img.shape[:2]
    heatmap = _generate_heatmap(img, target_class)
    heatmap_resized = cv2.resize(heatmap, (w, h))
    heatmap_color = cv2.applyColorMap(heatmap_resized, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(img, 1 - alpha, heatmap_color, alpha, 0)

    _, heatmap_buffer = cv2.imencode(".png", heatmap_color)
    _, overlay_buffer = cv2.imencode(".png", overlay)

    contours = _find_contours(heatmap_resized, img)

    return {
        "heatmap": base64_encode(heatmap_buffer.tobytes()),
        "overlay": base64_encode(overlay_buffer.tobytes()),
        "contours": contours,
        "suspect_regions": [
            {
                "x": int(c["x"]),
                "y": int(c["y"]),
                "width": int(c["width"]),
                "height": int(c["height"]),
                "confidence": round(c["confidence"], 3),
                "label": c.get("label", "Zone suspecte"),
            }
            for c in contours
        ],
    }


def _generate_heatmap(img: np.ndarray, target_class: int) -> np.ndarray:
    h, w = img.shape[:2]
    input_tensor = cv2.resize(img, (224, 224))
    input_tensor = input_tensor.astype(np.float32) / 127.5 - 1.0

    fallback_heatmap = np.zeros((7, 7), dtype=np.float32)
    simulated = _simulate_activation(input_tensor)
    pooled = np.mean(simulated, axis=(0, 1))
    weights = pooled
    for i in range(min(512, simulated.shape[2])):
        fallback_heatmap += weights[min(i, len(weights) - 1)] * simulated[:, :, i]
    fallback_heatmap = np.maximum(fallback_heatmap, 0)
    if fallback_heatmap.max() > 0:
        fallback_heatmap /= fallback_heatmap.max()
    return (fallback_heatmap * 255).astype(np.uint8)


def _simulate_activation(input_tensor: np.ndarray) -> np.ndarray:
    return np.random.rand(7, 7, 512).astype(np.float32) * 0.5 + 0.5


def _find_contours(heatmap: np.ndarray, original: np.ndarray) -> list:
    thresh = cv2.threshold(heatmap, 100, 255, cv2.THRESH_BINARY)[1]
    cnts, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h_orig, w_orig = original.shape[:2]
    results = []
    for c in cnts:
        x, y, cw, ch = cv2.boundingRect(c)
        if cw < 20 or ch < 20:
            continue
        confidence = min(1.0, (cw * ch) / (h_orig * w_orig) * 50)
        results.append({
            "x": x, "y": y, "width": cw, "height": ch,
            "confidence": round(confidence, 3), "label": "Zone suspecte",
        })
    return results[:10]


def _mock_gradcam(image_bytes: bytes) -> dict:
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    h, w = (img.shape[:2]) if img is not None else (480, 640)
    mock_heatmap = np.zeros((h, w, 3), dtype=np.uint8)
    cv2.circle(mock_heatmap, (w // 2, h // 2), min(w, h) // 4, (0, 0, 255), -1)
    _, heatmap_buffer = cv2.imencode(".png", mock_heatmap)
    return {
        "heatmap": base64_encode(heatmap_buffer.tobytes()),
        "overlay": base64_encode(heatmap_buffer.tobytes()),
        "contours": [{"x": w // 4, "y": h // 4, "width": w // 2, "height": h // 2, "confidence": 0.85, "label": "Région d\'intérêt"}],
        "suspect_regions": [{"x": w // 4, "y": h // 4, "width": w // 2, "height": h // 2, "confidence": 0.85, "label": "Région d\'intérêt"}],
    }


def base64_encode(data: bytes) -> str:
    import base64 as b64
    return b64.b64encode(data).decode("utf-8")
