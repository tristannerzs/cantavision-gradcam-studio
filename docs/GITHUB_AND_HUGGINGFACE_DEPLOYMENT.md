# GitHub and Hugging Face Deployment Instructions

This file explains how I upload and deploy the complete CantaVision Grad-CAM Studio website so anyone can access it online.

## Part A: Upload to GitHub

### 1. Create a Repository

1. Go to GitHub.
2. Click **New repository**.
3. Name it something like:

```text
cantavision-gradcam-studio
```

4. Keep it public if the professor needs to access it.
5. Do not initialize with a README if uploading this folder directly.

### 2. Prepare the Project Folder

Make sure this file exists:

```text
models/cantaloupe_model.keras
```

If the model file is too large, do not force it into normal Git. Use Git LFS or upload the model directly to Hugging Face Spaces later.

### 3. Push with Git

Open terminal inside the project folder:

```bash
git init
git add .
git commit -m "Initial CantaVision Grad-CAM Studio website"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```

### 4. If the Model Is Large, Use Git LFS

```bash
git lfs install
git lfs track "*.keras"
git add .gitattributes models/cantaloupe_model.keras
git commit -m "Add trained Keras model with Git LFS"
git push
```

## Part B: Deploy to Hugging Face Spaces

### 1. Create a Space

1. Go to Hugging Face.
2. Click **New Space**.
3. Choose a name, for example:

```text
cantavision-gradcam-studio
```

4. Select **Docker** as the SDK.
5. Choose public visibility if anyone should try it.

### 2. Upload Files

Upload the complete project folder to the Space, including:

```text
app/
models/
data/
Dockerfile
requirements.txt
config.json
```

Make sure the model is here:

```text
models/cantaloupe_model.keras
```

### 3. Wait for Build

Hugging Face will automatically use the included `Dockerfile` and start:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 7860
```

### 4. Open the Website

When the build finishes, open the Space URL. Anyone with the URL can upload an image and try the classifier.

## Part C: Deploy to Render

1. Push the project to GitHub.
2. Go to Render.
3. Click **New Web Service**.
4. Connect the GitHub repository.
5. Use Docker environment.
6. Render can use the included `render.yaml`.
7. Use a plan with enough memory for TensorFlow.

## Important Hosting Note

TensorFlow can use a lot of memory. Hugging Face Docker Spaces are usually easier for ML demos. Render may require a paid plan depending on model size and RAM.
