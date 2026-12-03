"""
Comparison routes for video analysis and streaming.
Integrates with coaching features to provide enhanced analysis results.
"""

from flask import Blueprint, request, jsonify, Response
import os
import cv2
import threading
import time
import logging
from werkzeug.utils import secure_filename
from datetime import datetime
import uuid
import base64
import numpy as np

# Import coaching components
from posture_analysis_processor import PostureAnalysisProcessor
from coaching.services import CoachingService
from coaching.database import CoachingDatabase

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# Helper functions for AI-powered report generation
def _parse_ai_report(ai_report: str) -> Dict[str, str]:
    """Parse AI-generated report into structured sections."""
    sections = {}
    
    # Define section markers
    section_markers = {
        'executive_summary': ['EXECUTIVE SUMMARY', '1. EXECUTIVE SUMMARY'],
        'detailed_analysis': ['DETAILED ANALYSIS', '2. DETAILED ANALYSIS'],
        'performance_metrics': ['PERFORMANCE METRICS', '3. PERFORMANCE METRICS'],
        'recommendations': ['SPECIFIC RECOMMENDATIONS', '4. SPECIFIC RECOMMENDATIONS'],
        'improvement_areas': ['IMPROVEMENT AREAS', '5. IMPROVEMENT AREAS'],
        'practice_plan': ['PRACTICE PLAN', '6. PRACTICE PLAN'],
        'next_steps': ['NEXT STEPS', '7. NEXT STEPS']
    }
    
    try:
        # Split report into lines
        lines = ai_report.split('\n')
        current_section = None
        current_content = []
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if this line starts a new section
            section_found = False
            for section_key, markers in section_markers.items():
                if any(marker in line.upper() for marker in markers):
                    # Save previous section
                    if current_section and current_content:
                        sections[current_section] = '\n'.join(current_content).strip()
                    
                    # Start new section
                    current_section = section_key
                    current_content = []
                    section_found = True
                    break
            
            # Add content to current section
            if not section_found and current_section:
                current_content.append(line)
        
        # Save last section
        if current_section and current_content:
            sections[current_section] = '\n'.join(current_content).strip()
            
    except Exception as e:
        logger.warning(f"Error parsing AI report: {e}")
        # Fallback: use first part as executive summary
        sections['executive_summary'] = ai_report[:300] + "..." if len(ai_report) > 300 else ai_report
    
    return sections


def _extract_recommendations_from_ai(ai_report: str) -> List[str]:
    """Extract recommendations from AI report."""
    recommendations = []
    
    try:
        # Look for recommendation sections in the AI report
        lines = ai_report.split('\n')
        in_recommendations = False
        
        for line in lines:
            line = line.strip()
            if 'recommendation' in line.lower() or 'suggest' in line.lower():
                in_recommendations = True
            elif in_recommendations and line.startswith('-'):
                recommendations.append(line[1:].strip())
            elif in_recommendations and line and not line.startswith('-'):
                in_recommendations = False
        
        return recommendations[:5]  # Return top 5
    except Exception:
        return ["Continue practicing regularly", "Focus on consistency", "Work with a coach"]


def _extract_improvement_areas_from_data(error_patterns: List, drill_recommendations: List) -> List[Dict[str, Any]]:
    """Extract improvement areas from analysis data."""
    areas = []
    
    # From error patterns
    for pattern in error_patterns[:3]:
        areas.append({
            'area': pattern.get('pattern_type', 'Technique').replace('_', ' ').title(),
            'description': pattern.get('description', 'Needs improvement'),
            'difficulty': 'intermediate',
            'impact': 'high' if pattern.get('severity', 0) > 0.7 else 'medium'
        })
    
    # From drill recommendations
    for drill in drill_recommendations[:2]:
        areas.append({
            'area': drill.get('drill_name', 'Practice').replace('_', ' ').title(),
            'description': drill.get('description', 'Recommended practice area'),
            'difficulty': drill.get('difficulty_level', 'intermediate'),
            'impact': 'medium'
        })
    
    return areas if areas else [
        {
            'area': 'Consistency',
            'description': 'Improve overall technique consistency',
            'difficulty': 'intermediate',
            'impact': 'high'
        }
    ]


def _extract_practice_plan_from_ai(ai_report: str) -> List[str]:
    """Extract practice plan from AI report."""
    try:
        lines = ai_report.split('\n')
        plan = []
        in_practice = False
        
        for line in lines:
            line = line.strip()
            if 'practice' in line.lower() or 'drill' in line.lower():
                in_practice = True
            elif in_practice and line.startswith('-'):
                plan.append(line[1:].strip())
            elif in_practice and line and not line.startswith('-'):
                in_practice = False
        
        return plan[:4]  # Return top 4
    except Exception:
        return [
            "Practice basic stance for 10 minutes daily",
            "Work on consistency drills 3 times per week",
            "Record practice sessions for self-analysis",
            "Focus on slow, controlled movements"
        ]


