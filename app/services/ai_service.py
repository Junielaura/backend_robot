from typing import Optional, Tuple, Dict
import numpy as np


MALADIES_DENTAIRES = [
    'carie_dentaire',
    'gingivite',
    'parodontite',
    'abces_dentaire',
    'bruxisme',
    'hypersensibilite_dentaire',
    'stomatite',
    'leucoplasie',
    'lichen_plan',
    'cancer_buccal',
]


class AIService:
    def __init__(self):
        self.model = None
        self._load_model()

    def _load_model(self):
        try:
            import tensorflow as tf
            self.model = tf.keras.models.load_model('model/dental_ai_model.h5')
        except Exception:
            self.model = None

    def analyze(self, image_path: str) -> Tuple[Optional[str], Optional[float], Optional[dict]]:
        if not self.model:
            return self._simulate_analysis(image_path)

        try:
            import cv2
            import tensorflow as tf

            img = cv2.imread(image_path)
            img = cv2.resize(img, (224, 224))
            img = np.expand_dims(img, axis=0) / 255.0

            predictions = self.model.predict(img, verbose=0)
            predicted_class = int(np.argmax(predictions[0]))
            confidence = float(np.max(predictions[0]))

            maladie = MALADIES_DENTAIRES[predicted_class] if predicted_class < len(MALADIES_DENTAIRES) else 'inconnue'

            all_scores = {
                maladie: round(float(score), 4)
                for maladie, score in zip(MALADIES_DENTAIRES, predictions[0])
            }

            analysis = {
                'maladie': maladie,
                'confidence': round(confidence, 4),
                'all_scores': all_scores,
                'model_used': 'tensorflow',
            }

            return maladie, round(confidence, 4), analysis

        except Exception as e:
            return self._simulate_analysis(image_path)

    def _simulate_analysis(self, image_path: str) -> Tuple[str, float, dict]:
        import random
        maladie = random.choice(MALADIES_DENTAIRES)
        confidence = round(random.uniform(0.65, 0.98), 4)

        all_scores = {
            m: round(random.uniform(0.01, 0.3), 4) for m in MALADIES_DENTAIRES
        }
        all_scores[maladie] = confidence

        analysis = {
            'maladie': maladie,
            'confidence': confidence,
            'all_scores': all_scores,
            'model_used': 'simulation',
            'note': 'Analyse simulée - modèle TensorFlow non chargé',
        }

        return maladie, confidence, analysis
