import os
import cv2
import time
import base64
import numpy as np
import logging
from pathlib import Path
from flask import Flask, request, jsonify

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("tflite_server")

app = Flask(__name__)

MODELS_DIR = Path(os.environ.get("MODELS_DIR", "/home/laura/projet_dental/models_local"))
CLASS_LABELS = ["Healthy", "Caries", "Gingivitis", "Periodontitis"]
FRENCH_LABELS = ["Sain", "Carie", "Gingivite", "Parodontite"]
UNET_SIZE = 256
CLASSIFIER_SIZE = 300

_interpreter = None
_unet = None
_model_name = "none"


def load_models():
    global _interpreter, _unet, _model_name
    try:
        from tflite_runtime.interpreter import Interpreter as TFLiteInterpreter
    except ImportError:
        import tensorflow as tf
        TFLiteInterpreter = tf.lite.Interpreter

    model_path = MODELS_DIR / "multimodal_model.tflite"
    unet_path = MODELS_DIR / "unet_model.tflite"

    if model_path.exists():
        _interpreter = TFLiteInterpreter(model_path=str(model_path))
        _interpreter.allocate_tensors()
        _model_name = str(model_path)
        logger.info("Classifier loaded: %s", model_path)
    else:
        logger.warning("Classifier not found: %s", model_path)

    if unet_path.exists():
        _unet = TFLiteInterpreter(model_path=str(unet_path))
        _unet.allocate_tensors()
        logger.info("U-Net loaded: %s", unet_path)
    else:
        logger.warning("U-Net not found: %s", unet_path)


def preprocess(image, target_size):
    if image.shape[:2] != (target_size, target_size):
        image = cv2.resize(image, (target_size, target_size))
    if image.shape[-1] == 4:
        image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
    elif image.shape[-1] == 3:
        image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    image = image.astype(np.float32) / 127.5 - 1.0
    return np.expand_dims(image, axis=0).astype(np.float32)


def segment(image):
    if _unet is None:
        return None, None
    input_details = _unet.get_input_details()
    output_details = _unet.get_output_details()
    input_data = preprocess(image, UNET_SIZE)
    _unet.set_tensor(input_details[0]["index"], input_data)
    _unet.invoke()
    raw = _unet.get_tensor(output_details[0]["index"])[0]
    if raw.ndim == 3 and raw.shape[-1] == 1:
        raw = raw[:, :, 0]
    elif raw.ndim == 3 and raw.shape[-1] > 1:
        raw = np.mean(raw, axis=-1)
    mask = (raw > 0.5).astype(np.float32)
    _, mask_buf = cv2.imencode(".png", (mask * 255).astype(np.uint8))
    return mask, base64.b64encode(mask_buf.tobytes()).decode("utf-8")


def apply_mask(image, mask):
    h, w = image.shape[:2]
    mask_resized = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)
    mask_3ch = np.stack([mask_resized] * 3, axis=-1)
    return (image.astype(np.float32) * mask_3ch).astype(np.uint8)


def build_physio_tensor(sensor_data, input_detail):
    expected_shape = input_detail["shape"]
    feat_count = expected_shape[-1]
    base = [0.0] * feat_count
    if sensor_data:
        mapping = {
            0: sensor_data.get("ph", 7.0),
            1: sensor_data.get("temperature") or sensor_data.get("temp", 36.5),
            2: sensor_data.get("distance") or sensor_data.get("dist", 10.0),
            3: sensor_data.get("pressure") or sensor_data.get("press", 760.0),
            4: sensor_data.get("humidity") or sensor_data.get("hum", 50.0),
        }
        for i, val in mapping.items():
            if i < feat_count and val is not None:
                base[i] = float(val)
    return np.array([base], dtype=input_detail["dtype"])


