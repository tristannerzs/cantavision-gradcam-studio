from __future__ import annotations
import io
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageEnhance

from .settings import MODELS_DIR, CONFIG, IMAGE_SIZE

_TF = None
_KERAS = None
_MODEL = None
_MODEL_PATH: Path | None = None
_MODEL_STATUS: dict[str, Any] = {'ok': False, 'message': 'Model is not loaded yet.', 'model': None}
ALLOWED_IMAGE_EXTS = {'.jpg', '.jpeg', '.png', '.bmp', '.webp'}

@dataclass
class PredictionOutput:
    model_name: str
    predicted_label: str
    probability_cantaloupe: float
    probability_not_cantaloupe: float
    confidence: float
    threshold: float
    gradcam_status: str
    gradcam_layer: str
    note: str
    crop: Image.Image
    heatmap_block: Image.Image
    heatmap_smooth: Image.Image
    overlay: Image.Image
    roi: dict[str, int]


def lazy_tf():
    global _TF, _KERAS
    if _TF is None:
        import tensorflow as tf  # type: ignore
        from tensorflow import keras  # type: ignore
        _TF = tf
        _KERAS = keras
    return _TF, _KERAS


def model_files() -> list[Path]:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    files: list[Path] = []
    for ext in ('*.keras', '*.h5', '*.hdf5'):
        files.extend(MODELS_DIR.glob(ext))
    preferred = CONFIG.get('model_filename', 'cantaloupe_model.keras')
    return sorted(files, key=lambda p: (p.name != preferred, p.name.lower()))


def choose_model_path() -> Path | None:
    preferred = MODELS_DIR / str(CONFIG.get('model_filename', 'cantaloupe_model.keras'))
    if preferred.exists():
        return preferred
    files = model_files()
    return files[0] if files else None


def load_model(force: bool = False) -> dict[str, Any]:
    global _MODEL, _MODEL_PATH, _MODEL_STATUS
    path = choose_model_path()
    if path is None:
        _MODEL = None
        _MODEL_PATH = None
        _MODEL_STATUS = {
            'ok': False,
            'message': 'No model found. Put your trained Keras file at models/cantaloupe_model.keras.',
            'model': None,
            'available_models': [],
        }
        return _MODEL_STATUS
    if _MODEL is not None and _MODEL_PATH == path and not force:
        return {'ok': True, 'message': f'Model loaded: {path.name}', 'model': path.name, 'available_models': [p.name for p in model_files()]}
    try:
        _, keras = lazy_tf()
        _MODEL = keras.models.load_model(path, compile=False)
        _MODEL_PATH = path
        dummy = np.zeros((1, IMAGE_SIZE[0], IMAGE_SIZE[1], 3), dtype='float32')
        _MODEL.predict(dummy, verbose=0)
        _MODEL_STATUS = {'ok': True, 'message': f'Model loaded: {path.name}', 'model': path.name, 'available_models': [p.name for p in model_files()]}
        return _MODEL_STATUS
    except Exception as exc:
        _MODEL = None
        _MODEL_PATH = None
        _MODEL_STATUS = {'ok': False, 'message': f'Model load failed: {exc}', 'model': None, 'available_models': [p.name for p in model_files()]}
        return _MODEL_STATUS


def model_status() -> dict[str, Any]:
    status = load_model(force=False)
    return {**status, 'image_size': IMAGE_SIZE, 'expected_model_path': f"models/{CONFIG.get('model_filename','cantaloupe_model.keras')}"}


def read_image(raw: bytes) -> Image.Image:
    img = Image.open(io.BytesIO(raw))
    img = ImageOps.exif_transpose(img)
    return img.convert('RGB')


def crop_roi(img: Image.Image, mode: str, x: int | None, y: int | None, w: int | None, h: int | None) -> tuple[Image.Image, dict[str, int]]:
    iw, ih = img.size
    if mode != 'roi':
        return img.copy(), {'x': 0, 'y': 0, 'w': iw, 'h': ih}
    x = int(max(0, min(iw - 1, x or 0)))
    y = int(max(0, min(ih - 1, y or 0)))
    w = int(max(8, min(iw - x, w or iw)))
    h = int(max(8, min(ih - y, h or ih)))
    return img.crop((x, y, x + w, y + h)), {'x': x, 'y': y, 'w': w, 'h': h}


def to_model_input(img: Image.Image) -> Image.Image:
    return img.resize(IMAGE_SIZE, Image.Resampling.BICUBIC).convert('RGB')


def batch_from_img(img224: Image.Image) -> np.ndarray:
    return np.expand_dims(np.asarray(img224).astype('float32'), axis=0)


