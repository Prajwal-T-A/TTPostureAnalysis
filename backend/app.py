# File: app.py
# ✅ This version fixes the file path for the fronthand model.
# ✅ No changes were needed in this file to fix the 415 error.

import os
import cv2
import torch
import numpy as np
import pandas as pd
import json
from flask import Flask, request, jsonify, Response, stream_with_context
from flask_cors import CORS
import mediapipe as mp
import torch.nn as nn
from werkzeug.utils import secure_filename
import time
import uuid
import math
import io, base64
import platform
import threading
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from scipy.interpolate import interp1d

# --- App Initialization ---
app = Flask(__name__)
CORS(app)

UPLOAD_FOLDER = 'uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Register coaching blueprint
try:
    from coaching.routes import coaching_bp
    app.register_blueprint(coaching_bp, url_prefix='/coaching')
    print("✓ Coaching blueprint registered successfully")
except ImportError as e:
    print(f"⚠ Warning: Could not import coaching blueprint: {e}")
except Exception as e:
    print(f"⚠ Warning: Could not register coaching blueprint: {e}")

# =====================================================================
# SECTION 1: POSTURE ANALYSIS (Correct/Incorrect)
# =====================================================================

# --- Config for Posture Analysis Model ---
SEQ_LEN = 80
IMU_CHANNELS = 10
KP_DIM = 33 * 4
D_MODEL = 128
N_HEAD = 8
N_LAYERS = 4
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'

### --- FIX: Corrected file path for the fronthand model --- ###
MODEL_PATHS = {
    "backhand": "best_posture.pt",
    "fronthand": "best_posture_2.pt" # Updated path to same directory as app.py
}

# --- MediaPipe Hands for Gesture Detection ---
mp_hands = mp.solutions.hands
hands_lock = threading.Lock()
# Windows-optimized settings for better compatibility
hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.3,  # Further lowered for Windows
    min_tracking_confidence=0.2,   # Further lowered for Windows
    model_complexity=0             # Use lighter model for Windows
)
static_hands = mp_hands.Hands(
    static_image_mode=True,
    max_num_hands=1,
    min_detection_confidence=0.3,
    model_complexity=0
)

# --- PyTorch Model Definition for Posture Analysis ---
class CNN_Transformer(nn.Module):
    def __init__(self):
        super().__init__();self.cnn = nn.Sequential(nn.Conv1d(KP_DIM + IMU_CHANNELS, 64, 3, padding=1),nn.ReLU(),nn.Conv1d(64, 128, 3, padding=1),nn.ReLU(),nn.Conv1d(128, D_MODEL, 3, padding=1),);self.pe = nn.Parameter(torch.randn(SEQ_LEN, D_MODEL));encoder_layer = nn.TransformerEncoderLayer(d_model=D_MODEL, nhead=N_HEAD, dim_feedforward=512);self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=N_LAYERS);self.fc = nn.Linear(D_MODEL, 1)
    def forward(self, x):
        x = x.transpose(1, 2);x = self.cnn(x);x = x.transpose(1, 2);x = x + self.pe;x = x.transpose(0, 1);x = self.transformer(x);x = x.mean(dim=0);return torch.sigmoid(self.fc(x)).squeeze()

# --- Load all posture models at startup ---
posture_models = {}
for name, path in MODEL_PATHS.items():
    try:
        if not os.path.exists(path):
            raise FileNotFoundError(f"Model file not found at {path}")
        model = CNN_Transformer().to(DEVICE)
        model.load_state_dict(torch.load(path, map_location=DEVICE))
        model.eval()
        posture_models[name] = model
        print(f"Successfully loaded model '{name}' from {path}")
    except Exception as e:
        print(f"Error loading model '{name}' from {path}: {e}")

