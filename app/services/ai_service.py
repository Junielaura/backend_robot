from typing import Optional, Tuple, Dict
import os
import numpy as np
from pathlib import Path


MODELS_DIR = Path(os.environ.get(
    "AI_MODELS_DIR",
    "/home/laura/projet_dental/models_local",
))

CLASS_LABELS = ["Healthy", "Caries", "Gingivitis", "Periodontitis"]
FRENCH_LABELS = ["Sain", "Carie", "Gingivite", "Parodontite"]

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

CLASSIFIER_SIZE = 300


class AIService:
    def __init__(self):
        self.interpreter = None
        self._model_name = "none"
        self._load_model()

    def _load_model(self):
        try:
            from tflite_runtime.interpreter import Interpreter as TFLiteInterpreter
        except ImportError:
            import tensorflow as tf
            TFLiteInterpreter = tf.lite.Interpreter

        model_path = MODELS_DIR / "multimodal_model.tflite"
        if model_path.exists():
            try:
                self.interpreter = TFLiteInterpreter(model_path=str(model_path))
                self.interpreter.allocate_tensors()
                self._model_name = str(model_path)
            except Exception:
                self.interpreter = None

    @staticmethod
    def _preprocess(image):
        import cv2
        if image.shape[:2] != (CLASSIFIER_SIZE, CLASSIFIER_SIZE):
            image = cv2.resize(image, (CLASSIFIER_SIZE, CLASSIFIER_SIZE))
        if image.shape[-1] == 4:
            image = cv2.cvtColor(image, cv2.COLOR_BGRA2RGB)
        elif image.shape[-1] == 3:
            image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        image = image.astype(np.float32) / 255.0
        image = (image - IMAGENET_MEAN) / IMAGENET_STD
        return np.expand_dims(image, axis=0).astype(np.float32)

    def analyze(self, image_path: str) -> Tuple[Optional[str], Optional[float], Optional[dict]]:
        if self.interpreter is None:
            return None, None, None

        try:
            import cv2

            image = cv2.imread(image_path)
            if image is None:
                return None, None, None

            input_details = self.interpreter.get_input_details()
            output_details = self.interpreter.get_output_details()

            input_data = self._preprocess(image)
            self.interpreter.set_tensor(input_details[0]["index"], input_data)
            if len(input_details) > 1:
                physio = np.zeros((1, input_details[1]["shape"][-1]),
                                 dtype=input_details[1]["dtype"])
                self.interpreter.set_tensor(input_details[1]["index"], physio)

            self.interpreter.invoke()
            output = self.interpreter.get_tensor(output_details[0]["index"])[0]

            exp_scores = np.exp(output - np.max(output))
            probs = exp_scores / exp_scores.sum()
            predicted_class = int(np.argmax(probs))
            confidence = float(probs[predicted_class])

            all_scores = {
                CLASS_LABELS[i]: round(float(probs[i]), 4)
                for i in range(len(CLASS_LABELS))
            }
            maladie = FRENCH_LABELS[predicted_class]

            analysis = {
                'maladie': maladie,
                'confidence': round(confidence, 4),
                'all_scores': all_scores,
                'model_used': 'tflite',
                'model_path': self._model_name,
            }

            return maladie, round(confidence, 4), analysis

        except Exception:
            return None, None, None