def scalar_probability(raw: Any) -> float:
    arr = np.asarray(raw, dtype='float32').reshape(-1)
    if arr.size == 0:
        raise RuntimeError('Model returned empty prediction output.')
    if arr.size == 1:
        return float(np.clip(arr[0], 0.0, 1.0))
    vals = arr[:2]
    if np.any(vals < 0) or not np.isclose(float(np.sum(vals)), 1.0, atol=1e-2):
        exp = np.exp(vals - np.max(vals))
        vals = exp / (np.sum(exp) + 1e-8)
    return float(np.clip(vals[1], 0.0, 1.0))


def find_connected_feature_layer(model) -> tuple[str, Any | None]:
    # Works best for Functional models where MobileNetV2/EfficientNetB0 is a top-level 4D layer.
    for layer in reversed(model.layers):
        try:
            if len(layer.output.shape) == 4:
                return layer.name, layer
        except Exception:
            continue
    return '', None


def jet_colormap(gray: np.ndarray) -> np.ndarray:
    # Matplotlib-like jet colors: blue -> cyan -> yellow -> red, matching the user's notebook screenshots.
    x = np.clip(gray, 0.0, 1.0)
    r = np.clip(1.5 - np.abs(4.0 * x - 3.0), 0, 1)
    g = np.clip(1.5 - np.abs(4.0 * x - 2.0), 0, 1)
    b = np.clip(1.5 - np.abs(4.0 * x - 1.0), 0, 1)
    return np.uint8(np.stack([r, g, b], axis=-1) * 255)


def heat_to_images(heat: np.ndarray, size: tuple[int, int]) -> tuple[Image.Image, Image.Image]:
    h = np.asarray(heat, dtype='float32')
    if h.ndim != 2:
        h = np.squeeze(h)
    if h.max() > h.min():
        h = (h - h.min()) / (h.max() - h.min() + 1e-8)
    else:
        h = np.zeros_like(h)
    # Blocky version like notebook: preserve low-resolution square cells.
    small = Image.fromarray(np.uint8(np.clip(h, 0, 1) * 255), 'L')
    block_gray = small.resize(size, Image.Resampling.NEAREST)
    smooth_gray = small.resize(size, Image.Resampling.BICUBIC)
    return Image.fromarray(jet_colormap(np.asarray(block_gray).astype('float32') / 255.0), 'RGB'), Image.fromarray(jet_colormap(np.asarray(smooth_gray).astype('float32') / 255.0), 'RGB')


def overlay_heatmap(base: Image.Image, heat: Image.Image, alpha: float = 0.48) -> Image.Image:
    base_arr = np.asarray(base.convert('RGB')).astype('float32')
    heat_arr = np.asarray(heat.convert('RGB')).astype('float32')
    # Apply overlay everywhere but stronger on bright heat areas, similar to the provided overlay figures.
    intensity = np.asarray(ImageOps.grayscale(heat)).astype('float32') / 255.0
    mask = np.clip(0.22 + intensity[..., None] * 0.78, 0, 1)
    out = base_arr * (1 - alpha * mask) + heat_arr * (alpha * mask)
    return Image.fromarray(np.uint8(np.clip(out, 0, 255)), 'RGB')


def fallback_heatmap(base: Image.Image) -> np.ndarray:
    gray = ImageOps.grayscale(base).filter(ImageFilter.GaussianBlur(1))
    gray = ImageEnhance.Contrast(gray).enhance(2.1)
    arr = np.asarray(gray).astype('float32') / 255.0
    gy, gx = np.gradient(arr)
    sal = np.sqrt(gx * gx + gy * gy)
    if sal.max() > 0:
        sal = sal / sal.max()
    # Downsample to make fallback also look like a Grad-CAM grid.
    low = Image.fromarray(np.uint8(sal * 255), 'L').resize((7, 7), Image.Resampling.BICUBIC)
    return np.asarray(low).astype('float32') / 255.0