def compute_gradcam(image):
    if _interpreter is None:
        return None
    input_details = _interpreter.get_input_details()
    output_details = _interpreter.get_output_details()
    input_data = preprocess(image, CLASSIFIER_SIZE)
    _interpreter.set_tensor(input_details[0]["index"], input_data)
    _interpreter.invoke()
    predictions = _interpreter.get_tensor(output_details[0]["index"])[0]
    class_index = int(np.argmax(predictions))

    tensor_details = _interpreter.get_tensor_details()
    conv_layers = [d for d in tensor_details if len(d["shape"]) == 4]
    if not conv_layers:
        return None
    target = conv_layers[-1]
    conv_output = _interpreter.get_tensor(target["index"])
    if conv_output is None:
        return None

    # Forcer le format channels-last (1, H, W, C)
    if conv_output.ndim == 4:
        _, a, b, c = conv_output.shape
        # channels_first si le 2e axe (apres batch) est bien plus grand que les axes spatiaux
        if a > b and a > c:
            conv_output = np.transpose(conv_output, (0, 2, 3, 1))
    else:
        return None

    # Moyenne sur tous les axes sauf les canaux -> vecteur (C,)
    pooled = np.mean(conv_output, axis=tuple(range(conv_output.ndim - 1)))
    gradcam = np.zeros(conv_output.shape[1:3], dtype=np.float32)
    for i in range(min(conv_output.shape[3], len(pooled))):
        gradcam += pooled[i] * conv_output[0, :, :, i]
    gradcam = np.maximum(gradcam, 0)
    h, w = image.shape[:2]
    gradcam = cv2.resize(gradcam, (w, h))
    if gradcam.max() > 0:
        gradcam /= gradcam.max()

    heatmap = (gradcam * 255).astype(np.uint8)
    heatmap_color = cv2.applyColorMap(heatmap, cv2.COLORMAP_JET)
    overlay = cv2.addWeighted(image, 0.6, heatmap_color, 0.4, 0)

    _, heat_buf = cv2.imencode(".png", heatmap_color)
    _, over_buf = cv2.imencode(".png", overlay)

    return {
        "heatmap": base64.b64encode(heat_buf.tobytes()).decode("utf-8"),
        "overlay": base64.b64encode(over_buf.tobytes()).decode("utf-8"),
        "class_index": class_index,
        "confidence": float(predictions[class_index]),
    }


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "classifier_loaded": _interpreter is not None,
        "unet_loaded": _unet is not None,
        "model": _model_name,
    })


@app.route("/predict", methods=["POST"])
def predict():
    data = request.get_json(silent=True) or {}
    if "image" not in data:
        return jsonify({"error": "missing image"}), 400

    t0 = time.perf_counter()

    img_b64 = data["image"]
    try:
        nparr = np.frombuffer(base64.b64decode(img_b64), np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    except Exception:
        return jsonify({"error": "invalid image data"}), 400

    if image is None:
        return jsonify({"error": "could not decode image"}), 400

    sensor_data = data.get("sensor_data")
    seg_mask_b64 = None

    if _unet is not None:
        mask, seg_mask_b64 = segment(image)
        if mask is not None:
            image = apply_mask(image, mask)

    if _interpreter is None:
        return jsonify({"error": "classifier not loaded"}), 503

    input_details = _interpreter.get_input_details()
    output_details = _interpreter.get_output_details()

    input_data = preprocess(image, CLASSIFIER_SIZE)
    _interpreter.set_tensor(input_details[0]["index"], input_data)

    if len(input_details) > 1:
        physio = build_physio_tensor(sensor_data, input_details[1])
        _interpreter.set_tensor(input_details[1]["index"], physio)

    _interpreter.invoke()
    output = _interpreter.get_tensor(output_details[0]["index"])[0]

    exp_scores = np.exp(output - np.max(output))
    probs = exp_scores / exp_scores.sum()
    predicted_class = int(np.argmax(probs))
    confidence = float(probs[predicted_class])
    all_scores = {CLASS_LABELS[i]: round(float(probs[i]), 3) for i in range(len(CLASS_LABELS))}

    elapsed_ms = (time.perf_counter() - t0) * 1000
    gradcam = compute_gradcam(image)

    result = {
        "maladie": CLASS_LABELS[predicted_class],
        "label_fr": FRENCH_LABELS[predicted_class],
        "confidence": round(confidence, 4),
        "all_scores": all_scores,
        "model_used": _model_name,
        "analysis_time_ms": round(elapsed_ms, 1),
    }
    if seg_mask_b64:
        result["segmentation_mask"] = seg_mask_b64

    return jsonify({
        "status": "ok",
        "result": result,
        "gradcam": gradcam,
    })


load_models()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, threaded=False)