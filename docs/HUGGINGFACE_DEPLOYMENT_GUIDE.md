# Hugging Face Deployment Guide

This file explains how I would deploy the website so anyone can open it online and try the cantaloupe classifier.

## Recommended Deployment Type

Use a **Hugging Face Space** with **Docker**.

## 1. Create the Space

1. Go to Hugging Face.
2. Click **New Space**.
3. Space name:

```text
cantavision-gradcam-studio
```

4. Select **Docker** as the SDK.
5. Set visibility to Public if the professor/class should access it.

## 2. Upload the Project

Upload the complete project folder contents, including:

```text
app/
models/
docs/
Dockerfile
requirements.txt
README.md
config.json
```

## 3. Add the Model

The model must be located at:

```text
models/cantaloupe_model.keras
```

If the model is too large for normal upload, upload it using Git LFS or use the Hugging Face web file uploader.

## 4. Dockerfile Already Included

The project already includes a Dockerfile that runs:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 7860
```

Hugging Face Spaces uses port `7860`, so no code changes are needed.

## 5. Wait for Build

After upload, Hugging Face will build the container. The first build can take several minutes because TensorFlow is large.

## 6. Test the Live Website

After the Space starts:

1. Open the Space URL.
2. Upload a fruit image.
3. Draw the ROI crop box.
4. Click **Predict ROI + Generate Grad-CAM**.
5. Confirm the Grad-CAM heatmap, overlay, movable studio, and history logging work.

## 7. Share the Link

Submit the public Space link with the GitHub repository link.

## Troubleshooting

### Build is slow

TensorFlow is large. The first build may take time.

### Space crashes from memory

Use EfficientNetB0 or MobileNetV2 model only, not multiple large models. If needed, use a paid Space hardware option.

### No model found

Confirm the model path is exactly:

```text
models/cantaloupe_model.keras
```
