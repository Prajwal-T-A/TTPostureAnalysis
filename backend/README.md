# 🏓 AI Table Tennis Coach: Full-Stack Analysis Application

An interactive, full-stack application for analyzing table tennis strokes using computer vision and machine learning. This project provides two main features: **real-time posture analysis** using custom-trained models and **comparative feedback** against a reference video.

The application is built with a React frontend and a unified Python backend powered by Flask, MediaPipe, and PyTorch.

## 🎯 Project Overview

This repository contains two main components: the **training pipeline** for creating the posture analysis models, and the **live web application** that serves these models and provides interactive feedback.

### ✨ Live Application Features
- **Dual Analysis Modes**:
    1.  **AI Posture Analysis**: Get a real-time "Correct" or "Incorrect" verdict on your form using a deep learning model.
    2.  **Pose Comparison & Feedback**: Upload your video and a reference video to get a detailed, side-by-side comparison of your technique, including joint angles and an overall score.
- **Multi-Stroke Support**: The application supports analysis for both **Front-Hand** and **Back-Hand** strokes, using dedicated models and analysis thresholds for each.
- **Interactive Frontend**: A clean, modern user interface that guides the user through the analysis process.
- **Unified Backend (`app.py`)**: A single, robust Flask server that handles everything from real-time gesture detection and video streaming to model inference and comparative analysis.

### 🧠 Model Training Overview
- Records table tennis training sessions with both video cameras and motion sensors.
- Automatically extracts body pose information from videos using AI.
- Fuses video data with IMU sensor data to create a complete picture of player movement.
- Uses a CNN + Transformer architecture to classify postures as correct or incorrect.

---

## 🚀 Live Application Workflow

The user experience is divided into two main paths, selectable from the landing page:

### 1. Posture Analysis (AI Prediction)
1.  **Select Stroke**: Choose "Front-Hand" or "Back-Hand" on the landing page.
2.  **Select Analysis**: Choose "Posture Analysis".
3.  **Gesture Trigger**: On the analysis page, show an open palm to the camera to initiate a 5-second video recording.
4.  **Upload Sensor Data**: After recording, upload the corresponding IMU sensor data from your `.csv` file.
5.  **Get Verdict**: The backend uses the selected trained model (`.pt` file) to provide an instant "Correct" or "Incorrect" posture classification with a confidence score.

### 2. Pose Comparison (Mathematical Analysis)
1.  **Select Stroke**: Choose "Front-Hand" or "Back-Hand" on the landing page.
2.  **Select Analysis**: Choose "Pose Comparison".
3.  **Upload Videos**: Upload two videos: a reference video (e.g., of a professional) and your own video.
4.  **Preview**: The application streams both videos side-by-side with real-time pose overlays.
5.  **Analyze & Get Feedback**: Once the videos finish playing, click "Analyze". The backend compares the joint angles frame-by-frame and provides:
    * An overall performance score.
    * Detailed graphs comparing key metrics (knee angles, elbow angles, etc.).
    * AI-generated textual feedback based on stroke-specific error thresholds.

---

## 🔌 Backend Integration

The frontend communicates with a Flask backend server running on `http://localhost:5001`.

### API Endpoints

#### Posture Analysis
* `GET /posture/detect` - Initiates a Server-Sent Event stream for real-time gesture detection and video recording.
* `POST /posture/predict` - Analyzes the recorded video and uploaded IMU data using the selected stroke model.

#### Pose Comparison
* `POST /comparison/upload` - Uploads the reference and user videos for processing.
* `POST /comparison/analyze` - Triggers the frame-by-frame comparison and generates feedback.
* `GET /comparison/video_feed_1` - Provides the multipart video stream for the reference video.
* `GET /comparison/video_feed_2` - Provides the multipart video stream for the user video.
* `GET /comparison/stream_status` - Reports if the video streams have finished playing.

### Data Flow
* **File Upload**: Videos and CSV files are sent via `FormData`.
* **Real-time Status**: Gesture detection uses Server-Sent Events (SSE) for live updates.
* **Results**: The backend returns a JSON response with analysis metrics, feedback, and plot images.
* **Visualization**: The frontend renders the results in a clean, interactive dashboard.

