import cv2
import numpy as np
import logging
from dataclasses import dataclass, asdict

logger = logging.getLogger(__name__)


@dataclass
class QualityReport:
    blur: float
    brightness: float
    contrast: float
    noise: float
    motion_blur: float
    glare: float
    framing: float
    teeth_visibility: float
    gum_visibility: float
    saliva_excess: float
    overall_score: float


def _score(value: float, ideal: float, tolerance: float) -> float:
    deviation = abs(value - ideal)
    score = max(0.0, 100.0 - (deviation / tolerance) * 100.0)
    return round(min(100.0, score), 1)


def analyze_quality(image_bytes: bytes) -> QualityReport:
    try:
        nparr = np.frombuffer(image_bytes, np.uint8)
        img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Could not decode image")
    except Exception as exc:
        logger.warning("Quality analysis image decode failed: %s", exc)
        return QualityReport(
            blur=0, brightness=0, contrast=0, noise=0, motion_blur=0,
            glare=0, framing=0, teeth_visibility=0, gum_visibility=0,
            saliva_excess=0, overall_score=0,
        )

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = img.shape[:2]

    # Blur (Laplacian variance)
    laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
    blur_score = _score(laplacian_var, 500, 500)

    # Brightness
    mean_brightness = np.mean(gray)
    brightness_score = _score(mean_brightness, 128, 64)

    # Contrast (std deviation of pixel intensities)
    contrast_val = np.std(gray)
    contrast_score = _score(contrast_val, 64, 48)

    # Noise (std of Laplacian on smooth regions)
    noise_score = _score(laplacian_var, 500, 400) if laplacian_var > 100 else 100.0

    # Motion blur (ratio of horizontal to vertical edges)
    sobel_h = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
    sobel_v = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
    edge_h = np.mean(np.abs(sobel_h))
    edge_v = np.mean(np.abs(sobel_v))
    motion_ratio = edge_h / (edge_v + 1e-6)
    motion_score = _score(motion_ratio, 1.0, 0.5)

    # Glare (percentage of overexposed pixels)
    overexposed = np.sum(gray > 240) / (h * w) * 100
    glare_score = _score(overexposed, 0, 5)

    # Framing / centering (assume center 60% region is most important)
    center_region = gray[h // 5:4 * h // 5, w // 5:4 * w // 5]
    edge_region = np.concatenate([
        gray[:h // 5, :].flatten(),
        gray[4 * h // 5:, :].flatten(),
        gray[:, :w // 5].flatten(),
        gray[:, 4 * w // 5:].flatten(),
    ])
    center_mean = np.mean(center_region)
    edge_mean = np.mean(edge_region)
    framing_diff = abs(center_mean - edge_mean)
    framing_score = _score(framing_diff, 20, 30)

    # Teeth / gum visibility approximated via edge density in center
    edges = cv2.Canny(center_region, 50, 150)
    edge_density = np.sum(edges > 0) / center_region.size * 100
    teeth_visibility = _score(edge_density, 15, 12)
    gum_visibility = _score(edge_density, 10, 10)

    # Saliva excess (specular reflections beyond normal)
    saliva_score = _score(overexposed, 0, 8)

    overall = round((
        blur_score * 0.15 +
        brightness_score * 0.10 +
        contrast_score * 0.10 +
        noise_score * 0.05 +
        motion_score * 0.15 +
        glare_score * 0.10 +
        framing_score * 0.05 +
        teeth_visibility * 0.15 +
        gum_visibility * 0.10 +
        saliva_score * 0.05
    ), 1)

    return QualityReport(
        blur=blur_score, brightness=brightness_score, contrast=contrast_score,
        noise=noise_score, motion_blur=motion_score, glare=glare_score,
        framing=framing_score, teeth_visibility=teeth_visibility,
        gum_visibility=gum_visibility, saliva_excess=saliva_score,
        overall_score=overall,
    )


def enhance_image(image_bytes: bytes) -> bytes:
    nparr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if img is None:
        return image_bytes

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    enhanced = cv2.merge([l, a, b])
    enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

    denoised = cv2.fastNlMeansDenoisingColored(enhanced, None, 10, 10, 7, 21)
    _, buffer = cv2.imencode(".jpg", denoised, [cv2.IMWRITE_JPEG_QUALITY, 95])
    return buffer.tobytes()
