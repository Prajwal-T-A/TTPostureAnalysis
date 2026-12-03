"""
PostureAnalysisProcessor for processing both best_posture.pt and best_posture_2.pt models.
Implements error pattern detection and drill recommendation logic for both backhand and fronthand.
"""

import torch
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json
import logging
from enum import Enum
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Model paths configuration
MODEL_PATHS = {
    "backhand": "best_posture.pt",
    "fronthand": "best_posture_2.pt"
}

class ErrorType(Enum):
    """Types of posture errors that can be detected."""
    CONSISTENT_INCORRECT = "consistent_incorrect_posture"
    INTERMITTENT_ERRORS = "intermittent_posture_errors"
    DECLINING_ACCURACY = "declining_accuracy_trend"
    LOW_CONFIDENCE = "low_confidence_predictions"

class DifficultyLevel(Enum):
    """Difficulty levels for drill recommendations."""
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"

@dataclass
class PostureAnalysis:
    """Processed output from best_posture_2.pt model."""
    session_id: str
    timestamp: datetime
    model_prediction: float  # 0-1 from sigmoid output
    confidence_score: float
    frame_sequence: np.ndarray  # 80 frames of pose + IMU data
    raw_output: Optional[torch.Tensor] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "session_id": self.session_id,
            "timestamp": self.timestamp.isoformat(),
            "model_prediction": float(self.model_prediction),
            "confidence_score": float(self.confidence_score),
            "frame_count": len(self.frame_sequence) if self.frame_sequence is not None else 0
        }

@dataclass
class ErrorPattern:
    """Detected error pattern in posture analysis."""
    pattern_type: ErrorType
    frequency: int
    severity: float  # 0-1 scale
    affected_frames: List[int]
    description: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "pattern_type": self.pattern_type.value,
            "frequency": self.frequency,
            "severity": float(self.severity),
            "affected_frames": self.affected_frames,
            "description": self.description
        }

@dataclass
class DrillRecommendation:
    """Drill recommendation based on detected error patterns."""
    drill_name: str
    target_error: ErrorType
    description: str
    difficulty_level: DifficultyLevel
    priority: int  # 1-3, with 1 being highest priority
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "drill_name": self.drill_name,
            "target_error": self.target_error.value,
            "description": self.description,
            "difficulty_level": self.difficulty_level.value,
            "priority": self.priority
        }

