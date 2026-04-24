# CantaVision Grad-CAM Studio

A complete deployable website I made for my binary cantaloupe image classification project. The website lets users upload an image, select a region of interest, classify the selected crop as **cantaloupe** or **not_cantaloupe**, and study the model explanation using a notebook-style Grad-CAM heatmap.

## Main Features

- Modern orange/white retro game design
- Upload fruit images from the browser
- ROI crop mode for images with many fruits
- Full-image prediction mode
- Adjustable decision threshold
- Real Grad-CAM heatmap generation from the saved TensorFlow/Keras model
- Blocky jet-style heatmap view like the project notebook figures
- Smooth overlay heatmap view
- Movable Grad-CAM studio with:
  - drag heatmap
  - resize heatmap
  - move X/Y
  - scale
  - opacity
  - circular crop mask
  - grid toggle
- SQLite database prediction history
- CSV export
- Browser model upload for local testing
- Reload model button
- Hugging Face Docker deployment
- Render Docker deployment
- GitHub Actions syntax check

## Model Expected

Place the trained model at:

```text
models/cantaloupe_model.keras
```

Recommended model:

```text
MIDTERM_Tristan_Job_Ulita_Model2_EfficientNetB0.keras
```

Rename it to:

```text
cantaloupe_model.keras
```

The website also accepts `.h5` and `.hdf5`, but `.keras` is recommended.

## Why EfficientNetB0 is Recommended

The final comparison in my training summary ranked EfficientNetB0 as the best model, with stronger cantaloupe F1, ROC AUC, accuracy, and recall than MobileNetV2. EfficientNetB0 achieved 98.00% accuracy, 98.03% F1, 99.33% recall, and 0.9990 ROC AUC on the test set.

## Local Run on Windows

Double-click:

```text
launch_windows.bat
```

Then open:

```text
http://127.0.0.1:8000
```

Manual VS Code method:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Local Run on Mac/Linux

```bash
chmod +x launch_macos_linux.sh
./launch_macos_linux.sh
```

Open:

```text
http://127.0.0.1:8000
```

## How to Use

1. Open the website.
2. Upload a fruit image.
3. Choose **ROI crop** if there are multiple fruits.
4. Drag the orange box around the exact fruit or area to classify.
5. Click **Predict ROI + Generate Grad-CAM**.
6. View the three result panels:
   - Original ROI / Model Input
   - Grad-CAM Heatmap
   - Overlay
7. Use the movable heatmap studio to drag, scale, crop, and inspect the heatmap.
8. Download the history CSV from the website.

## Important Prediction Logic

The website follows the same class logic used in the prediction helper:

```text
P(cantaloupe) >= threshold  ->  cantaloupe
P(cantaloupe) < threshold   ->  not_cantaloupe
```

The selected ROI is resized to `224 x 224` and converted to float32 before inference, matching the training and prediction workflow.

## Folder Structure

```text
cantaloupe_gradcam_final_website/
  app/
    main.py
    ml.py
    database.py
    settings.py
    templates/index.html
    static/css/style.css
    static/js/app.js
    static/assets/
  models/
    PUT_MODEL_HERE.txt
    cantaloupe_model.keras   # you add this file
  data/
    uploads/
    results/
    db/
  docs/
    PROFESSOR_RUN_INSTRUCTIONS.md
    GITHUB_AND_HUGGINGFACE_DEPLOYMENT.md
    STUDENT_PRESENTATION_SCRIPT.md
  Dockerfile
  render.yaml
  launch_windows.bat
  launch_macos_linux.sh
  requirements.txt
```

## Customization

Replace the files in:

```text
app/static/assets/
```

Useful files to replace:

```text
npc.svg
cantaloupe.svg
placeholder-wide.svg
```

Change design colors in:

```text
app/static/css/style.css
```

## API Endpoints

- `GET /` - website
- `GET /health` - model and app health check
- `POST /api/predict` - run prediction + Grad-CAM
- `POST /api/reload-model` - reload the model from disk
- `POST /api/upload-model` - optional local model upload
- `GET /api/history.csv` - export prediction history

## Troubleshooting

### No model found

Put the model at:

```text
models/cantaloupe_model.keras
```

Then click **Reload model**.

### ModuleNotFoundError

Run:

```bash
pip install -r requirements.txt
```

### Grad-CAM says fallback

Prediction still worked. Fallback means the saved model did not expose a connected feature-map layer for TensorFlow gradients. The website still shows a visible heatmap and labels it honestly as fallback.

### Heatmap looks blocky

That is intentional. The blocky heatmap matches the style of the Grad-CAM heatmap shown in the notebook screenshots. CNN feature maps are naturally low resolution, often around 7 x 7, and are resized for visualization.

## Final Academic Project Title

**CantaVision Grad-CAM Studio: A Web-Deployed Cantaloupe Classification System Using Transfer Learning, Region-of-Interest Cropping, and Interactive Model Explainability**

This is the title I would use for the final GitHub repository, Hugging Face Space, and professor submission.

## Separate Instruction Files Included

The `docs/` folder contains complete separate guides:

```text
docs/PROFESSOR_RUN_INSTRUCTIONS.md
docs/GITHUB_UPLOAD_GUIDE.md
docs/HUGGINGFACE_DEPLOYMENT_GUIDE.md
docs/ACADEMIC_PROJECT_TITLES.md
docs/FINAL_SUBMISSION_README_FOR_PROFESSOR.md
docs/STUDENT_PRESENTATION_SCRIPT.md
```

## Grad-CAM Style Match

The website creates a notebook-style study panel with three sections:

1. Original ROI / Model Input
2. Grad-CAM Heatmap
3. Overlay with prediction label and P(cantaloupe)

The heatmap uses a high-contrast jet-style color palette and blocky low-resolution feature-map visualization to match the style of the Grad-CAM examples shown in the training notebook screenshots.

## ROI Prediction Explanation

If an uploaded image contains several fruits, I can use ROI crop mode to place the orange crop box around the exact fruit I want to classify. The backend crops that region, resizes it to 224 x 224, predicts the selected crop, and generates Grad-CAM for that selected model input.