# --- Helper Functions for Posture Analysis (unchanged) ---
def count_fingers(hand_landmarks):
    """Robust finger counting optimized for Windows with more lenient palm detection"""
    try:
        finger_tips = [4, 8, 12, 16, 20]  # Thumb, Index, Middle, Ring, Pinky
        finger_pips = [3, 6, 10, 14, 18]  # PIP joints for each finger
        
        fingers_up = 0
        h, w = 480, 640
        landmarks = []
        
        # Extract landmark coordinates
        for id, lm in enumerate(hand_landmarks.landmark):
            landmarks.append((lm.x * w, lm.y * h))
        
        # Thumb: More lenient detection
        thumb_tip = landmarks[finger_tips[0]]
        thumb_pip = landmarks[finger_pips[0]]
        thumb_mcp = landmarks[2]  # MCP joint
        
        # Check if thumb is extended (more lenient thresholds)
        thumb_extended = abs(thumb_tip[0] - thumb_mcp[0]) > abs(thumb_pip[0] - thumb_mcp[0]) * 0.7
        if thumb_extended:
            fingers_up += 1
        
        # Other fingers: More lenient detection
        for i in range(1, 5):
            tip_y = landmarks[finger_tips[i]][1]
            pip_y = landmarks[finger_pips[i]][1]
            mcp_y = landmarks[finger_pips[i] - 3][1]  # MCP joint
            
            # Finger is up if tip is significantly above PIP
            # Use MCP as reference for more reliable detection
            finger_length = abs(mcp_y - pip_y)
            tip_extension = pip_y - tip_y
            
            # More lenient threshold: finger is up if tip extends beyond 40% of finger length
            if tip_extension > finger_length * 0.4:
                fingers_up += 1
        
        print(f"🔍 Debug: Fingers up = {fingers_up}")
        return fingers_up
        
    except Exception as e:
        print(f"Error in finger counting: {e}")
        return 0  # Return 0 on error to avoid false positives

def video_to_keypoints(video_path):
    pose = mp.solutions.pose.Pose(static_image_mode=False, model_complexity=1);cap = cv2.VideoCapture(video_path);kps = []
    for _ in range(SEQ_LEN):
        ret, frame = cap.read()
        if not ret: break
        results = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        if results.pose_landmarks: vec = np.array([[lm.x, lm.y, lm.z, lm.visibility] for lm in results.pose_landmarks.landmark]).flatten()
        else: vec = np.zeros(KP_DIM)
        kps.append(vec)
    cap.release();pose.close()
    if not kps: return np.zeros((SEQ_LEN, KP_DIM), dtype=np.float32)
    kps = np.stack(kps)
    if len(kps) < SEQ_LEN: kps = np.vstack([kps, np.zeros((SEQ_LEN - len(kps), KP_DIM))])
    return kps.astype(np.float32)

def csv_to_imu(csv_path):
    df = pd.read_csv(csv_path);imu = df.iloc[:, 1:1 + IMU_CHANNELS].values;t_old = np.arange(len(imu));t_new = np.linspace(0, len(imu) - 1, SEQ_LEN);imu = np.array([np.interp(t_new, t_old, imu[:, ch]) for ch in range(IMU_CHANNELS)]).T;return imu.astype(np.float32)

def _get_camera_backends():
    """Return OpenCV camera backends appropriate for the host OS."""
    system = platform.system()
    if system == 'Darwin':
        return [cv2.CAP_AVFOUNDATION, cv2.CAP_ANY]
    if system == 'Windows':
        return [cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY]
    return [cv2.CAP_V4L2, cv2.CAP_ANY]


def _open_camera_with_warmup(indices=(0, 1), warmup_reads=15, warmup_delay=0.05):
    """Open a camera device and wait briefly for the first valid frame."""
    for idx in indices:
        for backend in _get_camera_backends():
            cap = None
            try:
                cap = cv2.VideoCapture(idx, backend)
                if not cap.isOpened():
                    cap.release()
                    continue
                for _ in range(warmup_reads):
                    ret, test_frame = cap.read()
                    if ret and test_frame is not None:
                        print(f"✅ Camera {idx} opened successfully with backend: {backend}")
                        return cap
                    time.sleep(warmup_delay)
                cap.release()
            except Exception as e:
                print(f"Failed to open camera {idx} with backend {backend}: {e}")
                if cap:
                    cap.release()
    return None