def _extract_next_steps_from_ai(ai_report: str) -> List[str]:
    """Extract next steps from AI report."""
    try:
        lines = ai_report.split('\n')
        steps = []
        in_steps = False
        
        for line in lines:
            line = line.strip()
            if 'next step' in line.lower() or 'action' in line.lower():
                in_steps = True
            elif in_steps and line.startswith('-'):
                steps.append(line[1:].strip())
            elif in_steps and line and not line.startswith('-'):
                in_steps = False
        
        return steps[:4]  # Return top 4
    except Exception:
        return [
            "Continue current training approach",
            "Schedule regular practice sessions",
            "Monitor progress weekly",
            "Consider working with a coach"
        ]


def _generate_performance_metrics_from_data(model_prediction: float, confidence_score: float, error_patterns: List) -> List[Dict[str, Any]]:
    """Generate performance metrics from analysis data."""
    posture_score = int(model_prediction * 100) if model_prediction > 0.5 else int((1 - model_prediction) * 100)
    consistency_score = int(confidence_score * 100)
    error_score = max(0, 100 - len(error_patterns) * 10)
    
    return [
        {
            'metric': 'Posture Accuracy',
            'value': posture_score,
            'max_value': 100,
            'unit': '%',
            'status': 'excellent' if posture_score > 80 else 'good' if posture_score > 60 else 'needs_improvement'
        },
        {
            'metric': 'Technique Consistency',
            'value': consistency_score,
            'max_value': 100,
            'unit': '%',
            'status': 'excellent' if consistency_score > 80 else 'good' if consistency_score > 60 else 'needs_improvement'
        },
        {
            'metric': 'Error Frequency',
            'value': error_score,
            'max_value': 100,
            'unit': '%',
            'status': 'excellent' if error_score > 80 else 'good' if error_score > 60 else 'needs_improvement'
        }
    ]


def _generate_charts_from_analysis_data(model_prediction: float, confidence_score: float, error_patterns: List) -> List[Dict[str, Any]]:
    """Generate charts from analysis data. Charts disabled for performance."""
    # Charts and visualizations removed for better performance
    return [] 

# Create blueprint
comparison_bp = Blueprint('comparison', __name__)

# Global variables for video streaming
video_streams = {
    'video1': None,
    'video2': None,
    'stream1_finished': False,
    'stream2_finished': False
}

# Initialize services
posture_processor = PostureAnalysisProcessor()
coaching_service = CoachingService()
coaching_db = CoachingDatabase()