---

## 📁 Repository Structure

```
TableTennisPostureAnalysis/
├── 📄 app.py                   # Unified Flask backend for the live web application
├── 📄 creating_csv.py          # (Training) IMU data extraction & video alignment
├── 📄 labelling.py             # (Training) Label application to processed data
├── 📄 train_TT.py              # (Training) End-to-end training pipeline
├── 📄 labels.csv               # (Training) Central label mapping file
├── 📄 handcontrolVideo.py      # (Training) Standalone script for gesture-triggered data collection
├── 📄 pyproject.toml           # Project dependencies
├── 📁 DATA/                    # (Training) Final processed dataset
│   └── clip_id/
│       ├── clip_id.mp4
│       ├── clip_id.csv
│       └── clip_id.txt
├── 📁 second_shot/             # Contains the front-hand model
│   └── best_posture_2.pt
└── best_posture.pt              # Trained model for back-hand strokes
```
*Note: The React frontend application is maintained in a separate directory.*

### 🔧 Script Descriptions

| Script | Purpose |
|--------|---------|
| `app.py` | **Live Application Server**: Unified Flask backend that serves the entire interactive web application, including gesture detection, video streaming, model inference, and pose comparison. |
| `creating_csv.py` | **Training Data Prep**: Extracts & aligns IMU sensor data with video clips based on timestamps. |
| `labelling.py` | **Training Data Prep**: Applies labels from `labels.csv` to the dataset. |
| `train_TT.py` | **Model Training**: The end-to-end training pipeline for the posture classification model. |
| `handcontrolVideo.py` | **Data Collection Tool**: A standalone script to help collect training data via gesture control. Its logic is now integrated into `app.py` for the live application. |

---

## 🚀 Getting Started

To run the full-stack application, you need to start both the backend server and the frontend client.

### 1. Backend Setup

```bash
# Navigate to this repository's directory
cd TableTennisPostureAnalysis

# It is recommended to use a virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies from requirements.txt
pip install -r requirements.txt

# Run the backend server
python app.py
```
The backend server will start on `http://localhost:5001`.

### 2. Frontend Setup

```bash
# In a new terminal, navigate to your separate frontend project folder
cd path/to/your/frontend

# Install Node.js dependencies
npm install

# Run the frontend development server
npm run dev
```
The frontend application will open in your browser.

---

## 🔧 Development

### Available Scripts
In the frontend directory, you can run:
* `npm run dev`      # Starts the development server.
* `npm run build`    # Builds the app for production.
* `npm run preview`  # Previews the production build locally.
* `npm run lint`     # Runs the linter to check for code quality issues.

### Code Style
* **ESLint**: Enforces consistent code standards.
* **Prettier**: Handles automatic code formatting.
* **TypeScript**: Ensures strict type checking throughout the project.

### Project Conventions
* **Components**: Use PascalCase (`MyComponent.tsx`).
* **Utilities**: Use camelCase (`myFunction.ts`).
* **Imports**: Use absolute imports with the `@/` alias for cleaner paths.
* **Styling**: Primarily use Tailwind CSS utility classes; avoid custom CSS where possible.

---

## 🎯 Key Features Deep Dive

### 🔍 Posture Analysis Workflow
1.  **Camera Access**: The app requests permission to use the webcam.
2.  **Live Feed**: A real-time, mirrored video stream is displayed to the user.
3.  **Gesture Detection**: The backend's MediaPipe loop detects an open palm to trigger recording.
4.  **Data Upload**: The user uploads a `.csv` file containing IMU sensor data.
5.  **AI Prediction**: The backend selects the appropriate trained model (front-hand/back-hand) and makes a prediction.
6.  **Results**: The UI displays an instant "Correct/Incorrect" verdict with a confidence score.

