from __future__ import annotations
import json
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from .settings import BASE_DIR, STATIC_DIR, TEMPLATE_DIR, MODELS_DIR, UPLOAD_DIR, RESULTS_DIR, CONFIG
from .database import init_db, insert, recent, stats, csv_export
from .ml import ALLOWED_IMAGE_EXTS, load_model, model_status, predict as run_prediction, make_study_panel

app = FastAPI(title=CONFIG.get('app_name', 'CantaVision Grad-CAM Studio'), version='1.0.0')
app.mount('/static', StaticFiles(directory=STATIC_DIR), name='static')
app.mount('/data', StaticFiles(directory=BASE_DIR / 'data'), name='data')
templates = Jinja2Templates(directory=TEMPLATE_DIR)

for d in [UPLOAD_DIR, RESULTS_DIR, MODELS_DIR]:
    d.mkdir(parents=True, exist_ok=True)

@app.on_event('startup')
def startup() -> None:
    init_db()
    load_model(force=False)

@app.get('/', response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse('index.html', {
        'request': request,
        'config': CONFIG,
        'model_status': model_status(),
        'history': recent(12),
        'stats': stats(),
    })

@app.get('/health')
def health():
    return {'ok': True, 'model': model_status(), 'stats': stats()}

@app.post('/api/reload-model')
def reload_model():
    return load_model(force=True)

@app.post('/api/upload-model')
async def upload_model(model_file: UploadFile = File(...)):
    suffix = Path(model_file.filename or '').suffix.lower()
    if suffix not in {'.keras', '.h5', '.hdf5'}:
        raise HTTPException(status_code=400, detail='Upload a .keras, .h5, or .hdf5 model file.')
    target = MODELS_DIR / str(CONFIG.get('model_filename', 'cantaloupe_model.keras'))
    if suffix != '.keras':
        target = MODELS_DIR / f'uploaded_model{suffix}'
    with target.open('wb') as f:
        shutil.copyfileobj(model_file.file, f)
    return load_model(force=True)

@app.post('/api/predict')
async def api_predict(
    image: UploadFile = File(...),
    threshold: float = Form(0.5),
    mode: str = Form('roi'),
    roi_json: str = Form('{}'),
    cam_target: str = Form('predicted'),
):
    suffix = Path(image.filename or 'image.jpg').suffix.lower() or '.jpg'
    if suffix not in ALLOWED_IMAGE_EXTS:
        raise HTTPException(status_code=400, detail='Upload JPG, JPEG, PNG, BMP, or WEBP only.')
    raw = await image.read()
    if not raw:
        raise HTTPException(status_code=400, detail='No image uploaded.')
    max_mb = float(CONFIG.get('max_upload_mb', 20))
    if len(raw) > max_mb * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f'Image too large. Maximum is {max_mb:g} MB.')
    try:
        roi = json.loads(roi_json or '{}')
    except Exception:
        roi = {}
    if mode not in {'roi', 'full'}:
        mode = 'roi'
    if cam_target not in {'predicted', 'cantaloupe', 'not_cantaloupe'}:
        cam_target = 'predicted'

    stem = uuid.uuid4().hex
    upload_path = UPLOAD_DIR / f'{stem}{suffix}'
    upload_path.write_bytes(raw)
    try:
        out = run_prediction(raw, image.filename or upload_path.name, threshold, mode, roi, cam_target)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    crop_path = RESULTS_DIR / f'{stem}_crop.png'
    heat_block_path = RESULTS_DIR / f'{stem}_heatmap_blocky.png'
    heat_smooth_path = RESULTS_DIR / f'{stem}_heatmap_smooth.png'
    overlay_path = RESULTS_DIR / f'{stem}_overlay.png'
    study_path = RESULTS_DIR / f'{stem}_study_panel.png'
    out.crop.save(crop_path)
    out.heatmap_block.save(heat_block_path)
    out.heatmap_smooth.save(heat_smooth_path)
    out.overlay.save(overlay_path)
    make_study_panel(out, image.filename or upload_path.name).save(study_path)
    row = {
        'filename': image.filename or upload_path.name,
        'model_name': out.model_name,
        'mode': mode,
        'roi_x': out.roi['x'], 'roi_y': out.roi['y'], 'roi_w': out.roi['w'], 'roi_h': out.roi['h'],
        'predicted_label': out.predicted_label,
        'probability_cantaloupe': out.probability_cantaloupe,
        'probability_not_cantaloupe': out.probability_not_cantaloupe,
        'confidence': out.confidence,
        'threshold': out.threshold,
        'gradcam_status': out.gradcam_status,
        'gradcam_layer': out.gradcam_layer,
        'crop_image': f'/data/results/{crop_path.name}',
        'heatmap_image': f'/data/results/{heat_block_path.name}',
        'overlay_image': f'/data/results/{overlay_path.name}',
        'study_panel_image': f'/data/results/{study_path.name}',
    }
    pred_id = insert(row)
    return JSONResponse({
        'id': pred_id,
        **row,
        'heatmap_smooth_image': f'/data/results/{heat_smooth_path.name}',
        'note': out.note,
        'history': recent(12),
        'stats': stats(),
    })

@app.get('/api/history')
def api_history(limit: int = 18):
    return {'items': recent(limit), 'stats': stats()}

@app.get('/api/history.csv')
def history_csv():
    return PlainTextResponse(csv_export(), media_type='text/csv', headers={'Content-Disposition': 'attachment; filename=cantavision_prediction_history.csv'})