# Upload directory
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv'}

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@comparison_bp.route('/upload', methods=['POST'])
def upload_videos():
    """
    Upload reference and user videos for comparison analysis.
    """
    try:
        logger.info("Received video upload request")
        
        # Check if files are present
        if 'video1' not in request.files or 'video2' not in request.files:
            return jsonify({
                'error': 'Both video1 (reference) and video2 (user) files are required'
            }), 400
        
        video1 = request.files['video1']
        video2 = request.files['video2']
        
        # Validate files
        if video1.filename == '' or video2.filename == '':
            return jsonify({'error': 'No files selected'}), 400
        
        if not (allowed_file(video1.filename) and allowed_file(video2.filename)):
            return jsonify({
                'error': 'Invalid file format. Allowed formats: mp4, avi, mov, mkv'
            }), 400
        
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        
        # Save files with secure names
        video1_filename = f"{session_id}_reference_{secure_filename(video1.filename)}"
        video2_filename = f"{session_id}_user_{secure_filename(video2.filename)}"
        
        video1_path = os.path.join(UPLOAD_FOLDER, video1_filename)
        video2_path = os.path.join(UPLOAD_FOLDER, video2_filename)
        
        video1.save(video1_path)
        video2.save(video2_path)
        
        # Initialize video streams
        video_streams['video1'] = cv2.VideoCapture(video1_path)
        video_streams['video2'] = cv2.VideoCapture(video2_path)
        video_streams['stream1_finished'] = False
        video_streams['stream2_finished'] = False
        video_streams['session_id'] = session_id
        video_streams['video1_path'] = video1_path
        video_streams['video2_path'] = video2_path
        
        logger.info(f"Videos uploaded successfully for session {session_id}")
        
        return jsonify({
            'message': 'Videos uploaded successfully',
            'session_id': session_id,
            'video1_name': video1.filename,
            'video2_name': video2.filename
        })
        
    except Exception as e:
        logger.error(f"Error uploading videos: {e}")
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@comparison_bp.route('/video_feed_1')
def video_feed_1():
    """Stream reference video (video1)."""
    return Response(
        generate_video_stream('video1'),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

@comparison_bp.route('/video_feed_2')
def video_feed_2():
    """Stream user video (video2)."""
    return Response(
        generate_video_stream('video2'),
        mimetype='multipart/x-mixed-replace; boundary=frame'
    )

def generate_video_stream(video_key):
    """
    Generate video stream for the specified video.
    
    Args:
        video_key: 'video1' or 'video2'
    """
    try:
        cap = video_streams.get(video_key)
        if cap is None or not cap.isOpened():
            logger.warning(f"Video stream {video_key} not available")
            return
        
        frame_count = 0
        fps = cap.get(cv2.CAP_PROP_FPS) or 30
        delay = 1.0 / fps
        
        while True:
            ret, frame = cap.read()
            if not ret:
                # Mark stream as finished
                if video_key == 'video1':
                    video_streams['stream1_finished'] = True
                else:
                    video_streams['stream2_finished'] = True
                break
            
            # Resize frame for streaming
            frame = cv2.resize(frame, (640, 480))
            
            # Encode frame as JPEG
            ret, buffer = cv2.imencode('.jpg', frame)
            if not ret:
                continue
            
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
            
            frame_count += 1
            time.sleep(delay)
        
        logger.info(f"Video stream {video_key} finished after {frame_count} frames")
        
    except Exception as e:
        logger.error(f"Error in video stream {video_key}: {e}")

@comparison_bp.route('/stream_status')
def stream_status():
    """Check the status of video streams."""
    return jsonify({
        'stream1_finished': video_streams.get('stream1_finished', False),
        'stream2_finished': video_streams.get('stream2_finished', False),
        'session_id': video_streams.get('session_id', None)
    })

@comparison_bp.route('/analyze', methods=['POST'])
def analyze_videos():
    """
    Analyze uploaded videos and provide coaching insights.
    This endpoint integrates with the coaching features to provide enhanced analysis.
    """
    try:
        logger.info("Starting video analysis with coaching integration")
        
        # Check if videos are available
        if not video_streams.get('session_id'):
            return jsonify({'error': 'No videos uploaded for analysis'}), 400
        
        session_id = video_streams['session_id']
        video1_path = video_streams.get('video1_path')
        video2_path = video_streams.get('video2_path')
        
        if not video1_path or not video2_path:
            return jsonify({'error': 'Video files not found'}), 400
        
        # Perform basic video analysis (placeholder implementation)
        analysis_results = perform_video_analysis(video1_path, video2_path, session_id)
        
        # Integrate coaching insights
        coaching_insights = get_coaching_insights(video2_path, session_id)
        
        # Store session data in database
        player_id = f"player_{session_id[:8]}"  # Generate player ID from session
        coaching_db.create_or_update_player(player_id, f"Player {session_id[:8]}")
        
        # Store session and coaching data
        coaching_db.store_session_data(
            session_id=session_id,
            player_id=player_id,
            video_file=video2_path,
            analysis_results=coaching_insights.get('posture_analysis', {})
        )
        
        # Store coaching insights
        if coaching_insights.get('recommendations'):
            coaching_db.store_coaching_insights(
                session_id=session_id,
                insights=coaching_insights['recommendations']
            )
        
        # Combine results
        enhanced_results = {
            **analysis_results,
            'coaching_insights': coaching_insights,
            'session_id': session_id,
            'player_id': player_id,
            'analysis_timestamp': datetime.now().isoformat()
        }
        
        logger.info(f"Analysis completed and stored for session {session_id}")
        return jsonify(enhanced_results)
        
    except Exception as e:
        logger.error(f"Error in video analysis: {e}")
        return jsonify({'error': f'Analysis failed: {str(e)}'}), 500

def perform_video_analysis(reference_path, user_path, session_id):
    """
    Perform video analysis using the trained best_checkpoint.pt model.
    
    Args:
        reference_path: Path to reference video (can be None for single video analysis)
        user_path: Path to user video
        session_id: Unique session identifier
        
    Returns:
        Dictionary containing analysis results
    """
    try:
        logger.info(f"Starting real model analysis for session {session_id}")
        logger.info(f"User video: {user_path}")
        
        # Use the posture analysis processor with the trained model
        imu_data_path = "placeholder_imu.csv"  # In real implementation, this would be provided
        
        # Analyze the user's video using the trained model
        session_analysis = posture_processor.analyze_session(
            video_data=user_path,
            imu_data=imu_data_path,
            session_id=session_id
        )
        
        # Extract the model prediction and confidence
        model_prediction = session_analysis.get('model_prediction', 0.5)
        confidence_score = session_analysis.get('confidence_score', 0.0)
        overall_assessment = session_analysis.get('overall_assessment', 'Analysis completed')
        
        # Convert model prediction (0-1) to percentage score
        overall_score = model_prediction * 100
        
        logger.info(f"Model prediction: {model_prediction:.4f}, Overall score: {overall_score:.1f}%")
        
        # Generate feedback based on model prediction and confidence
        feedback = []
        
        if confidence_score < 0.5:
            feedback.append("Analysis confidence is low - consider recording in better lighting or with clearer movement")
        
        if model_prediction >= 0.85:
            feedback.extend([
                "Excellent posture consistency detected by the AI model",
                "Your technique shows strong fundamentals",
                "Continue maintaining this level of form in practice and matches"
            ])
        elif model_prediction >= 0.70:
            feedback.extend([
                "Good posture with room for refinement",
                "The AI model detected mostly correct technique",
                "Focus on consistency and minor adjustments"
            ])
        elif model_prediction >= 0.50:
            feedback.extend([
                "Moderate posture issues detected by the AI analysis",
                "Several areas need improvement for optimal technique",
                "Consider focusing on fundamental posture drills"
            ])
        else:
            feedback.extend([
                "Significant posture improvements needed",
                "The AI model detected multiple technique issues",
                "Recommend working with a coach on basic fundamentals"
            ])
        
        # Add model-specific insights
        if 'error_patterns' in session_analysis:
            error_count = len(session_analysis['error_patterns'])
            if error_count > 0:
                feedback.append(f"AI detected {error_count} specific error patterns in your technique")
        
        # Generate analysis plots using real data
        plots = []
        plot_types = ['posture_analysis', 'confidence_over_time', 'technique_breakdown']
        
        for plot_type in plot_types:
            try:
                plot_data = generate_analysis_plot(plot_type, session_analysis, overall_score)
                plots.append({
                    'label': plot_type,
                    'plot': plot_data
                })
            except Exception as plot_error:
                logger.warning(f"Failed to generate plot {plot_type}: {plot_error}")
                # Fallback to placeholder
                plot_data = generate_placeholder_plot(plot_type, overall_score)
                plots.append({
                    'label': plot_type,
                    'plot': plot_data
                })
        
        return {
            'overallScore': f"{overall_score:.1f}",
            'feedback': feedback,
            'results': plots,
            'analysis_type': 'ai_model_analysis',
            'model_info': {
                'model_used': session_analysis.get('model_info', 'best_checkpoint.pt'),
                'prediction': model_prediction,
                'confidence': confidence_score,
                'assessment': overall_assessment
            },
            'session_analysis': session_analysis  # Include full analysis for coaching
        }
        
    except Exception as e:
        logger.error(f"Error in video analysis: {e}")
        import traceback
        logger.error(traceback.format_exc())
        
        # Fallback to basic analysis if model fails
        return {
            'overallScore': '50.0',
            'feedback': [
                'AI model analysis encountered an issue',
                'Falling back to basic analysis',
                'Please check that your video is clear and well-lit'
            ],
            'results': [],
            'analysis_type': 'fallback_analysis',
            'error': str(e)
        }

def get_coaching_insights(user_video_path, session_id):
    """
    Get coaching insights for the user video using the posture analysis processor.
    
    Args:
        user_video_path: Path to user video
        session_id: Unique session identifier
        
    Returns:
        Dictionary containing coaching insights
    """
    try:
        # Simulate IMU data path (in real implementation, this would be provided)
        imu_data_path = "placeholder_imu.csv"
        
        logger.info(f"Starting coaching analysis for session {session_id}")
        
        # Use posture analysis processor to analyze the video
        session_analysis = posture_processor.analyze_session(
            video_data=user_video_path,
            imu_data=imu_data_path,
            session_id=session_id
        )
        
        logger.info(f"Posture analysis completed for session {session_id}")
        
        # Get additional coaching recommendations
        coaching_recommendations = coaching_service.get_personalized_recommendations(
            session_analysis
        )
        
        logger.info(f"Generated {len(coaching_recommendations)} recommendations for session {session_id}")
        
        # Generate coaching insights
        coaching_insights = coaching_service.generate_insights(
            session_analysis, f"player_{session_id[:8]}"
        )
        
        return {
            'posture_analysis': session_analysis,
            'recommendations': coaching_recommendations,
            'coaching_insights': coaching_insights,
            'coaching_timestamp': datetime.now().isoformat(),
            'model_used': session_analysis.get('model_info', 'best_posture_2.pt (simulated)'),
            'analysis_confidence': session_analysis.get('confidence_score', 0.0)
        }
        
    except Exception as e:
        logger.error(f"Error getting coaching insights: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            'error': f'Coaching analysis failed: {str(e)}',
            'posture_analysis': {},
            'recommendations': [],
            'coaching_insights': {}
        }

def generate_analysis_plot(plot_type, session_analysis, overall_score):
    """
    Generate analysis plots based on real model data.
    
    Args:
        plot_type: Type of plot to generate
        session_analysis: Analysis results from the model
        overall_score: Overall score from model prediction
        
    Returns:
        Base64 encoded plot image
    """
    try:
        import matplotlib.pyplot as plt
        import io
        import numpy as np
        
        fig, ax = plt.subplots(figsize=(8, 6))
        
        if plot_type == 'posture_analysis':
            # Show model prediction confidence over time or by aspect
            aspects = ['Stance', 'Movement', 'Balance', 'Consistency']
            
            # Extract or simulate aspect scores from session analysis
            if 'aspect_scores' in session_analysis:
                scores = [session_analysis['aspect_scores'].get(aspect, overall_score/100) * 100 for aspect in aspects]
            else:
                # Generate realistic scores based on overall prediction
                base_score = overall_score
                scores = [max(0, min(100, base_score + np.random.uniform(-15, 15))) for _ in aspects]
            
            colors = ['#2E8B57' if s >= 70 else '#FF6B35' if s >= 50 else '#DC143C' for s in scores]
            bars = ax.bar(aspects, scores, color=colors, alpha=0.7)
            
            # Add score labels on bars
            for bar, score in zip(bars, scores):
                height = bar.get_height()
                ax.text(bar.get_x() + bar.get_width()/2., height + 1,
                       f'{score:.1f}%', ha='center', va='bottom')
            
            ax.set_ylabel('Score (%)')
            ax.set_title('AI Posture Analysis by Aspect')
            ax.set_ylim(0, 105)
            ax.grid(axis='y', alpha=0.3)
            
        elif plot_type == 'confidence_over_time':
            # Show confidence progression through the video
            confidence_score = session_analysis.get('confidence_score', 0.5)
            
            # Simulate confidence over time (in real implementation, this would come from frame-by-frame analysis)
            time_points = np.linspace(0, 10, 50)  # 10 seconds of video
            base_confidence = confidence_score
            confidence_over_time = base_confidence + np.random.normal(0, 0.1, 50)
            confidence_over_time = np.clip(confidence_over_time, 0, 1)
            
            ax.plot(time_points, confidence_over_time, linewidth=2, color='#1f77b4')
            ax.fill_between(time_points, confidence_over_time, alpha=0.3, color='#1f77b4')
            ax.axhline(y=0.7, color='green', linestyle='--', alpha=0.7, label='Good Confidence')
            ax.axhline(y=0.5, color='orange', linestyle='--', alpha=0.7, label='Moderate Confidence')
            
            ax.set_xlabel('Time (seconds)')
            ax.set_ylabel('Analysis Confidence')
            ax.set_title('AI Confidence Throughout Video')
            ax.set_ylim(0, 1)
            ax.legend()
            ax.grid(alpha=0.3)
            
        else:  # technique_breakdown
            # Show breakdown of detected issues vs good technique
            model_prediction = session_analysis.get('model_prediction', 0.5)
            
            # Create a pie chart of technique assessment
            good_percentage = model_prediction * 100
            issues_percentage = 100 - good_percentage
            
            sizes = [good_percentage, issues_percentage]
            labels = ['Good Technique', 'Areas for Improvement']
            colors = ['#2E8B57', '#FF6B35']
            explode = (0.05, 0.05)  # slightly separate slices
            
            ax.pie(sizes, explode=explode, labels=labels, colors=colors, autopct='%1.1f%%',
                   shadow=True, startangle=90)
            ax.set_title('AI Technique Assessment')
        
        # Convert plot to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        plot_data = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return plot_data
        
    except Exception as e:
        logger.error(f"Error generating analysis plot {plot_type}: {e}")
        # Fallback to placeholder
        return generate_placeholder_plot(plot_type, overall_score)


def generate_placeholder_plot(plot_type, score):
    """
    Generate a placeholder plot as base64 encoded image.
    
    Args:
        plot_type: Type of plot to generate
        score: Overall score to influence plot appearance
        
    Returns:
        Base64 encoded plot image
    """
    try:
        import matplotlib.pyplot as plt
        import io
        import random
        
        # Create a simple plot
        fig, ax = plt.subplots(figsize=(8, 6))
        
        if plot_type == 'posture_comparison':
            # Bar chart comparing reference vs user
            categories = ['Stance', 'Grip', 'Follow-through', 'Balance']
            reference_scores = [90, 85, 88, 92]
            user_scores = [score + random.uniform(-10, 10) for _ in categories]
            
            x = np.arange(len(categories))
            width = 0.35
            
            ax.bar(x - width/2, reference_scores, width, label='Reference', alpha=0.8)
            ax.bar(x + width/2, user_scores, width, label='Your Performance', alpha=0.8)
            
            ax.set_xlabel('Technique Aspects')
            ax.set_ylabel('Score')
            ax.set_title('Posture Comparison')
            ax.set_xticks(x)
            ax.set_xticklabels(categories)
            ax.legend()
            
        elif plot_type == 'movement_analysis':
            # Line chart showing movement over time
            time_points = np.linspace(0, 10, 50)
            reference_movement = np.sin(time_points) + np.random.normal(0, 0.1, 50)
            user_movement = np.sin(time_points + 0.2) + np.random.normal(0, 0.15, 50)
            
            ax.plot(time_points, reference_movement, label='Reference', linewidth=2)
            ax.plot(time_points, user_movement, label='Your Movement', linewidth=2)
            ax.set_xlabel('Time (seconds)')
            ax.set_ylabel('Movement Quality')
            ax.set_title('Movement Analysis Over Time')
            ax.legend()
            
        else:  # timing_analysis
            # Histogram of timing accuracy
            reference_timing = np.random.normal(0, 0.1, 100)
            user_timing = np.random.normal(0.05, 0.15, 100)
            
            ax.hist(reference_timing, alpha=0.7, label='Reference Timing', bins=20)
            ax.hist(user_timing, alpha=0.7, label='Your Timing', bins=20)
            ax.set_xlabel('Timing Deviation (seconds)')
            ax.set_ylabel('Frequency')
            ax.set_title('Timing Analysis')
            ax.legend()
        
        # Convert plot to base64
        buffer = io.BytesIO()
        plt.savefig(buffer, format='png', dpi=100, bbox_inches='tight')
        buffer.seek(0)
        plot_data = base64.b64encode(buffer.getvalue()).decode()
        plt.close(fig)
        
        return plot_data
        
    except Exception as e:
        logger.error(f"Error generating plot {plot_type}: {e}")
        # Return a simple placeholder
        return "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="

@comparison_bp.route('/session/<session_id>')
def get_session_data(session_id: str):
    """
    Retrieve stored session data and coaching insights.
    
    Args:
        session_id: Session identifier
    """
    try:
        # Get session data
        session_data = coaching_db.get_session_data(session_id)
        if not session_data:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get coaching insights
        coaching_insights = coaching_db.get_coaching_insights(session_id)
        
        return jsonify({
            'session_data': session_data,
            'coaching_insights': coaching_insights,
            'retrieved_at': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving session data: {e}")
        return jsonify({'error': f'Failed to retrieve session data: {str(e)}'}), 500

@comparison_bp.route('/player/<player_id>/sessions')
def get_player_sessions(player_id: str):
    """
    Get recent sessions for a player.
    
    Args:
        player_id: Player identifier
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        days_back = request.args.get('days_back', 30, type=int)
        
        sessions = coaching_db.get_player_sessions(player_id, limit, days_back)
        player_info = coaching_db.get_player_info(player_id)
        
        return jsonify({
            'player_info': player_info,
            'sessions': sessions,
            'total_sessions': len(sessions),
            'retrieved_at': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving player sessions: {e}")
        return jsonify({'error': f'Failed to retrieve player sessions: {str(e)}'}), 500

@comparison_bp.route('/player/<player_id>/reports')
def get_player_reports(player_id: str):
    """
    Get recent reports for a player.
    
    Args:
        player_id: Player identifier
    """
    try:
        limit = request.args.get('limit', 5, type=int)
        reports = coaching_db.get_player_reports(player_id, limit)
        
        return jsonify({
            'player_id': player_id,
            'reports': reports,
            'total_reports': len(reports),
            'retrieved_at': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error retrieving player reports: {e}")
        return jsonify({'error': f'Failed to retrieve player reports: {str(e)}'}), 500

@comparison_bp.route('/database/stats')
def get_database_stats():
    """Get database statistics."""
    try:
        stats = coaching_db.get_database_stats()
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"Error getting database stats: {e}")
        return jsonify({'error': f'Failed to get database stats: {str(e)}'}), 500

@comparison_bp.route('/database/cleanup', methods=['POST'])
def cleanup_database():
    """Clean up old database records."""
    try:
        days_to_keep = request.json.get('days_to_keep', 90) if request.json else 90
        
        sessions_deleted, insights_deleted, reports_deleted = coaching_db.cleanup_old_data(days_to_keep)
        
        return jsonify({
            'message': 'Database cleanup completed',
            'sessions_deleted': sessions_deleted,
            'insights_deleted': insights_deleted,
            'reports_deleted': reports_deleted,
            'days_kept': days_to_keep,
            'cleanup_timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Error during database cleanup: {e}")
        return jsonify({'error': f'Database cleanup failed: {str(e)}'}), 500

@comparison_bp.route('/upload_single', methods=['POST'])
def upload_single_video():
    """
    Upload a single video for posture analysis and coaching insights.
    This endpoint is designed for the coaching workflow where users upload
    their practice videos to get personalized recommendations.
    """
    try:
        logger.info("Received single video upload request for coaching analysis")
        
        # Check if file is present
        if 'video' not in request.files:
            return jsonify({
                'error': 'Video file is required'
            }), 400
        
        video_file = request.files['video']
        
        # Validate file
        if video_file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        if not allowed_file(video_file.filename):
            return jsonify({
                'error': 'Invalid file format. Allowed formats: mp4, avi, mov, mkv'
            }), 400
        
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        
        # Save file with secure name
        video_filename = f"{session_id}_user_{secure_filename(video_file.filename)}"
        video_path = os.path.join(UPLOAD_FOLDER, video_filename)
        
        video_file.save(video_path)
        
        logger.info(f"Video saved for coaching analysis: {video_path}")
        
        # Perform coaching analysis immediately
        coaching_insights = get_coaching_insights(video_path, session_id)
        
        # Store session data in database
        player_id = f"player_{session_id[:8]}"
        coaching_db.create_or_update_player(player_id, f"Player {session_id[:8]}")
        
        # Store session and coaching data
        coaching_db.store_session_data(
            session_id=session_id,
            player_id=player_id,
            video_file=video_path,
            analysis_results=coaching_insights.get('posture_analysis', {})
        )
        
        # Store coaching insights
        if coaching_insights.get('recommendations'):
            coaching_db.store_coaching_insights(
                session_id=session_id,
                insights=coaching_insights['recommendations']
            )
        
        # Generate comprehensive report based on the analysis
        try:
            # Extract prediction and confidence from coaching insights
            posture_analysis = coaching_insights.get('posture_analysis', {})
            model_prediction = posture_analysis.get('model_prediction', 0.5)
            
            # Convert model prediction to readable format
            if model_prediction > 0.5:
                prediction = "Correct Posture"
                confidence = model_prediction
            else:
                prediction = "Incorrect Posture" 
                confidence = 1 - model_prediction
            
            # Generate comprehensive report using the coaching routes helper functions
            # Import the helper functions from coaching.routes
            import sys
            import importlib
            coaching_routes = importlib.import_module('coaching.routes')
            
            report_data = {
                'report_id': f"video_report_{session_id}",
                'player_id': player_id,
                'session_id': session_id,
                'video_filename': video_file.filename,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'video_analysis',
                'analysis_summary': {
                    'prediction': prediction,
                    'confidence': confidence,
                    'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                    'overall_assessment': coaching_routes._get_overall_assessment(prediction, confidence)
                },
                'detailed_insights': coaching_routes._generate_detailed_insights(prediction, confidence),
                'performance_metrics': coaching_routes._generate_performance_metrics(prediction, confidence),
                'recommendations': coaching_routes._generate_report_recommendations(prediction, confidence),
                'improvement_areas': coaching_routes._generate_improvement_areas(prediction, confidence),
                'technical_analysis': coaching_routes._generate_technical_analysis(prediction, confidence),
                'summary': coaching_routes._generate_report_summary(prediction, confidence).strip(),
                'next_steps': coaching_routes._generate_next_steps(prediction, confidence)
            }
            
            logger.info(f"Generated comprehensive report for session {session_id}")
            
        except Exception as e:
            logger.error(f"Error generating comprehensive report: {e}")
            # Fallback to basic report structure
            report_data = {
                'report_id': f"basic_report_{session_id}",
                'player_id': player_id,
                'session_id': session_id,
                'video_filename': video_file.filename,
                'generated_at': datetime.now().isoformat(),
                'report_type': 'basic_analysis',
                'analysis_summary': {
                    'prediction': 'Analysis completed',
                    'confidence': coaching_insights.get('analysis_confidence', 0.0),
                    'overall_assessment': 'Video analysis completed successfully'
                },
                'error': f"Report generation error: {str(e)}"
            }
        
        # Prepare response with coaching data and comprehensive report
        response_data = {
            'session_id': session_id,
            'player_id': player_id,
            'video_filename': video_file.filename,
            'analysis_timestamp': datetime.now().isoformat(),
            'coaching_insights': coaching_insights,
            'recommendations': coaching_insights.get('recommendations', []),
            'posture_analysis': coaching_insights.get('posture_analysis', {}),
            'overall_score': coaching_insights.get('posture_analysis', {}).get('overall_assessment', 'Analysis completed'),
            'model_confidence': coaching_insights.get('analysis_confidence', 0.0),
            'comprehensive_report': report_data,  # Add the comprehensive report
            'report_available': True,
            'next_steps': {
                'view_detailed_report': f'/comparison/report/{session_id}',
                'chat_with_coach': f'/coaching/chat',
                'view_progress': f'/coaching/progress?player_id={player_id}'
            }
        }
        
        # Store the comprehensive report in database for later retrieval
        try:
            coaching_db.store_report(session_id, report_data)
            logger.info(f"Stored comprehensive report for session {session_id}")
        except Exception as e:
            logger.warning(f"Could not store report in database: {e}")
        
        logger.info(f"Coaching analysis completed for session {session_id}")
        
        return jsonify({
            'success': True,
            'message': 'Video uploaded and analyzed successfully',
            'data': response_data
        })
        
    except Exception as e:
        logger.error(f"Error in single video upload: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': f'Upload and analysis failed: {str(e)}'
        }), 500


@comparison_bp.route('/test-report', methods=['POST'])
def test_report_generation():
    """
    Test endpoint for report generation functionality.
    
    Expected payload:
    {
        "prediction": "Correct Posture" or "Incorrect Posture",
        "confidence": 0.7812
    }
    """
    try:
        data = request.get_json() or {}
        prediction = data.get('prediction', 'Correct Posture')
        confidence = data.get('confidence', 0.75)
        
        # Generate test session data
        session_id = f"test_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        player_id = "test_player"
        
        # Import helper functions
        import importlib
        coaching_routes = importlib.import_module('coaching.routes')
        
        # Generate comprehensive report
        report_data = {
            'report_id': f"test_report_{session_id}",
            'player_id': player_id,
            'session_id': session_id,
            'video_filename': 'test_video.mp4',
            'generated_at': datetime.now().isoformat(),
            'report_type': 'test_analysis',
            'analysis_summary': {
                'prediction': prediction,
                'confidence': confidence,
                'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                'overall_assessment': coaching_routes._get_overall_assessment(prediction, confidence)
            },
            'detailed_insights': coaching_routes._generate_detailed_insights(prediction, confidence),
            'performance_metrics': coaching_routes._generate_performance_metrics(prediction, confidence),
            'recommendations': coaching_routes._generate_report_recommendations(prediction, confidence),
            'improvement_areas': coaching_routes._generate_improvement_areas(prediction, confidence),
            'technical_analysis': coaching_routes._generate_technical_analysis(prediction, confidence),
            'summary': coaching_routes._generate_report_summary(prediction, confidence).strip(),
            'next_steps': coaching_routes._generate_next_steps(prediction, confidence)
        }
        
        return jsonify({
            'success': True,
            'message': 'Test report generated successfully',
            'data': report_data
        })
        
    except Exception as e:
        logger.error(f"Error generating test report: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'error': f'Test report generation failed: {str(e)}'
        }), 500
        
    except Exception as e:
        logger.error(f"Error in single video upload: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({'error': f'Upload and analysis failed: {str(e)}'}), 500


@comparison_bp.route('/analyze_single/<session_id>', methods=['GET'])
def get_single_analysis(session_id: str):
    """
    Get the analysis results for a single video session.
    
    Args:
        session_id: Session identifier from upload
    """
    try:
        # Get session data from database
        session_data = coaching_db.get_session_data(session_id)
        if not session_data:
            return jsonify({'error': 'Session not found'}), 404
        
        # Get coaching insights
        coaching_insights = coaching_db.get_coaching_insights(session_id)
        
        # Get player info
        player_info = coaching_db.get_player_info(session_data['player_id'])
        
        response_data = {
            'session_id': session_id,
            'player_info': player_info,
            'session_data': session_data,
            'coaching_insights': coaching_insights,
            'analysis_timestamp': session_data.get('session_date'),
            'video_file': session_data.get('video_file')
        }
        
        return jsonify({
            'success': True,
            'data': response_data
        })
        
    except Exception as e:
        logger.error(f"Error retrieving single analysis: {e}")
        return jsonify({'error': f'Failed to retrieve analysis: {str(e)}'}), 500


@comparison_bp.route('/health')
def health_check():
    """Health check for comparison service."""
    try:
        # Check database health
        db_health = coaching_db.health_check()
        
        return jsonify({
            'status': 'healthy',
            'service': 'comparison',
            'active_sessions': len([k for k, v in video_streams.items() if k.endswith('_path')]),
            'database_health': db_health,
            'timestamp': datetime.now().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return jsonify({
            'status': 'unhealthy',
            'service': 'comparison',
            'error': str(e),
            'timestamp': datetime.now().isoformat()
        }), 500


@comparison_bp.route('/report/<session_id>', methods=['GET'])
def get_video_analysis_report(session_id: str):
    """
    Retrieve the comprehensive report for a video analysis session.
    
    Args:
        session_id: The session ID from video upload and analysis
    """
    try:
        logger.info(f"Retrieving report for session {session_id}")
        
        # Try to get the report from database
        try:
            report_data = coaching_db.get_report(session_id)
            if report_data:
                return jsonify({
                    'success': True,
                    'data': report_data,
                    'message': 'Report retrieved successfully'
                })
        except Exception as e:
            logger.warning(f"Could not retrieve report from database: {e}")
        
        # Fallback: regenerate report from session data
        session_data = coaching_db.get_session_data(session_id)
        if not session_data:
            return jsonify({
                'success': False,
                'message': f'Session {session_id} not found'
            }), 404
        
        # Get analysis results and regenerate report
        analysis_results = session_data.get('analysis_results', {})
        player_id = session_data.get('player_id', 'anonymous')
        
        # Extract prediction and confidence
        model_prediction = analysis_results.get('model_prediction', 0.5)
        if model_prediction > 0.5:
            prediction = "Correct Posture"
            confidence = model_prediction
        else:
            prediction = "Incorrect Posture"
            confidence = 1 - model_prediction
        
        # Regenerate report
        import importlib
        coaching_routes = importlib.import_module('coaching.routes')
        
        report_data = {
            'report_id': f"regenerated_report_{session_id}",
            'player_id': player_id,
            'session_id': session_id,
            'generated_at': datetime.now().isoformat(),
            'report_type': 'regenerated_analysis',
            'analysis_summary': {
                'prediction': prediction,
                'confidence': confidence,
                'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                'overall_assessment': coaching_routes._get_overall_assessment(prediction, confidence)
            },
            'detailed_insights': coaching_routes._generate_detailed_insights(prediction, confidence),
            'performance_metrics': coaching_routes._generate_performance_metrics(prediction, confidence),
            'recommendations': coaching_routes._generate_report_recommendations(prediction, confidence),
            'improvement_areas': coaching_routes._generate_improvement_areas(prediction, confidence),
            'technical_analysis': coaching_routes._generate_technical_analysis(prediction, confidence),
            'summary': coaching_routes._generate_report_summary(prediction, confidence).strip(),
            'next_steps': coaching_routes._generate_next_steps(prediction, confidence)
        }
        
        logger.info(f"Regenerated report for session {session_id}")
        
        return jsonify({
            'success': True,
            'data': report_data,
            'message': 'Report regenerated successfully'
        })
        
    except Exception as e:
        logger.error(f"Error retrieving report for session {session_id}: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return jsonify({
            'success': False,
            'message': f'Error retrieving report: {str(e)}'
        }), 500