@app.route('/posture/detect_frame', methods=['POST'])
def posture_detect_frame():
    """Detect an open-palm gesture from a browser-captured webcam frame."""
    if 'frame' not in request.files:
        return jsonify({'error': 'No frame provided'}), 400
    try:
        raw_bytes = request.files['frame'].read()
        np_arr = np.frombuffer(raw_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return jsonify({'error': 'Invalid image frame'}), 400

        rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
        with hands_lock:
            results = static_hands.process(rgb)

        if results.multi_hand_landmarks:
            finger_count = count_fingers(results.multi_hand_landmarks[0])
            return jsonify({
                'hand_detected': True,
                'finger_count': finger_count,
                'gesture_found': finger_count >= 4
            })

        return jsonify({
            'hand_detected': False,
            'finger_count': 0,
            'gesture_found': False
        })
    except Exception as e:
        return jsonify({'error': f'Frame detection failed: {str(e)}'}), 500


@app.route('/posture/save_recording', methods=['POST'])
def posture_save_recording():
    """Save browser-recorded webcam frames into an MP4 + timestamp metadata."""
    frames = request.files.getlist('frames')
    if not frames:
        return jsonify({'error': 'No recorded frames provided'}), 400

    try:
        start_ts = float(request.form.get('start_timestamp', time.time() - 5.0))
        end_ts = float(request.form.get('end_timestamp', time.time()))
        duration = max(end_ts - start_ts, 0.5)

        decoded_frames = []
        for f in frames:
            arr = np.frombuffer(f.read(), np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is not None:
                decoded_frames.append(img)

        if not decoded_frames:
            return jsonify({'error': 'Could not decode any recorded video frames'}), 400

        height, width = decoded_frames[0].shape[:2]
        fps = max(1.0, min(30.0, len(decoded_frames) / duration))

        video_filename = f"capture_{uuid.uuid4().hex}.mp4"
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], video_filename)
        out = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'mp4v'), fps, (width, height))
        if not out.isOpened():
            return jsonify({'error': 'Failed to initialize video writer'}), 500

        try:
            for img in decoded_frames:
                if img.shape[1] != width or img.shape[0] != height:
                    img = cv2.resize(img, (width, height))
                out.write(img)
        finally:
            out.release()

        txt_filename = video_filename.replace('.mp4', '.txt')
        with open(os.path.join(app.config['UPLOAD_FOLDER'], txt_filename), 'w') as f:
            f.write(f"start_timestamp: {start_ts}\n")
            f.write(f"end_timestamp: {end_ts}\n")

        print(f"✅ Saved browser recording: {len(decoded_frames)} frames at {fps:.1f} fps -> {video_filename}")
        return jsonify({
            'status': 'finished',
            'video_filename': video_filename,
            'frames_saved': len(decoded_frames)
        })
    except Exception as e:
        return jsonify({'error': f'Failed to save recording: {str(e)}'}), 500


