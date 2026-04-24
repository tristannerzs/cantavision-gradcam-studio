# GitHub Upload Guide

This file explains exactly how I would upload the completed website to GitHub.

## 1. Prepare the Project Folder

Make sure the project folder contains these files:

```text
app/
models/
data/
docs/
Dockerfile
requirements.txt
README.md
launch_windows.bat
render.yaml
config.json
```

## 2. Add the Model

Copy the trained model into:

```text
models/cantaloupe_model.keras
```

If the model is too large for GitHub, do not upload it normally. Use Git LFS or upload the model directly on Hugging Face.

## 3. Create a GitHub Repository

Recommended repository name:

```text
cantavision-gradcam-cantaloupe-classifier
```

## 4. Upload Using Git Commands

Open a terminal inside the project folder and run:

```bash
git init
git add .
git commit -m "Initial CantaVision Grad-CAM Studio website"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/cantavision-gradcam-cantaloupe-classifier.git
git push -u origin main
```

## 5. If the Model Is Larger Than GitHub Allows

Install and use Git LFS:

```bash
git lfs install
git lfs track "*.keras"
git add .gitattributes models/cantaloupe_model.keras
git commit -m "Add trained cantaloupe model with Git LFS"
git push
```

## 6. What to Put in the GitHub Description

```text
A web-deployed binary cantaloupe image classifier with ROI cropping, confidence thresholding, SQLite prediction logging, and interactive Grad-CAM heatmap visualization.
```

## 7. What to Put in the GitHub README Title

```text
CantaVision Grad-CAM Studio: Web-Based Cantaloupe Classification with Interactive Explainability
```
