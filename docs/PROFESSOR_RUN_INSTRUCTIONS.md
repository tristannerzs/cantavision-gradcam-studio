# Professor Run Instructions

## Project Title

**CantaVision Grad-CAM Studio: A Web-Deployed Cantaloupe Classification System Using Transfer Learning, Region-of-Interest Cropping, and Interactive Model Explainability**

## Student Project Description

I made this website as the deployment component of my binary cantaloupe image classification project. The web application allows a user to upload an image, select a specific region of interest, classify the selected crop as **cantaloupe** or **not_cantaloupe**, and inspect the prediction using a Grad-CAM heatmap similar to the heatmap figures from my notebook output.

The website is designed so the professor can run it directly from the submitted GitHub repository or from a downloaded ZIP file.

## What the Website Demonstrates

- Binary fruit image classification: `cantaloupe` versus `not_cantaloupe`
- Transfer-learning model deployment using a saved TensorFlow/Keras model
- Region-of-interest selection for images with multiple fruits
- Confidence threshold adjustment
- Grad-CAM visual explanation using a jet-style heatmap
- Notebook-style Grad-CAM study panel with Original, Heatmap, and Overlay views
- Movable heatmap studio for interactive explanation
- SQLite database logging of predictions
- CSV export of prediction history

## Model File Requirement

Place the trained model in this exact location:

```text
models/cantaloupe_model.keras
```

Recommended model file:

```text
MIDTERM_Tristan_Job_Ulita_Model2_EfficientNetB0.keras
```

Rename it to:

```text
cantaloupe_model.keras
```

## Windows Run Instructions

1. Extract the project ZIP.
2. Open the folder.
3. Copy the trained model into:

```text
models/cantaloupe_model.keras
```

4. Double-click:

```text
launch_windows.bat
```

5. Wait for the virtual environment and requirements to install.
6. Open the website at:

```text
http://127.0.0.1:8000
```

## Manual VS Code Run Instructions

Open the project folder in VS Code and run:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Then open:

```text
http://127.0.0.1:8000
```

## How to Test the Website

1. Upload a fruit image.
2. Use **ROI crop** if the image has multiple fruits.
3. Drag the orange crop box around the exact fruit to classify.
4. Click **Predict ROI + Generate Grad-CAM**.
5. Check the three main result panels:
   - Original ROI / Model Input
   - Grad-CAM Heatmap
   - Overlay
6. Scroll to the movable heatmap studio.
7. Drag the heatmap over different parts of the image.
8. Adjust opacity, scale, X/Y position, and crop mask.
9. Check that the prediction is saved in the history area.
10. Export the CSV using the export button.

## If No Model Is Available Yet

The website can still be opened and the demo UI can be previewed using the **Preview demo UI** button. Real prediction requires the trained `.keras` model.

## Notes for Evaluation

The website uses the same binary decision rule as the prediction helper:

```text
P(cantaloupe) >= threshold = cantaloupe
P(cantaloupe) < threshold  = not_cantaloupe
```

The selected ROI is resized to `224 x 224` before prediction, which matches the model input size used in training.