### 📊 Pose Comparison Workflow
1.  **Video Upload**: User uploads a reference video and their performance video.
2.  **Backend Processing**: Videos are saved and prepared for streaming.
3.  **Metrics Calculation**: As the videos stream, MediaPipe calculates joint angles and alignments for every frame.
4.  **Visualization**: The frontend displays the two video streams with pose overlays.
5.  **Feedback Generation**: After the videos finish, the backend mathematically compares the two sets of pose data and generates an overall score, comparison plots, and textual feedback based on stroke-specific thresholds.
6.  **Results Dashboard**: A detailed dashboard displays all metrics and feedback.

---

## 🎨 Design System

### Color Palette
* **Primary**: Blue-to-emerald text and button gradients.
* **Success**: Green tones for success messages and icons.
* **Error**: Red tones for error messages and alerts.
* **Neutral**: A grayscale palette for text, backgrounds, and cards.

### Typography
* **Headings**: Bold and semi-bold font weights for clear hierarchy.
* **Body**: A clean, readable sans-serif font for all text content.

---

## 📱 Responsive Design
* **Mobile-first**: The UI is optimized for a seamless experience on all screen sizes.
* **Flexible Layouts**: The application uses CSS Grid and Flexbox for adaptive layouts.
* **Touch-friendly**: Buttons and interactive elements are large enough for easy use on touch devices.

---

## 🧠 Model Training Workflow

To retrain the models with your own data, follow these steps.

### Step 1: Data Organization
Organize your raw training data (videos, timestamps, sensor CSVs) as required by the processing scripts.

### Step 2: Data Preprocessing
```bash
# Extract IMU data and align with video clips
python creating_csv.py
```

### Step 3: Label Assignment
```bash
# Apply labels from the central labels.csv file
python labelling.py
```

### Step 4: Model Training
```bash
# Train the CNN + Transformer model
python train_TT.py
```
This script will generate a new trained model checkpoint (e.g., `best_posture_2.pt`).

---

## 🧠 Model Architecture

### Input Processing
- **Video Stream**: 
  - MediaPipe Pose → 33 keypoints
  - Each keypoint: (x, y, z, visibility) → 132D per frame
  - Sequence length: 80 frames
  
- **IMU Data**:
  - 10 channels: AccelX,Y,Z + GyroX,Y,Z + Pitch,Roll,Yaw,Alt
  - Resampled to 80 timesteps to match video
  - Combined with pose: (80, 142) tensor

### Model Components
```
Input: (batch_size, 80, 142)
    ↓
1D CNN Feature Extractor
    ↓
Transformer Encoder (4 layers, 8 heads, 128 hidden)
    ↓
Sigmoid Classifier
    ↓
Output: Binary classification (correct/incorrect)
```

### Training Configuration
- **Sequence Length**: 80 frames/timesteps
- **Batch Size**: 32
- **Learning Rate**: 2e-4
- **Epochs**: 75
- **Optimizer**: Adam
- **Loss Function**: Binary Cross-Entropy

---

## 📊 Results & Performance

The model achieves competitive performance on table tennis posture classification:
- **Training Accuracy**: Monitored and logged during training.
- **Model Checkpoint**: Automatically saves the best-performing model based on validation accuracy.
- **Evaluation Metrics**: The training script can be extended to report precision, recall, and F1-score.

---

## 🔮 Next Steps & Extensions

- **Database Integration**: Store user analysis results to track progress and improvement over time.
- **Advanced Feedback**: Visualize the user's skeleton overlayed on the reference video for direct comparison.
- **Model Interpretability**: Use techniques like attention visualization to show which parts of the input data the model is focusing on.

---

## 🤝 Contributing

1.  Fork the repository.
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`).
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`).
4.  Push to the branch (`git push origin feature/AmazingFeature`).
5.  Open a Pull Request.

---

## 📚 Citation

If you use this work in your research, please cite:
```bibtex
@software{tabletennis_posture_analysis,
  title={Table Tennis Posture Analysis using Video + Sensor Fusion},
  year={2025},
  url={[https://github.com/pkheria7/TableTennisPostureAnalysis](https://github.com/pkheria7/TableTennisPostureAnalysis)}
}
---

## 📄 License

This project is licensed under the MIT License - see the `LICENSE` file for details.

---

**⭐ Star this repository if you find it helpful!**