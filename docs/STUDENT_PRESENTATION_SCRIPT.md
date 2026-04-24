# Student Presentation Script

Good day. This is the final website I made for my binary cantaloupe image classification project.

The website deploys my trained TensorFlow/Keras model as an interactive web application. The user can upload a fruit image and choose either full-image prediction or ROI crop prediction. ROI crop is useful when an image contains multiple fruits, because I can move the orange crop box onto the exact fruit or region that I want the model to classify.

After I click Predict, the selected region is resized to 224 by 224 pixels, which matches the input size used in my training pipeline. The model then outputs the probability that the selected image is a cantaloupe. The website uses the threshold slider to decide whether the final label is cantaloupe or not_cantaloupe.

The website also includes Grad-CAM explainability. It displays a blocky jet-style heatmap similar to the heatmaps produced in my notebook. Red and yellow regions represent stronger activation, while blue regions represent weaker activation. The overlay panel shows how the heatmap appears on top of the selected crop.

I also added a movable Grad-CAM studio. This lets me drag, resize, scale, and crop the heatmap visually so I can explain where the model is focusing and compare that focus with different parts of the selected image.

Finally, every prediction is saved into a SQLite database. The website keeps a prediction history and can export the results as a CSV file. This makes the system more complete and closer to a real deployable machine learning application.