def compute_gradcam(batch: np.ndarray, base224: Image.Image, prob: float, target: str) -> tuple[Image.Image, Image.Image, str, str, str]:
    if _MODEL is None:
        raise RuntimeError('Model not loaded')
    try:
        tf, keras = lazy_tf()
        lname, layer = find_connected_feature_layer(_MODEL)
        if layer is None:
            raise RuntimeError('No connected 4D feature-map layer was found.')
        grad_model = keras.models.Model(_MODEL.inputs, [layer.output, _MODEL.output])
        x = tf.convert_to_tensor(batch, dtype=tf.float32)
        with tf.GradientTape() as tape:
            conv, preds = grad_model(x, training=False)
            p = preds[:, 0] if preds.shape[-1] == 1 else preds[:, 1]
            if target == 'cantaloupe':
                score = p
            elif target == 'not_cantaloupe':
                score = 1.0 - p
            else:
                score = p if prob >= 0.5 else 1.0 - p
        grads = tape.gradient(score, conv)
        if grads is None:
            raise RuntimeError('Gradient was empty for the selected feature layer.')
        weights = tf.reduce_mean(grads, axis=(0, 1, 2))
        cam = tf.reduce_sum(conv[0] * weights, axis=-1)
        cam = tf.nn.relu(cam).numpy()
        if not np.isfinite(cam).all() or cam.max() <= 1e-8:
            raise RuntimeError('Grad-CAM was empty for this image/layer.')
        cam = cam / (cam.max() + 1e-8)
        block, smooth = heat_to_images(cam, base224.size)
        return block, smooth, 'real_gradcam', lname, 'Real Grad-CAM generated from the model feature map.'
    except Exception as exc:
        block, smooth = heat_to_images(fallback_heatmap(base224), base224.size)
        return block, smooth, 'fallback_saliency', 'fallback', f'Prediction worked. Fallback heatmap used because real Grad-CAM was unavailable: {exc}'


def predict(raw: bytes, filename: str, threshold: float, mode: str, roi: dict[str, int], target: str) -> PredictionOutput:
    status = load_model()
    if not status.get('ok'):
        raise RuntimeError(status.get('message', 'Model is not loaded.'))
    assert _MODEL is not None
    original = read_image(raw)
    crop, final_roi = crop_roi(original, mode, roi.get('x'), roi.get('y'), roi.get('w'), roi.get('h'))
    base224 = to_model_input(crop)
    batch = batch_from_img(base224)
    raw_pred = _MODEL.predict(batch, verbose=0)
    prob = scalar_probability(raw_pred)
    threshold = float(np.clip(threshold, 0.0, 1.0))
    positive = CONFIG.get('positive_label', 'cantaloupe')
    negative = CONFIG.get('negative_label', 'not_cantaloupe')
    pred = positive if prob >= threshold else negative
    conf = prob if pred == positive else 1.0 - prob
    heat_block, heat_smooth, gc_status, gc_layer, note = compute_gradcam(batch, base224, prob, target)
    overlay_img = overlay_heatmap(base224, heat_smooth)
    return PredictionOutput(
        model_name=status.get('model') or 'model',
        predicted_label=pred,
        probability_cantaloupe=prob,
        probability_not_cantaloupe=1.0 - prob,
        confidence=conf,
        threshold=threshold,
        gradcam_status=gc_status,
        gradcam_layer=gc_layer,
        note=note,
        crop=base224,
        heatmap_block=heat_block,
        heatmap_smooth=heat_smooth,
        overlay=overlay_img,
        roi=final_roi,
    )


def make_study_panel(out: PredictionOutput, filename: str) -> Image.Image:
    """Create a notebook-style study figure: Original, Grad-CAM Heatmap, Overlay."""
    cell = 320
    top = 88
    bottom = 48
    gap = 40
    width = cell * 3 + gap * 4
    height = top + cell + bottom
    canvas = Image.new('RGB', (width, height), 'white')
    # Use blocky heatmap to match the screenshots and smooth overlay for readability.
    imgs = [out.crop.resize((cell, cell)), out.heatmap_block.resize((cell, cell), Image.Resampling.NEAREST), out.overlay.resize((cell, cell))]
    titles = ['Original ROI / Model Input', 'Grad-CAM Heatmap', f'Overlay\nPred: {out.predicted_label}\nP(cantaloupe)={out.probability_cantaloupe:.4f}']
    try:
        from PIL import ImageDraw, ImageFont
        draw = ImageDraw.Draw(canvas)
        font_title = ImageFont.load_default()
        for i, (img, title) in enumerate(zip(imgs, titles)):
            x = gap + i * (cell + gap)
            y = top
            canvas.paste(img, (x, y))
            lines = title.split('\n')
            for j, line in enumerate(lines):
                bbox = draw.textbbox((0, 0), line, font=font_title)
                tw = bbox[2] - bbox[0]
                draw.text((x + (cell - tw) / 2, 20 + j * 18), line, fill=(32, 16, 6), font=font_title)
        footer = f"{filename} | {out.gradcam_status} | layer: {out.gradcam_layer} | threshold={out.threshold:.2f}"
        draw.text((gap, height - 28), footer[:150], fill=(90, 55, 20), font=font_title)
    except Exception:
        for i, img in enumerate(imgs):
            canvas.paste(img, (gap + i * (cell + gap), top))
    return canvas