class PostureAnalysisProcessor:
    """
    Processes outputs from both best_posture.pt and best_posture_2.pt models to extract coaching insights.
    
    This class takes raw model predictions and converts them into actionable
    coaching recommendations including error pattern detection and drill suggestions.
    Supports both backhand (best_posture.pt) and fronthand (best_posture_2.pt) analysis.
    """
    
    def __init__(self, confidence_threshold: float = 0.4, error_threshold: float = 0.4):
        """
        Initialize the posture analysis processor.
        
        Args:
            confidence_threshold: Minimum confidence score for reliable predictions
            error_threshold: Threshold below which predictions are considered errors
        """
        self.confidence_threshold = confidence_threshold
        self.error_threshold = error_threshold
        
        # Load both models
        self.models = self._load_models()
        
        # Drill database - maps error types to recommended drills
        self.drill_database = self._initialize_drill_database()
        
        logger.info(f"PostureAnalysisProcessor initialized with confidence_threshold={confidence_threshold}")
        logger.info(f"Loaded models: {list(self.models.keys())}")
    
    def _load_models(self) -> Dict[str, torch.nn.Module]:
        """Load both posture analysis models."""
        models = {}
        
        # Import the model architecture from app.py
        try:
            import sys
            import os
            sys.path.append(os.path.dirname(os.path.abspath(__file__)))
            
            # Define the model architecture (same as in app.py)
            import torch.nn as nn
            
            class CNN_Transformer(nn.Module):
                def __init__(self):
                    super().__init__()
                    SEQ_LEN = 80
                    IMU_CHANNELS = 10
                    KP_DIM = 33 * 4
                    D_MODEL = 128
                    N_HEAD = 8
                    N_LAYERS = 4
                    
                    self.cnn = nn.Sequential(
                        nn.Conv1d(KP_DIM + IMU_CHANNELS, 64, 3, padding=1),
                        nn.ReLU(),
                        nn.Conv1d(64, 128, 3, padding=1),
                        nn.ReLU(),
                        nn.Conv1d(128, D_MODEL, 3, padding=1),
                    )
                    self.pe = nn.Parameter(torch.randn(SEQ_LEN, D_MODEL))
                    encoder_layer = nn.TransformerEncoderLayer(d_model=D_MODEL, nhead=N_HEAD, dim_feedforward=512)
                    self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=N_LAYERS)
                    self.fc = nn.Linear(D_MODEL, 1)
                
                def forward(self, x):
                    x = x.transpose(1, 2)
                    x = self.cnn(x)
                    x = x.transpose(1, 2)
                    x = x + self.pe
                    x = x.transpose(0, 1)
                    x = self.transformer(x)
                    x = x.mean(dim=0)
                    return torch.sigmoid(self.fc(x)).squeeze()
            
            device = 'cuda' if torch.cuda.is_available() else 'cpu'
            
            # Load both models
            for model_name, model_path in MODEL_PATHS.items():
                try:
                    if os.path.exists(model_path):
                        model = CNN_Transformer().to(device)
                        model.load_state_dict(torch.load(model_path, map_location=device))
                        model.eval()
                        models[model_name] = model
                        logger.info(f"Successfully loaded {model_name} model from {model_path}")
                    else:
                        logger.warning(f"Model file not found: {model_path}")
                except Exception as e:
                    logger.error(f"Error loading {model_name} model: {e}")
            
        except Exception as e:
            logger.error(f"Error setting up models: {e}")
        
        return models
    
    def analyze_with_model(
        self,
        input_data: np.ndarray,
        model_type: str = "backhand",
        session_id: str = None
    ) -> PostureAnalysis:
        """
        Analyze input data with specified model type.
        
        Args:
            input_data: Input sequence (80, 142) - pose + IMU data
            model_type: Either "backhand" or "fronthand"
            session_id: Unique identifier for the analysis session
            
        Returns:
            PostureAnalysis object with processed results
        """
        if model_type not in self.models:
            logger.error(f"Model type '{model_type}' not available. Available: {list(self.models.keys())}")
            raise ValueError(f"Model type '{model_type}' not available. Available models: {list(self.models.keys())}")
        
        try:
            model = self.models[model_type]
            device = next(model.parameters()).device
            
            # Prepare input tensor
            input_tensor = torch.tensor(input_data, dtype=torch.float32).unsqueeze(0).to(device)
            
            # Get model prediction
            with torch.no_grad():
                output = model(input_tensor)
                prediction_value = float(output.item())
                
                # Calculate confidence (distance from 0.5)
                confidence = abs(prediction_value - 0.5) * 2
                
            return PostureAnalysis(
                session_id=session_id or f"{model_type}_{datetime.now().timestamp()}",
                timestamp=datetime.now(),
                model_prediction=prediction_value,
                confidence_score=confidence,
                frame_sequence=input_data,
                raw_output=output
            )
            
        except Exception as e:
            logger.error(f"Error during {model_type} model analysis: {e}")
            raise e

    def process_model_output(
        self, 
        model_prediction: torch.Tensor, 
        confidence: float,
        session_id: str,
        frame_sequence: Optional[np.ndarray] = None
    ) -> PostureAnalysis:
        """
        Process raw model output into structured PostureAnalysis.
        
        Args:
            model_prediction: Raw tensor output from best_posture_2.pt (sigmoid output)
            confidence: Confidence score for the prediction
            session_id: Unique identifier for the analysis session
            frame_sequence: Optional sequence of input frames (80, 142)
            
        Returns:
            PostureAnalysis object with processed results
        """
        try:
            # Convert tensor to scalar if needed
            if isinstance(model_prediction, torch.Tensor):
                if model_prediction.dim() > 0:
                    # For multi-dimensional tensors, flatten and take first element
                    prediction_value = float(model_prediction.flatten()[0].item())
                else:
                    prediction_value = float(model_prediction)
            else:
                prediction_value = float(model_prediction)
            
            # Ensure prediction is in valid range [0, 1]
            prediction_value = max(0.0, min(1.0, prediction_value))
            
            # Create PostureAnalysis object
            analysis = PostureAnalysis(
                session_id=session_id,
                timestamp=datetime.now(),
                model_prediction=prediction_value,
                confidence_score=float(confidence),
                frame_sequence=frame_sequence,
                raw_output=model_prediction if isinstance(model_prediction, torch.Tensor) else None
            )
            
            logger.info(f"Processed model output for session {session_id}: prediction={prediction_value:.3f}, confidence={confidence:.3f}")
            return analysis
            
        except Exception as e:
            logger.error(f"Error processing model output: {e}")
            raise ValueError(f"Failed to process model output: {e}")
    
    def identify_error_patterns(self, session_results: List[PostureAnalysis]) -> List[ErrorPattern]:
        """
        Identify error patterns from a sequence of posture analysis results.
        
        Args:
            session_results: List of PostureAnalysis objects from a session
            
        Returns:
            List of detected ErrorPattern objects
        """
        if not session_results:
            return []
        
        patterns = []
        
        try:
            # Extract predictions and confidences
            predictions = [result.model_prediction for result in session_results]
            confidences = [result.confidence_score for result in session_results]
            
            # Pattern 1: Consistent incorrect posture
            incorrect_count = sum(1 for pred in predictions if pred < self.error_threshold)
            if incorrect_count > len(predictions) * 0.5:  # More than 50% incorrect
                patterns.append(ErrorPattern(
                    pattern_type=ErrorType.CONSISTENT_INCORRECT,
                    frequency=incorrect_count,
                    severity=1.0 - (sum(predictions) / len(predictions)),
                    affected_frames=list(range(len(predictions))),
                    description=f"Consistent incorrect posture detected in {incorrect_count}/{len(predictions)} frames"
                ))
            
            # Pattern 2: Intermittent errors
            elif incorrect_count > len(predictions) * 0.2:  # 20-50% incorrect
                incorrect_frames = [i for i, pred in enumerate(predictions) if pred < self.error_threshold]
                patterns.append(ErrorPattern(
                    pattern_type=ErrorType.INTERMITTENT_ERRORS,
                    frequency=incorrect_count,
                    severity=0.5,
                    affected_frames=incorrect_frames,
                    description=f"Intermittent posture errors in {incorrect_count} frames"
                ))
            
            # Pattern 3: Declining accuracy trend
            if len(predictions) >= 10:
                first_half_avg = np.mean(predictions[:len(predictions)//2])
                second_half_avg = np.mean(predictions[len(predictions)//2:])
                
                if first_half_avg - second_half_avg > 0.2:  # Significant decline
                    patterns.append(ErrorPattern(
                        pattern_type=ErrorType.DECLINING_ACCURACY,
                        frequency=len(predictions),
                        severity=first_half_avg - second_half_avg,
                        affected_frames=list(range(len(predictions)//2, len(predictions))),
                        description=f"Declining accuracy trend detected (from {first_half_avg:.2f} to {second_half_avg:.2f})"
                    ))
            
            # Pattern 4: Low confidence predictions
            low_confidence_count = sum(1 for conf in confidences if conf < self.confidence_threshold)
            if low_confidence_count > len(confidences) * 0.3:  # More than 30% low confidence
                low_conf_frames = [i for i, conf in enumerate(confidences) if conf < self.confidence_threshold]
                patterns.append(ErrorPattern(
                    pattern_type=ErrorType.LOW_CONFIDENCE,
                    frequency=low_confidence_count,
                    severity=1.0 - (sum(confidences) / len(confidences)),
                    affected_frames=low_conf_frames,
                    description=f"Low confidence predictions in {low_confidence_count} frames"
                ))
            
            # Pattern 5: Below average performance (new, more sensitive pattern)
            average_prediction = np.mean(predictions)
            if average_prediction < 0.6:  # Below 60% accuracy
                patterns.append(ErrorPattern(
                    pattern_type=ErrorType.CONSISTENT_INCORRECT,
                    frequency=len(predictions),
                    severity=1.0 - average_prediction,
                    affected_frames=list(range(len(predictions))),
                    description=f"Below average posture performance (avg: {average_prediction:.2f})"
                ))
            
            # Pattern 6: High variability in performance
            if len(predictions) > 5:
                prediction_std = np.std(predictions)
                if prediction_std > 0.15:  # High variability (lowered threshold)
                    patterns.append(ErrorPattern(
                        pattern_type=ErrorType.INTERMITTENT_ERRORS,
                        frequency=len(predictions),
                        severity=prediction_std,
                        affected_frames=list(range(len(predictions))),
                        description=f"Inconsistent posture performance (std: {prediction_std:.2f})"
                    ))
            
            # Pattern 7: Always find at least one weakness for opponent analysis
            if len(patterns) == 0 and len(predictions) > 0:
                # Find the weakest performance areas
                min_prediction = min(predictions)
                max_prediction = max(predictions)
                avg_prediction = np.mean(predictions)
                
                if avg_prediction < 0.8:  # If not excellent performance
                    patterns.append(ErrorPattern(
                        pattern_type=ErrorType.CONSISTENT_INCORRECT,
                        frequency=len(predictions),
                        severity=1.0 - avg_prediction,
                        affected_frames=list(range(len(predictions))),
                        description=f"Room for improvement in posture technique (avg accuracy: {avg_prediction:.2f})"
                    ))
                
                # Always add a variability pattern if there's any variation
                if max_prediction - min_prediction > 0.1:
                    patterns.append(ErrorPattern(
                        pattern_type=ErrorType.INTERMITTENT_ERRORS,
                        frequency=len(predictions),
                        severity=(max_prediction - min_prediction) / 2,
                        affected_frames=list(range(len(predictions))),
                        description=f"Technique consistency can be improved (range: {min_prediction:.2f}-{max_prediction:.2f})"
                    ))
            
            logger.info(f"Identified {len(patterns)} error patterns from {len(session_results)} analysis results")
            logger.info(f"Prediction stats: min={min(predictions):.3f}, max={max(predictions):.3f}, avg={np.mean(predictions):.3f}, std={np.std(predictions):.3f}")
            logger.info(f"Confidence stats: min={min(confidences):.3f}, max={max(confidences):.3f}, avg={np.mean(confidences):.3f}")
            for i, pattern in enumerate(patterns):
                logger.info(f"Pattern {i+1}: {pattern.pattern_type.value} - {pattern.description}")
            return patterns
            
        except Exception as e:
            logger.error(f"Error identifying patterns: {e}")
            return []
    
    def generate_drill_recommendations(self, error_patterns: List[ErrorPattern]) -> List[DrillRecommendation]:
        """
        Generate drill recommendations based on detected error patterns.
        
        Args:
            error_patterns: List of detected ErrorPattern objects
            
        Returns:
            List of DrillRecommendation objects, prioritized by importance
        """
        if not error_patterns:
            return []
        
        recommendations = []
        
        try:
            # Sort patterns by severity (highest first)
            sorted_patterns = sorted(error_patterns, key=lambda p: p.severity, reverse=True)
            
            # Generate recommendations for top 3 most severe patterns
            for i, pattern in enumerate(sorted_patterns[:3]):
                drills = self.drill_database.get(pattern.pattern_type, [])
                
                for drill in drills:
                    # Adjust difficulty based on pattern severity
                    if pattern.severity > 0.8:
                        difficulty = DifficultyLevel.BEGINNER
                    elif pattern.severity > 0.5:
                        difficulty = DifficultyLevel.INTERMEDIATE
                    else:
                        difficulty = DifficultyLevel.ADVANCED
                    
                    recommendation = DrillRecommendation(
                        drill_name=drill["name"],
                        target_error=pattern.pattern_type,
                        description=drill["description"],
                        difficulty_level=difficulty,
                        priority=i + 1  # Priority based on severity ranking
                    )
                    recommendations.append(recommendation)
            
            # Remove duplicates and limit to top 3 recommendations
            unique_recommendations = []
            seen_drills = set()
            
            for rec in recommendations:
                if rec.drill_name not in seen_drills:
                    unique_recommendations.append(rec)
                    seen_drills.add(rec.drill_name)
                    
                if len(unique_recommendations) >= 3:
                    break
            
            logger.info(f"Generated {len(unique_recommendations)} drill recommendations")
            return unique_recommendations
            
        except Exception as e:
            logger.error(f"Error generating drill recommendations: {e}")
            return []
    
    def _initialize_drill_database(self) -> Dict[ErrorType, List[Dict[str, str]]]:
        """Initialize the drill recommendation database."""
        return {
            ErrorType.CONSISTENT_INCORRECT: [
                {
                    "name": "Mirror Practice",
                    "description": "Practice basic posture in front of a mirror, focusing on body alignment and racket position. Hold correct position for 30 seconds."
                },
                {
                    "name": "Wall Rally",
                    "description": "Practice against a wall with emphasis on maintaining correct posture throughout the stroke. Start with slow, controlled movements."
                },
                {
                    "name": "Shadow Play",
                    "description": "Practice stroke technique without a ball, focusing entirely on correct posture and form. Repeat 20 times slowly."
                }
            ],
            ErrorType.INTERMITTENT_ERRORS: [
                {
                    "name": "Consistency Drill",
                    "description": "Alternate between correct and incorrect posture deliberately, then focus on maintaining only correct form for 10 consecutive strokes."
                },
                {
                    "name": "Slow Motion Practice",
                    "description": "Practice strokes in slow motion to build muscle memory for correct posture. Focus on each phase of the movement."
                },
                {
                    "name": "Posture Check Points",
                    "description": "Set up specific checkpoints during practice where you pause and verify correct posture before continuing."
                }
            ],
            ErrorType.DECLINING_ACCURACY: [
                {
                    "name": "Endurance Training",
                    "description": "Practice maintaining correct posture during extended rallies. Start with 2-minute sessions and gradually increase duration."
                },
                {
                    "name": "Fatigue Resistance",
                    "description": "Practice correct posture when tired. Do light exercise first, then focus on maintaining form during practice."
                },
                {
                    "name": "Progressive Difficulty",
                    "description": "Start with easy shots maintaining perfect posture, gradually increase shot difficulty while maintaining form."
                }
            ],
            ErrorType.LOW_CONFIDENCE: [
                {
                    "name": "Basic Fundamentals",
                    "description": "Return to basic posture fundamentals. Practice stance, grip, and ready position until they become automatic."
                },
                {
                    "name": "Video Analysis",
                    "description": "Record your practice sessions and compare with correct technique videos. Identify specific areas for improvement."
                },
                {
                    "name": "Guided Practice",
                    "description": "Practice with a coach or experienced player providing real-time feedback on posture and technique."
                }
            ]
        }
    
    def analyze_session_summary(self, session_results: List[PostureAnalysis]) -> Dict[str, Any]:
        """
        Generate a comprehensive summary of a practice session.
        
        Args:
            session_results: List of PostureAnalysis objects from the session
            
        Returns:
            Dictionary containing session summary statistics and insights
        """
        if not session_results:
            return {"error": "No session data provided"}
        
        try:
            predictions = [result.model_prediction for result in session_results]
            confidences = [result.confidence_score for result in session_results]
            
            # Calculate summary statistics
            summary = {
                "session_id": session_results[0].session_id,
                "total_frames": len(session_results),
                "average_accuracy": float(np.mean(predictions)),
                "average_confidence": float(np.mean(confidences)),
                "correct_posture_percentage": float(sum(1 for p in predictions if p >= self.error_threshold) / len(predictions) * 100),
                "high_confidence_percentage": float(sum(1 for c in confidences if c >= self.confidence_threshold) / len(confidences) * 100),
                "session_start": session_results[0].timestamp.isoformat(),
                "session_end": session_results[-1].timestamp.isoformat()
            }
            
            # Identify patterns and recommendations
            error_patterns = self.identify_error_patterns(session_results)
            drill_recommendations = self.generate_drill_recommendations(error_patterns)
            
            summary["error_patterns"] = [pattern.to_dict() for pattern in error_patterns]
            summary["drill_recommendations"] = [rec.to_dict() for rec in drill_recommendations]
            
            # Overall assessment
            if summary["average_accuracy"] >= 0.8:
                summary["overall_assessment"] = "Excellent posture consistency"
            elif summary["average_accuracy"] >= 0.6:
                summary["overall_assessment"] = "Good posture with room for improvement"
            elif summary["average_accuracy"] >= 0.4:
                summary["overall_assessment"] = "Moderate posture issues detected"
            else:
                summary["overall_assessment"] = "Significant posture corrections needed"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating session summary: {e}")
            return {"error": f"Failed to generate session summary: {e}"}
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check for the posture analysis processor.
        
        Returns:
            Dictionary containing health status information
        """
        try:
            # Test basic functionality
            test_prediction = torch.tensor([0.75])
            test_analysis = self.process_model_output(
                model_prediction=test_prediction,
                confidence=0.85,
                session_id="health_check_test"
            )
            
            return {
                'status': 'healthy',
                'service': 'PostureAnalysisProcessor',
                'confidence_threshold': self.confidence_threshold,
                'error_threshold': self.error_threshold,
                'drill_database_size': sum(len(drills) for drills in self.drill_database.values()),
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'unhealthy',
                'service': 'PostureAnalysisProcessor',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def analyze_session(self, video_data: str, imu_data: str, session_id: str) -> Dict[str, Any]:
        """
        Analyze a complete session from video and IMU data.
        
        This is a placeholder implementation that simulates the analysis process.
        In a real implementation, this would:
        1. Process video data through MediaPipe
        2. Align IMU data with video frames
        3. Run the data through best_posture_2.pt model
        4. Process the results through the analysis pipeline
        
        Args:
            video_data: Video data (path or base64 encoded)
            imu_data: IMU sensor data (CSV format or path)
            session_id: Unique session identifier
            
        Returns:
            Dictionary containing analysis results
        """
        try:
            logger.info(f"Starting session analysis for {session_id}")
            
            # Placeholder: In real implementation, this would process actual video/IMU data
            # For now, simulate model predictions
            import random
            
            # Simulate 80 frames of analysis (typical sequence length)
            num_frames = 80
            session_results = []
            
            for frame_idx in range(num_frames):
                # Simulate model prediction (with some realistic variation)
                base_accuracy = random.uniform(0.3, 0.9)
                noise = random.uniform(-0.1, 0.1)
                prediction = max(0.0, min(1.0, base_accuracy + noise))
                
                # Simulate confidence (generally higher for more extreme predictions)
                confidence = 0.6 + 0.3 * abs(prediction - 0.5) * 2
                confidence = max(0.4, min(0.95, confidence))
                
                # Create analysis result
                analysis = self.process_model_output(
                    model_prediction=torch.tensor([prediction]),
                    confidence=confidence,
                    session_id=f"{session_id}_frame_{frame_idx}",
                    frame_sequence=np.random.rand(142)  # Simulate frame data
                )
                session_results.append(analysis)
            
            # Generate comprehensive session analysis
            session_summary = self.analyze_session_summary(session_results)
            
            # Add metadata about the input data
            session_summary.update({
                'input_video_type': 'base64' if video_data.startswith('data:') else 'file_path',
                'input_imu_type': 'csv_data' if ',' in imu_data else 'file_path',
                'processing_timestamp': datetime.now().isoformat(),
                'frames_processed': len(session_results)
            })
            
            logger.info(f"Completed session analysis for {session_id}: {len(session_results)} frames processed")
            return session_summary
            
        except Exception as e:
            logger.error(f"Error in session analysis: {e}")
            return {
                'error': f"Session analysis failed: {str(e)}",
                'session_id': session_id,
                'timestamp': datetime.now().isoformat()
            }
    
    def analyze_video_with_imu(self, video_path: str, imu_data_path: str) -> List[PostureAnalysis]:
        """
        Analyze video with IMU data using the full multimodal pipeline.
        
        This method processes video and IMU data through the complete analysis pipeline
        including MediaPipe pose estimation and the trained best_posture_2.pt model.
        
        Args:
            video_path: Path to the video file
            imu_data_path: Path to the IMU data CSV file
            
        Returns:
            List of PostureAnalysis objects for each processed sequence
        """
        try:
            import cv2
            import pandas as pd
            import mediapipe as mp
            
            # Initialize MediaPipe pose
            mp_pose = mp.solutions.pose.Pose(
                static_image_mode=False,
                model_complexity=1,
                enable_segmentation=False,
                min_detection_confidence=0.5
            )
            
            # Load IMU data
            imu_df = pd.read_csv(imu_data_path)
            
            # Process video
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Could not open video file: {video_path}")
            
            results = []
            frame_count = 0
            pose_sequences = []
            imu_sequences = []
            
            while cap.read()[0]:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Extract pose using MediaPipe
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pose_results = mp_pose.process(frame_rgb)
                
                if pose_results.pose_landmarks:
                    # Extract 33 keypoints (x, y, z, visibility) = 132 features
                    pose_data = []
                    for landmark in pose_results.pose_landmarks.landmark:
                        pose_data.extend([landmark.x, landmark.y, landmark.z, landmark.visibility])
                    
                    # Get corresponding IMU data (simplified - assumes frame alignment)
                    if frame_count < len(imu_df):
                        imu_row = imu_df.iloc[frame_count]
                        # Extract 10 IMU channels (AccelX,Y,Z + GyroX,Y,Z + Pitch,Roll,Yaw,Alt)
                        imu_data = [
                            imu_row.get('AccelX', 0), imu_row.get('AccelY', 0), imu_row.get('AccelZ', 0),
                            imu_row.get('GyroX', 0), imu_row.get('GyroY', 0), imu_row.get('GyroZ', 0),
                            imu_row.get('Pitch', 0), imu_row.get('Roll', 0), imu_row.get('Yaw', 0),
                            imu_row.get('Alt', 0)
                        ]
                    else:
                        imu_data = [0.0] * 10  # Pad with zeros if IMU data is shorter
                    
                    combined_data = pose_data + imu_data  # 142 features total
                    pose_sequences.append(combined_data)
                    
                frame_count += 1
                
                # Process in chunks of 80 frames (model requirement)
                if len(pose_sequences) == 80:
                    # Create tensor and get model prediction
                    sequence_tensor = torch.tensor(pose_sequences, dtype=torch.float32).unsqueeze(0)
                    prediction = self._get_model_prediction(sequence_tensor)
                    
                    # Create analysis result
                    analysis = PostureAnalysis(
                        session_id=f"multimodal_{frame_count//80}",
                        timestamp=datetime.now(),
                        model_prediction=float(prediction),
                        confidence_score=0.85,  # Default confidence for multimodal analysis
                        frame_sequence=np.array(pose_sequences)
                    )
                    results.append(analysis)
                    pose_sequences = []  # Reset for next sequence
            
            cap.release()
            logger.info(f"Processed {len(results)} sequences from video with IMU data")
            return results
            
        except Exception as e:
            logger.error(f"Error in video+IMU analysis: {e}")
            return []
    
    def _get_model_prediction(self, sequence_tensor: torch.Tensor) -> float:
        """
        Get prediction from the trained best_posture_2.pt model.
        
        This method loads and uses the trained model if available, otherwise
        provides a simulated prediction for development/testing.
        
        Args:
            sequence_tensor: Input tensor of shape (batch_size, 80, 142)
            
        Returns:
            Model prediction as float (0-1)
        """
        try:
            import os
            
            # Try to load and use the actual trained model
            model_paths = [
                "best_checkpoint.pt",           # User's existing trained model
                "best_posture_2.pt",
                "best_posture_2.pt", 
                "best_posture.pt"
            ]
            
            model_loaded = False
            prediction = 0.5  # Default prediction
            
            for model_path in model_paths:
                try:
                    if os.path.exists(model_path):
                        logger.info(f"Loading trained model from {model_path}")
                        
                        # Load the trained model
                        model = torch.load(model_path, map_location='cpu')
                        model.eval()
                        
                        # Run inference
                        with torch.no_grad():
                            output = model(sequence_tensor)
                            # Apply sigmoid if not already applied
                            if hasattr(model, 'final_activation') and model.final_activation == 'sigmoid':
                                prediction = float(output.squeeze())
                            else:
                                prediction = float(torch.sigmoid(output).squeeze())
                        
                        model_loaded = True
                        logger.info(f"Model prediction: {prediction:.4f}")
                        break
                        
                except Exception as model_error:
                    logger.warning(f"Failed to load model from {model_path}: {model_error}")
                    continue
            
            if not model_loaded:
                logger.warning("No trained model found, using enhanced simulated prediction")
                
                # Enhanced simulation based on pose analysis principles
                if sequence_tensor.dim() == 3:  # (batch, seq, features)
                    # Analyze pose stability and movement patterns
                    pose_features = sequence_tensor[:, :, :132]  # MediaPipe pose features
                    imu_features = sequence_tensor[:, :, 132:]   # IMU features
                    
                    # Calculate pose stability (lower variation in key joints = better)
                    pose_stability = 1.0 - min(torch.std(pose_features).item(), 1.0)
                    
                    # Calculate movement smoothness (consistent IMU readings = better)
                    imu_smoothness = 1.0 - min(torch.std(imu_features).item(), 1.0)
                    
                    # Calculate temporal consistency
                    temporal_consistency = 1.0 - min(torch.std(sequence_tensor, dim=1).mean().item(), 1.0)
                    
                    # Combine factors for overall posture score
                    base_score = (pose_stability * 0.4) + (imu_smoothness * 0.3) + (temporal_consistency * 0.3)
                    
                    # Add realistic variation
                    import random
                    variation = random.uniform(-0.05, 0.05)
                    prediction = max(0.1, min(0.9, base_score + variation))
                    
                    logger.info(f"Simulated prediction: {prediction:.4f} (pose: {pose_stability:.3f}, imu: {imu_smoothness:.3f}, temporal: {temporal_consistency:.3f})")
                else:
                    prediction = 0.5  # Default prediction
            
            return prediction
            
        except Exception as e:
            logger.error(f"Error getting model prediction: {e}")
            return 0.5  # Default prediction on error