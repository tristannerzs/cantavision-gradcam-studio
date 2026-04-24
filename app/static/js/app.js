const $ = (id) => document.getElementById(id);
const toast = $('toast');
const sourceImg = $('sourceImg');
const cropStage = $('cropStage');
const roiBox = $('roiBox');
const imageInput = $('imageInput');
let selectedFile = null;
let mode = 'roi';
let latestProb = null;
let roi = { xPct: 26, yPct: 20, wPct: 45, hPct: 45 };
let roiDrag = null;
let heatDrag = null;
const facts = [
  'Tip: use ROI mode to classify one fruit in a multi-fruit image.',
  'The blocky heatmap uses a jet-style color map like the notebook screenshots.',
  'Red/yellow areas are the strongest Grad-CAM activations.',
  'Drag the heatmap in the studio to study different locations visually.',
  'Replace the NPC by editing app/static/assets/npc.svg.'
];
function show(msg){ toast.textContent = msg; toast.hidden = false; setTimeout(() => toast.hidden = true, 4300); }
function npc(msg){ $('npcSpeech').textContent = msg || facts[Math.floor(Math.random()*facts.length)]; }
function clamp(v, min, max){ return Math.max(min, Math.min(max, v)); }
function pct(v){ return `${(Number(v)*100).toFixed(2)}%`; }
function updateLabels(){ $('thresholdOut').textContent = Number($('threshold').value).toFixed(2); $('roiSizeOut').textContent = `${$('roiSize').value}%`; if(latestProb !== null) updateLiveDecision(); updateRoiInfo(); }
function setRoiSize(size){ const cx = roi.xPct + roi.wPct/2; const cy = roi.yPct + roi.hPct/2; roi.wPct = size; roi.hPct = size; roi.xPct = clamp(cx - size/2, 0, 100 - size); roi.yPct = clamp(cy - size/2, 0, 100 - size); placeRoi(); }
function placeRoi(){ roiBox.style.left = `${roi.xPct}%`; roiBox.style.top = `${roi.yPct}%`; roiBox.style.width = `${roi.wPct}%`; roiBox.style.height = `${roi.hPct}%`; updateRoiInfo(); }
function imageDrawRect(){ const stage = cropStage.getBoundingClientRect(); const iw = sourceImg.naturalWidth || 1; const ih = sourceImg.naturalHeight || 1; const scale = Math.min(stage.width / iw, stage.height / ih); const dw = iw * scale; const dh = ih * scale; return { stageW: stage.width, stageH: stage.height, left: (stage.width - dw)/2, top: (stage.height - dh)/2, width: dw, height: dh, iw, ih}; }
function getPixelRoi(){ const r = imageDrawRect(); const boxLeft = roi.xPct / 100 * r.stageW; const boxTop = roi.yPct / 100 * r.stageH; const boxW = roi.wPct / 100 * r.stageW; const boxH = roi.hPct / 100 * r.stageH; const ix = clamp((boxLeft - r.left) / r.width * r.iw, 0, r.iw - 1); const iy = clamp((boxTop - r.top) / r.height * r.ih, 0, r.ih - 1); const iw = clamp(boxW / r.width * r.iw, 8, r.iw - ix); const ih = clamp(boxH / r.height * r.ih, 8, r.ih - iy); return {x: Math.round(ix), y: Math.round(iy), w: Math.round(iw), h: Math.round(ih)}; }
function updateRoiInfo(){ const pr = getPixelRoi(); $('roiInfo').textContent = mode === 'full' ? 'Full image mode' : `ROI x:${pr.x} y:${pr.y} w:${pr.w} h:${pr.h}`; }
function setFile(file){ selectedFile = file; const url = URL.createObjectURL(file); sourceImg.src = url; $('fileName').textContent = file.name; $('resultTitle').textContent = 'Image loaded. Move ROI then run prediction.'; npc('Image loaded. Put the orange box on the specific cantaloupe, slice, or leaf area you want to study.'); }
imageInput.addEventListener('change', (e) => { if(e.target.files[0]) setFile(e.target.files[0]); });
const dropzone = $('dropzone');
['dragenter','dragover'].forEach(ev => dropzone.addEventListener(ev, e => { e.preventDefault(); dropzone.classList.add('drag'); }));
['dragleave','drop'].forEach(ev => dropzone.addEventListener(ev, e => { e.preventDefault(); dropzone.classList.remove('drag'); }));
dropzone.addEventListener('drop', e => { if(e.dataTransfer.files[0]) setFile(e.dataTransfer.files[0]); });
document.querySelectorAll('.segmented button').forEach(btn => btn.addEventListener('click', () => { document.querySelectorAll('.segmented button').forEach(b => b.classList.remove('active')); btn.classList.add('active'); mode = btn.dataset.mode; roiBox.style.display = mode === 'roi' ? 'block' : 'none'; updateRoiInfo(); npc(mode === 'roi' ? 'ROI mode: classify only the selected box.' : 'Full image mode: classify the whole image.'); }));
$('roiSize').addEventListener('input', () => { setRoiSize(Number($('roiSize').value)); updateLabels(); });
$('threshold').addEventListener('input', updateLabels);
function point(e){ return {x:e.clientX, y:e.clientY}; }
roiBox.addEventListener('pointerdown', e => { const p = point(e); const handle = [...e.target.classList].find(c => ['nw','ne','sw','se'].includes(c)); roiDrag = { type: handle ? 'resize' : 'move', handle, start: p, original: {...roi} }; roiBox.setPointerCapture(e.pointerId); e.preventDefault(); });
window.addEventListener('pointermove', e => { if(!roiDrag) return; const p = point(e); const stage = cropStage.getBoundingClientRect(); const dx = (p.x - roiDrag.start.x) / stage.width * 100; const dy = (p.y - roiDrag.start.y) / stage.height * 100; const r = {...roiDrag.original}; if(roiDrag.type === 'move'){ roi.xPct = clamp(r.xPct + dx, 0, 100 - r.wPct); roi.yPct = clamp(r.yPct + dy, 0, 100 - r.hPct); roi.wPct = r.wPct; roi.hPct = r.hPct; } else { let x = r.xPct, y = r.yPct, w = r.wPct, h = r.hPct; const min = 12; if(roiDrag.handle.includes('e')) w = clamp(r.wPct + dx, min, 100 - r.xPct); if(roiDrag.handle.includes('s')) h = clamp(r.hPct + dy, min, 100 - r.yPct); if(roiDrag.handle.includes('w')){ const nx = clamp(r.xPct + dx, 0, r.xPct + r.wPct - min); w = r.wPct + (r.xPct - nx); x = nx; } if(roiDrag.handle.includes('n')){ const ny = clamp(r.yPct + dy, 0, r.yPct + r.hPct - min); h = r.hPct + (r.yPct - ny); y = ny; } const sq = Math.max(w, h); roi = {xPct:x, yPct:y, wPct:clamp(sq, min, 100-x), hPct:clamp(sq, min, 100-y)}; $('roiSize').value = Math.round(roi.wPct); } placeRoi(); updateLabels(); });
window.addEventListener('pointerup', () => { roiDrag = null; });
async function predict(){ if(!selectedFile){ show('Choose an image first.'); return; } const btn = $('predictBtn'); btn.disabled = true; btn.classList.add('loading'); btn.textContent = 'Generating notebook-style Grad-CAM...'; try{ const fd = new FormData(); fd.append('image', selectedFile); fd.append('threshold', $('threshold').value); fd.append('mode', mode); fd.append('roi_json', JSON.stringify(getPixelRoi())); fd.append('cam_target', $('camTarget').value); const res = await fetch('/api/predict', {method:'POST', body:fd}); const data = await res.json(); if(!res.ok) throw new Error(data.detail || 'Prediction failed.'); renderPrediction(data); show('Prediction saved. Heatmap is ready and movable.'); } catch(err){ show(err.message); npc('Error. Make sure the .keras model is inside models/cantaloupe_model.keras, then reload.'); } finally { btn.disabled = false; btn.classList.remove('loading'); btn.textContent = 'Predict ROI + Generate Grad-CAM'; } }
$('predictBtn').addEventListener('click', predict);
function renderPrediction(data){ latestProb = Number(data.probability_cantaloupe); $('cropOut').src = data.crop_image; $('heatOut').src = data.heatmap_image; $('overlayOut').src = data.overlay_image; if($('studyPanelImg')){$('studyPanelImg').src=data.study_panel_image; $('studyPanelLink').href=data.study_panel_image;} $('studioBase').src = data.crop_image; $('studioHeat').src = data.heatmap_smooth_image || data.heatmap_image; $('gradcamNote').textContent = `${data.gradcam_status} · layer: ${data.gradcam_layer} · ${data.note}`; $('probFill').style.width = `${latestProb*100}%`; updateLiveDecision(); resetHeat(); renderHistory(data.history || []); $('totalCount').textContent = data.stats.total; npc(data.gradcam_status === 'real_gradcam' ? 'Real Grad-CAM is showing. Red/yellow blocks are strongest focus areas.' : 'Fallback heatmap displayed because the saved model did not expose Grad-CAM gradients. Prediction still worked.'); }
function updateLiveDecision(){ const t = Number($('threshold').value); const pred = latestProb >= t ? 'cantaloupe' : 'not_cantaloupe'; const conf = pred === 'cantaloupe' ? latestProb : 1 - latestProb; $('resultTitle').textContent = `${pred === 'cantaloupe' ? '🍈 CANTALOUPE' : '❌ NOT CANTALOUPE'} · P(cantaloupe)=${latestProb.toFixed(4)}`; $('confidenceText').textContent = pct(conf); }
function renderHistory(items){ $('historyList').innerHTML = items.map(i => `<div class="history-item"><img src="${i.crop_image || '/static/assets/placeholder-square.svg'}" alt="history"><div><b>${i.predicted_label}</b><small>P(cantaloupe): ${Number(i.probability_cantaloupe).toFixed(4)} · ${i.created_at}</small></div></div>`).join('') || '<p>No history yet.</p>'; }
function applyHeat(){ const x=Number($('moveX').value), y=Number($('moveY').value), s=Number($('scale').value), op=Number($('op').value), mask=Number($('mask').value); $('heatLayer').style.transform = `translate(calc(-50% + ${x}px), calc(-50% + ${y}px)) scale(${s})`; $('heatLayer').style.opacity = op; $('heatLayer').style.clipPath = `circle(${mask}% at 50% 50%)`; $('xOut').textContent = Math.round(x); $('yOut').textContent = Math.round(y); $('scaleOut').textContent = `${s.toFixed(2)}x`; $('opOut').textContent = op.toFixed(2); $('maskOut').textContent = `${mask}%`; }
['moveX','moveY','scale','op','mask'].forEach(id => $(id).addEventListener('input', applyHeat));
function resetHeat(){ $('moveX').value=0; $('moveY').value=0; $('scale').value=1; $('op').value=.55; $('mask').value=100; applyHeat(); }
$('resetHeat').addEventListener('click', resetHeat);
$('focusHeat').addEventListener('click', () => { $('scale').value=1.55; $('op').value=.72; $('mask').value=58; applyHeat(); });
$('gridBtn').addEventListener('click', () => $('studioGrid').classList.toggle('off'));
const heatLayer = $('heatLayer');
heatLayer.addEventListener('pointerdown', e => { const resizing = e.target.classList.contains('resize-dot'); heatDrag = {resizing, sx:e.clientX, sy:e.clientY, x:Number($('moveX').value), y:Number($('moveY').value), s:Number($('scale').value)}; heatLayer.classList.add('dragging'); heatLayer.setPointerCapture(e.pointerId); e.preventDefault(); });
window.addEventListener('pointermove', e => { if(!heatDrag) return; if(heatDrag.resizing){ $('scale').value = clamp(heatDrag.s + (e.clientX - heatDrag.sx + e.clientY - heatDrag.sy) / 260, .25, 3); } else { $('moveX').value = clamp(heatDrag.x + e.clientX - heatDrag.sx, -260, 260); $('moveY').value = clamp(heatDrag.y + e.clientY - heatDrag.sy, -260, 260); } applyHeat(); });
window.addEventListener('pointerup', () => { heatDrag = null; heatLayer.classList.remove('dragging'); });
$('reloadBtn').addEventListener('click', async () => { const r = await fetch('/api/reload-model', {method:'POST'}); const d = await r.json(); $('modelPill').textContent = d.message; $('modelPill').className = `model-pill ${d.ok ? 'ok':'bad'}`; show(d.message); });
$('uploadModelBtn').addEventListener('click', async () => { const f = $('modelInput').files[0]; if(!f){ show('Choose a model file first.'); return; } const fd = new FormData(); fd.append('model_file', f); const r = await fetch('/api/upload-model', {method:'POST', body:fd}); const d = await r.json(); $('modelPill').textContent = d.message; $('modelPill').className = `model-pill ${d.ok ? 'ok':'bad'}`; show(d.message); });
$('startBtn').addEventListener('click', () => $('workspace').scrollIntoView({behavior:'smooth'}));
$('demoBtn').addEventListener('click', () => { selectedFile = null; sourceImg.src = '/static/assets/demo-wide.svg'; $('fileName').textContent = 'demo-wide.svg'; latestProb = .9905; $('cropOut').src='/static/assets/demo-crop.svg'; $('heatOut').src='/static/assets/demo-heat-block.svg'; $('overlayOut').src='/static/assets/demo-overlay.svg'; if($('studyPanelImg')){$('studyPanelImg').src='/static/assets/demo-study.svg'; $('studyPanelLink').href='/static/assets/demo-study.svg';} $('studioBase').src='/static/assets/demo-crop.svg'; $('studioHeat').src='/static/assets/demo-heat-smooth.svg'; $('gradcamNote').textContent='Demo mode: shows the same heatmap style and movement tools without a model.'; $('probFill').style.width='99%'; updateLiveDecision(); resetHeat(); npc('Demo loaded. Upload a real image to run the actual model.'); });
window.addEventListener('resize', updateRoiInfo); setInterval(() => npc(), 11000); updateLabels(); placeRoi(); applyHeat();