# --- Routes for Posture Analysis ---
@app.route('/posture/detect')
def posture_detect():
    def generate_events():
        yield f"data: {json.dumps({'status': 'detecting', 'message': 'Show open palm to camera...'})}\n\n"
        
        cap = _open_camera_with_warmup()
        
        if cap is None or not cap.isOpened():
            yield f"data: {json.dumps({'error': 'Could not open webcam. Please check camera permissions and ensure no other application is using the camera.'})}\n\n"
            return
        
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)  # Reduce buffer to get latest frames
        
        start_detection_time = time.time()
        detection_timeout = 30
        gesture_found = False
        frame_count = 0
        
        try:
            while time.time() - start_detection_time < detection_timeout:
                ret, frame = cap.read()
                if not ret:
                    time.sleep(0.01)
                    continue
                
                frame_count += 1
                
                # Skip every other frame for better performance
                if frame_count % 2 != 0:
                    continue
                
                rgb = cv2.cvtColor(cv2.flip(frame, 1), cv2.COLOR_BGR2RGB)
                with hands_lock:
                    results = hands.process(rgb)
                
                if results.multi_hand_landmarks:
                    finger_count = count_fingers(results.multi_hand_landmarks[0])
                    print(f"🖐️ Hand detected - Finger count: {finger_count}")
                    
                    if finger_count >= 4:
                        gesture_found = True
                        print(f"✅ Palm detected at frame {frame_count}")
                        break
                else:
                    if frame_count % 60 == 0:
                        print(f"👁️ No hand detected at frame {frame_count}")
                    
                # Send periodic status updates
                if frame_count % 30 == 0:  # Every ~1 second at 30fps
                    elapsed = int(time.time() - start_detection_time)
                    remaining = detection_timeout - elapsed
                    yield f"data: {json.dumps({'status': 'detecting', 'message': f'Show open palm to camera... ({remaining}s remaining)'})}\n\n"
            
            cap.release()
            
            if not gesture_found:
                yield f"data: {json.dumps({'error': 'Gesture not detected. Please ensure good lighting and hold your palm steady with all 5 fingers visible.'})}\n\n"
                return
            
            yield f"data: {json.dumps({'status': 'gesture_found', 'message': 'Get Ready...'})}\n\n"
            time.sleep(2)
            yield f"data: {json.dumps({'status': 'recording_started', 'message': 'Recording...'})}\n\n"
            
            record_cap = _open_camera_with_warmup()
            
            if record_cap is None or not record_cap.isOpened():
                yield f"data: {json.dumps({'error': 'Could not open camera for recording.'})}\n\n"
                return
            
            # Set recording properties
            record_cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            record_cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            record_cap.set(cv2.CAP_PROP_FPS, 30)
            record_cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            
            video_filename = f"capture_{uuid.uuid4().hex}.mp4"
            video_path = os.path.join(app.config['UPLOAD_FOLDER'], video_filename)
            
            # Get actual frame dimensions
            width = int(record_cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(record_cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            out = cv2.VideoWriter(video_path, cv2.VideoWriter_fourcc(*'mp4v'), 10.0, (width, height))
            
            record_start_time = time.time()
            recorded_frames = 0
            
            while time.time() - record_start_time < 5:
                rec_ret, rec_frame = record_cap.read()
                if rec_ret and rec_frame is not None:
                    out.write(rec_frame)
                    recorded_frames += 1
                else:
                    time.sleep(0.01)  # Brief pause on failed frame
            
            record_end_time = time.time()
            out.release()
            record_cap.release()
            
            print(f"✅ Recording completed: {recorded_frames} frames in {record_end_time - record_start_time:.2f} seconds")

            txt_filename = video_filename.replace('.mp4', '.txt')
            with open(os.path.join(app.config['UPLOAD_FOLDER'], txt_filename), 'w') as f:
                f.write(f"start_timestamp: {record_start_time}\n")
                f.write(f"end_timestamp: {record_end_time}\n")
            
            yield f"data: {json.dumps({'status': 'finished', 'video_filename': video_filename})}\n\n"
        finally:
            if cap.isOpened(): cap.release()
            
    return Response(stream_with_context(generate_events()), mimetype='text/event-stream')

@app.route('/posture/predict', methods=['POST'])
def posture_predict():
    model_type = request.form.get('model_type', 'backhand')
    if model_type not in posture_models:
        return jsonify({'error': f"Model type '{model_type}' is not available."}), 400
    posture_model = posture_models[model_type]
    if 'csv' not in request.files or 'video_filename' not in request.form:
        return jsonify({'error': 'Missing required files.'}), 400
    csv_file = request.files['csv']; video_filename = request.form['video_filename']
    video_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(video_filename))
    csv_path = os.path.join(app.config['UPLOAD_FOLDER'], secure_filename(csv_file.filename))
    csv_file.save(csv_path)
    try:
        kps = video_to_keypoints(video_path); imu = csv_to_imu(csv_path)
        seq = np.concatenate([kps, imu], axis=1)
        seq = torch.tensor(seq, dtype=torch.float32).unsqueeze(0).to(DEVICE)
        with torch.no_grad():
            output = posture_model(seq).item()
            prediction = output > 0.5
            confidence = output if prediction else 1 - output
        result = "Incorrect Posture" if prediction else "Correct Posture"
        
        # Generate comprehensive report immediately
        try:
            # Import coaching functions for report generation
            import sys
            import importlib
            coaching_routes = importlib.import_module('coaching.routes')
            
            # Generate session ID for this analysis
            import uuid
            from datetime import datetime
            session_id = f"posture_{uuid.uuid4().hex[:8]}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            player_id = f"player_{session_id[:8]}"
            
            # Generate comprehensive report using the helper functions
            report_data = {
                'report_id': f"posture_report_{session_id}",
                'player_id': player_id,
                'session_id': session_id,
                'video_filename': video_filename,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'posture_analysis',
                'analysis_summary': {
                    'prediction': result,
                    'confidence': confidence,
                    'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                    'overall_assessment': coaching_routes._get_overall_assessment(result, confidence)
                },
                'detailed_insights': coaching_routes._generate_detailed_insights(result, confidence),
                'performance_metrics': coaching_routes._generate_performance_metrics(result, confidence),
                'recommendations': coaching_routes._generate_report_recommendations(result, confidence),
                'improvement_areas': coaching_routes._generate_improvement_areas(result, confidence),
                'technical_analysis': coaching_routes._generate_technical_analysis(result, confidence),
                'summary': coaching_routes._generate_report_summary(result, confidence).strip(),
                'next_steps': coaching_routes._generate_next_steps(result, confidence)
            }
            
            # Try to store the report in database
            try:
                from coaching.database import CoachingDatabase
                coaching_db = CoachingDatabase()
                coaching_db.store_report(session_id, report_data)
                print(f"✓ Stored comprehensive report for session {session_id}")
            except Exception as db_error:
                print(f"⚠ Could not store report in database: {db_error}")
            
            # Generate drill recommendations based on the analysis
            try:
                from coaching.services import CoachingService
                coaching_service = CoachingService()
                
                # Create analysis data structure for drill recommendations
                analysis_data = {
                    'prediction': result,
                    'confidence': confidence,
                    'model_prediction': output,
                    'session_id': session_id
                }
                
                # Get personalized recommendations
                drill_recommendations = coaching_service.get_personalized_recommendations(analysis_data)
                if not drill_recommendations:
                    # Fallback to general recommendations
                    drill_recommendations = coaching_service.get_general_recommendations(player_id)
                
            except Exception as drill_error:
                print(f"⚠ Error generating drill recommendations: {drill_error}")
                drill_recommendations = [
                    {
                        'type': 'drill',
                        'title': 'Basic Stance Practice',
                        'description': 'Practice maintaining proper ready position',
                        'difficulty': 'beginner',
                        'duration': '10-15 minutes'
                    }
                ]
            
            # Return comprehensive response with everything the frontend needs
            return jsonify({
                'prediction': result, 
                'confidence': f'{confidence:.4f}',
                'drill_recommendations': drill_recommendations,
                'comprehensive_report': report_data,
                'report_available': True,
                'session_id': session_id,
                'analysis_timestamp': datetime.now().isoformat(),
                'immediate_feedback': {
                    'overall_assessment': report_data['analysis_summary']['overall_assessment'],
                    'confidence_level': report_data['analysis_summary']['confidence_level'],
                    'key_recommendations': [rec['title'] for rec in report_data['recommendations'][:3]],
                    'next_steps': report_data['next_steps'][:2]
                }
            })
            
        except Exception as report_error:
            print(f"⚠ Error generating comprehensive report: {report_error}")
            # Fallback to basic response if report generation fails
            basic_recommendations = []
            if "Correct" in result and confidence > 0.7:
                basic_recommendations = [
                    {
                        'type': 'drill',
                        'title': 'Consistency Training',
                        'description': 'Maintain your excellent form with consistency drills',
                        'difficulty': 'intermediate',
                        'duration': '20-25 minutes'
                    }
                ]
            elif "Correct" in result:
                basic_recommendations = [
                    {
                        'type': 'drill',
                        'title': 'Form Stabilization',
                        'description': 'Build consistency in your correct posture',
                        'difficulty': 'intermediate',
                        'duration': '15-20 minutes'
                    }
                ]
            else:
                basic_recommendations = [
                    {
                        'type': 'drill',
                        'title': 'Basic Posture Correction',
                        'description': 'Focus on fundamental posture improvements',
                        'difficulty': 'beginner',
                        'duration': '15-20 minutes'
                    }
                ]
            
            return jsonify({
                'prediction': result, 
                'confidence': f'{confidence:.4f}',
                'drill_recommendations': basic_recommendations,
                'report_error': f'Report generation failed: {str(report_error)}',
                'basic_analysis_only': True,
                'immediate_feedback': {
                    'overall_assessment': f"Analysis completed: {result} with {confidence:.1%} confidence",
                    'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                    'key_recommendations': [rec['title'] for rec in basic_recommendations],
                    'next_steps': ['Continue practicing', 'Focus on consistency']
                }
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =====================================================================
# SECTION 2: POSE COMPARISON AND FEEDBACK (This entire section is unchanged)
# =====================================================================

class PoseAnalyzer:
    def __init__(self):
        self.mp_pose = mp.solutions.pose
        self.pose = self.mp_pose.Pose(static_image_mode=False, model_complexity=1, smooth_landmarks=True, min_detection_confidence=0.5, min_tracking_confidence=0.5)
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles
    def calculate_angle(self, a, b, c):
        a, b, c = np.array(a), np.array(b), np.array(c)
        radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
        angle = np.abs(radians * 180.0 / np.pi)
        return 360 - angle if angle > 180.0 else angle
    def get_shoulder_level(self, landmarks):
        left, right = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value], landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        return abs(left.y - right.y) * 100
    def get_back_alignment(self, landmarks):
        left_s, right_s = landmarks[self.mp_pose.PoseLandmark.LEFT_SHOULDER.value], landmarks[self.mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
        left_h, right_h = landmarks[self.mp_pose.PoseLandmark.LEFT_HIP.value], landmarks[self.mp_pose.PoseLandmark.RIGHT_HIP.value]
        mid_shoulder_x, mid_hip_x = (left_s.x + right_s.x) / 2, (left_h.x + right_h.x) / 2
        return abs(mid_shoulder_x - mid_hip_x) * 100
    def process_frame(self, frame):
        results = self.pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        pose_data = {'left_knee_angle': 0, 'right_knee_angle': 0, 'left_elbow_angle': 0, 'right_elbow_angle': 0, 'shoulder_level': 0, 'back_alignment': 0}
        if results.pose_landmarks:
            self.mp_drawing.draw_landmarks(frame, results.pose_landmarks, self.mp_pose.POSE_CONNECTIONS, landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style())
            landmarks = results.pose_landmarks.landmark; h, w, _ = frame.shape
            try:
                lk_hip, lk_knee, lk_ankle = ([landmarks[p.value].x * w, landmarks[p.value].y * h] for p in [self.mp_pose.PoseLandmark.LEFT_HIP, self.mp_pose.PoseLandmark.LEFT_KNEE, self.mp_pose.PoseLandmark.LEFT_ANKLE])
                pose_data['left_knee_angle'] = self.calculate_angle(lk_hip, lk_knee, lk_ankle)
                rk_hip, rk_knee, rk_ankle = ([landmarks[p.value].x * w, landmarks[p.value].y * h] for p in [self.mp_pose.PoseLandmark.RIGHT_HIP, self.mp_pose.PoseLandmark.RIGHT_KNEE, self.mp_pose.PoseLandmark.RIGHT_ANKLE])
                pose_data['right_knee_angle'] = self.calculate_angle(rk_hip, rk_knee, rk_ankle)
                le_sh, le_el, le_wr = ([landmarks[p.value].x * w, landmarks[p.value].y * h] for p in [self.mp_pose.PoseLandmark.LEFT_SHOULDER, self.mp_pose.PoseLandmark.LEFT_ELBOW, self.mp_pose.PoseLandmark.LEFT_WRIST])
                pose_data['left_elbow_angle'] = self.calculate_angle(le_sh, le_el, le_wr)
                re_sh, re_el, re_wr = ([landmarks[p.value].x * w, landmarks[p.value].y * h] for p in [self.mp_pose.PoseLandmark.RIGHT_SHOULDER, self.mp_pose.PoseLandmark.RIGHT_ELBOW, self.mp_pose.PoseLandmark.RIGHT_WRIST])
                pose_data['right_elbow_angle'] = self.calculate_angle(re_sh, re_el, re_wr)
                pose_data['shoulder_level'] = self.get_shoulder_level(landmarks)
                pose_data['back_alignment'] = self.get_back_alignment(landmarks)
            except Exception: pass
        return frame, pose_data

class VideoStream:
    def __init__(self, video_path, stream_id):
        self.video_path = video_path; self.stream_id = stream_id; self.cap = None
        self.pose_analyzer = PoseAnalyzer(); self.is_running = False
    def start(self):
        self.cap = cv2.VideoCapture(self.video_path); self.is_running = True
        return self.cap.isOpened()
    def stop(self):
        self.is_running = False
        if self.cap: self.cap.release()
    def get_frame(self):
        if not self.cap or not self.is_running: return None
        ret, frame = self.cap.read()
        if not ret:
            self.is_running = False; return None
        frame = cv2.resize(frame, (640, 480))
        processed_frame, pose_data = self.pose_analyzer.process_frame(frame)
        (pose_data_history_1 if self.stream_id == 1 else pose_data_history_2).append(pose_data)
        return processed_frame

video_stream_1, video_stream_2 = None, None
pose_data_history_1, pose_data_history_2 = [], []

def align_sequences(seq1, seq2, num_points=100):
    x_new = np.linspace(0, 1, num_points)
    f1 = interp1d(np.linspace(0, 1, len(seq1)), seq1, kind="linear", fill_value="extrapolate")
    f2 = interp1d(np.linspace(0, 1, len(seq2)), seq2, kind="linear", fill_value="extrapolate")
    return f1(x_new), f2(x_new)

def compute_differences(data1, data2, label):
    seq1, seq2 = align_sequences(data1, data2)
    diff = np.abs(seq1 - seq2)
    plt.figure(figsize=(6, 3)); plt.plot(seq2, label="Reference"); plt.plot(seq1, label="User", linestyle="--")
    plt.title(f"{label} Comparison"); plt.xlabel("Frame (Normalized)"); plt.ylabel("Angle/Level"); plt.legend(); plt.grid(True)
    buf = io.BytesIO(); plt.savefig(buf, format="png"); plt.close()
    return {"label": label, "mean_error": float(np.mean(diff)), "max_error": float(np.max(diff)), "std_dev": float(np.std(diff)), "plot": base64.b64encode(buf.getvalue()).decode('utf-8')}

def provide_feedback(results, model_type='backhand'):
    backhand_thresholds = {"left_knee_angle": 15, "right_knee_angle": 15, "left_elbow_angle": 20, "right_elbow_angle": 20, "shoulder_level": 8, "back_alignment": 8}
    fronthand_thresholds = {"left_knee_angle": 18, "right_knee_angle": 18, "left_elbow_angle": 25, "right_elbow_angle": 25, "shoulder_level": 10, "back_alignment": 10}
    thresholds = fronthand_thresholds if model_type == 'fronthand' else backhand_thresholds
    feedback = []
    for r in results:
        if r['mean_error'] > thresholds.get(r['label'], 15):
            feedback.append(f"Focus on your {r['label'].replace('_', ' ')}. There's a noticeable difference compared to the reference video.")
    return feedback if feedback else ["Excellent form! Your movements closely match the reference."]

@app.route('/comparison/upload', methods=['POST'])
def comparison_upload():
    global video_stream_1, video_stream_2, pose_data_history_1, pose_data_history_2
    pose_data_history_1, pose_data_history_2 = [], []
    if video_stream_1: video_stream_1.stop()
    if video_stream_2: video_stream_2.stop()
    video1, video2 = request.files.get('video1'), request.files.get('video2')
    if not video1 or not video2: return jsonify({'error': 'Please upload both videos'}), 400
    video1_path, video2_path = f"uploads/video1_{uuid.uuid4().hex}.mp4", f"uploads/video2_{uuid.uuid4().hex}.mp4"
    video1.save(video1_path); video2.save(video2_path)
    video_stream_1, video_stream_2 = VideoStream(video1_path, 1), VideoStream(video2_path, 2)
    if video_stream_1.start() and video_stream_2.start(): return jsonify({'success': True})
    else: return jsonify({'error': 'Failed to load videos'}), 400

def generate_stream(stream):
    if not stream: return
    fps = stream.cap.get(cv2.CAP_PROP_FPS)
    delay = 1.0 / fps if fps > 0 else 0.03
    while stream.is_running:
        frame = stream.get_frame()
        if frame is not None:
            _, buffer = cv2.imencode('.jpg', frame)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(delay)

@app.route('/comparison/video_feed_1')
def video_feed_1():
    return Response(generate_stream(video_stream_1), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/comparison/video_feed_2')
def video_feed_2():
    return Response(generate_stream(video_stream_2), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/comparison/analyze', methods=['POST'])
def comparison_analyze():
    if not pose_data_history_1 or not pose_data_history_2:
        return jsonify({"error": "No pose data. Play videos before analyzing."}), 400
    data = request.get_json()
    model_type = data.get('model_type', 'backhand') if data else 'backhand'
    metrics = ["left_knee_angle", "right_knee_angle", "left_elbow_angle", "right_elbow_angle", "shoulder_level", "back_alignment"]
    results = [compute_differences([p[m] for p in pose_data_history_1], [p[m] for p in pose_data_history_2], m) for m in metrics]
    feedback = provide_feedback(results, model_type)
    total_error = sum(r['mean_error'] for r in results)
    overall_score = max(0, 100 - total_error)
    return jsonify({"results": results, "feedback": feedback, "overallScore": f"{overall_score:.1f}"})

@app.route('/comparison/stream_status')
def stream_status():
    s1_running = video_stream_1.is_running if video_stream_1 else False
    s2_running = video_stream_2.is_running if video_stream_2 else False
    return jsonify({ "stream1_finished": not s1_running, "stream2_finished": not s2_running })

@app.route('/comparison/upload_single', methods=['POST'])
def upload_single_video():
    """Upload a single video for analysis."""
    try:
        if 'video' not in request.files:
            return jsonify({'error': 'No video file provided'}), 400
        
        video_file = request.files['video']
        if video_file.filename == '':
            return jsonify({'error': 'No video file selected'}), 400
        
        # Save the uploaded video
        video_filename = f"single_{uuid.uuid4().hex}.mp4"
        video_path = os.path.join(app.config['UPLOAD_FOLDER'], video_filename)
        video_file.save(video_path)
        
        return jsonify({
            'success': True,
            'video_filename': video_filename,
            'message': 'Video uploaded successfully'
        })
        
    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@app.route('/posture/report/<session_id>', methods=['GET'])
def get_posture_report(session_id):
    """Get the comprehensive report for a posture analysis session."""
    try:
        from coaching.database import CoachingDatabase
        coaching_db = CoachingDatabase()
        
        # Try to get the report from database
        report_data = coaching_db.get_report(session_id)
        if report_data:
            return jsonify({
                'success': True,
                'data': report_data,
                'message': 'Report retrieved successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Report not found for session {session_id}'
            }), 404
            
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error retrieving report: {str(e)}'
        }), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=True, threaded=True)