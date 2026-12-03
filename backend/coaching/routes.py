"""
Flask routes for coaching endpoints.
Implements the core coaching API structure with error handling and response formatting.
"""
 
from flask import Blueprint, request, jsonify, current_app
import logging
from typing import Dict, Any, Optional, List
import traceback
from datetime import datetime
import json

from posture_analysis_processor import PostureAnalysisProcessor
from coaching.services import CoachingService
from coaching.database import CoachingDatabase
from coaching.utils import validate_request_data, format_response
from coaching.opponent_analyzer import OpponentAnalyzer, OpponentAnalysis, Comparison, StrategyTip
from coaching.virtual_coach import VirtualCoach, CoachingContext
from coaching.conversation_manager import conversation_manager
from coaching.report_generator import ReportGenerator, TimePeriod, ReportType

# Create coaching blueprint
coaching_bp = Blueprint('coaching', __name__)

# Initialize services
posture_processor = PostureAnalysisProcessor()
coaching_service = CoachingService()
coaching_db = CoachingDatabase()
opponent_analyzer = OpponentAnalyzer()
virtual_coach = VirtualCoach()
report_generator = ReportGenerator()

logger = logging.getLogger(__name__)


# Helper functions for video analysis report generation
def _get_overall_assessment(prediction: str, confidence: float) -> str:
    """Generate overall assessment based on prediction and confidence."""
    if 'Correct' in prediction:
        if confidence > 0.8:
            return "Excellent posture with high confidence - maintain current technique"
        elif confidence > 0.6:
            return "Good posture with moderate confidence - minor refinements needed"
        else:
            return "Correct posture but low confidence - focus on consistency"
    else:
        if confidence > 0.7:
            return "Clear posture issues identified - fundamental corrections needed"
        elif confidence > 0.5:
            return "Moderate posture concerns - targeted improvements required"
        else:
            return "Posture analysis inconclusive - consider re-recording in better conditions"


def _generate_detailed_insights(prediction: str, confidence: float) -> List[Dict[str, Any]]:
    """Generate detailed insights based on analysis results."""
    insights = []
    
    if 'Correct' in prediction:
        if confidence > 0.7:
            insights.extend([
                {
                    'category': 'Technique',
                    'insight': 'Your posture demonstrates strong fundamentals with consistent form throughout the movement.',
                    'priority': 'low',
                    'confidence': confidence
                },
                {
                    'category': 'Consistency',
                    'insight': 'High confidence score indicates reliable technique that can be maintained under pressure.',
                    'priority': 'low',
                    'confidence': confidence
                },
                {
                    'category': 'Development',
                    'insight': 'Focus on advanced techniques and match application to continue improvement.',
                    'priority': 'medium',
                    'confidence': confidence
                }
            ])
        else:
            insights.extend([
                {
                    'category': 'Technique',
                    'insight': 'Your posture is generally correct but shows some inconsistency in execution.',
                    'priority': 'medium',
                    'confidence': confidence
                },
                {
                    'category': 'Stability',
                    'insight': 'Lower confidence suggests technique may break down under pressure or fatigue.',
                    'priority': 'high',
                    'confidence': confidence
                },
                {
                    'category': 'Practice Focus',
                    'insight': 'Concentrate on repetitive practice to build muscle memory and consistency.',
                    'priority': 'high',
                    'confidence': confidence
                }
            ])
    else:
        insights.extend([
            {
                'category': 'Technique',
                'insight': 'Significant posture issues detected that require immediate attention.',
                'priority': 'high',
                'confidence': confidence
            },
            {
                'category': 'Foundation',
                'insight': 'Focus on fundamental posture elements before advancing to complex techniques.',
                'priority': 'high',
                'confidence': confidence
            },
            {
                'category': 'Learning Path',
                'insight': 'Consider working with a coach to establish proper movement patterns.',
                'priority': 'high',
                'confidence': confidence
            }
        ])
    
    return insights


def _generate_performance_metrics(prediction: str, confidence: float) -> List[Dict[str, Any]]:
    """Generate performance metrics based on analysis."""
    posture_score = 85 if 'Correct' in prediction and confidence > 0.7 else 70 if 'Correct' in prediction else 40
    consistency_score = int(confidence * 100)
    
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
            'metric': 'Analysis Confidence',
            'value': int(confidence * 100),
            'max_value': 100,
            'unit': '%',
            'status': 'high' if confidence > 0.7 else 'medium' if confidence > 0.5 else 'low'
        }
    ]


def _generate_report_recommendations(prediction: str, confidence: float) -> List[Dict[str, Any]]:
    """Generate specific recommendations for the report."""
    if 'Correct' in prediction and confidence > 0.7:
        return [
            {
                'title': 'Maintain Excellence',
                'description': 'Continue current training regimen to maintain high-quality technique',
                'priority': 'medium',
                'timeframe': 'ongoing'
            },
            {
                'title': 'Advanced Training',
                'description': 'Incorporate advanced drills and match-specific scenarios',
                'priority': 'low',
                'timeframe': '2-4 weeks'
            }
        ]
    elif 'Correct' in prediction:
        return [
            {
                'title': 'Consistency Training',
                'description': 'Focus on repetitive practice to improve technique reliability',
                'priority': 'high',
                'timeframe': '1-2 weeks'
            },
            {
                'title': 'Form Stabilization',
                'description': 'Practice slow, controlled movements to build muscle memory',
                'priority': 'high',
                'timeframe': '1-3 weeks'
            }
        ]
    else:
        return [
            {
                'title': 'Fundamental Correction',
                'description': 'Work on basic posture elements with professional guidance',
                'priority': 'critical',
                'timeframe': '2-4 weeks'
            },
            {
                'title': 'Mirror Practice',
                'description': 'Practice basic movements in front of a mirror for visual feedback',
                'priority': 'high',
                'timeframe': '1-2 weeks'
            }
        ]


def _generate_improvement_areas(prediction: str, confidence: float) -> List[Dict[str, Any]]:
    """Generate specific areas for improvement."""
    if 'Correct' in prediction and confidence > 0.7:
        return [
            {
                'area': 'Match Application',
                'description': 'Apply current technique in competitive scenarios',
                'difficulty': 'advanced',
                'impact': 'medium'
            },
            {
                'area': 'Variation Training',
                'description': 'Practice technique variations for different situations',
                'difficulty': 'intermediate',
                'impact': 'medium'
            }
        ]
    elif 'Correct' in prediction:
        return [
            {
                'area': 'Consistency',
                'description': 'Improve reliability of correct posture execution',
                'difficulty': 'intermediate',
                'impact': 'high'
            },
            {
                'area': 'Muscle Memory',
                'description': 'Develop automatic correct movement patterns',
                'difficulty': 'intermediate',
                'impact': 'high'
            }
        ]
    else:
        return [
            {
                'area': 'Basic Posture',
                'description': 'Establish fundamental correct posture elements',
                'difficulty': 'beginner',
                'impact': 'critical'
            },
            {
                'area': 'Movement Mechanics',
                'description': 'Learn proper body positioning and movement flow',
                'difficulty': 'beginner',
                'impact': 'critical'
            }
        ]


def _generate_technical_analysis(prediction: str, confidence: float) -> Dict[str, Any]:
    """Generate technical analysis details."""
    return {
        'model_prediction': prediction,
        'confidence_score': confidence,
        'analysis_quality': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
        'recommendation_reliability': 'Very Reliable' if confidence > 0.8 else 'Reliable' if confidence > 0.6 else 'Moderate',
        'suggested_reanalysis': confidence < 0.5,
        'technical_notes': [
            f"AI model classified posture as: {prediction}",
            f"Prediction confidence: {confidence:.1%}",
            f"Analysis quality: {'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low'}"
        ]
    }


def _generate_analysis_charts(prediction: str, confidence: float) -> List[Dict[str, Any]]:
    """Generate chart data for the analysis report. Charts disabled for performance."""
    # Charts and visualizations removed for better performance
    return []


def _generate_report_summary(prediction: str, confidence: float) -> str:
    """Generate a comprehensive summary of the analysis."""
    if 'Correct' in prediction and confidence > 0.7:
        return f"""
        Excellent analysis results! Your posture demonstrates strong technical fundamentals with a confidence score of {confidence:.1%}. 
        The AI model classified your technique as correct with high reliability. Continue your current training approach while 
        incorporating advanced drills to further refine your skills. Your consistent form provides a solid foundation for 
        competitive play and advanced technique development.
        """
    elif 'Correct' in prediction:
        return f"""
        Good progress detected! Your posture is generally correct, though the confidence score of {confidence:.1%} suggests 
        some inconsistency in execution. Focus on repetitive practice and form stabilization exercises to build muscle memory. 
        With dedicated practice, you can achieve more reliable technique that will serve you well in competitive situations.
        """
    else:
        return f"""
        The analysis has identified significant areas for improvement in your posture technique. With a confidence score of 
        {confidence:.1%}, the AI model suggests focusing on fundamental corrections. This is a great opportunity to build 
        proper technique from the ground up. Consider working with a coach and practicing basic movements to establish 
        correct form before advancing to more complex techniques.
        """


def _generate_next_steps(prediction: str, confidence: float) -> List[str]:
    """Generate specific next steps for the player."""
    if 'Correct' in prediction and confidence > 0.7:
        return [
            "Continue current training regimen to maintain excellent form",
            "Incorporate match-specific scenarios into practice sessions",
            "Work on advanced technique variations and tactical applications",
            "Consider video analysis of competitive matches for further insights"
        ]
    elif 'Correct' in prediction:
        return [
            "Focus on consistency training with repetitive practice sessions",
            "Practice slow, controlled movements to build muscle memory",
            "Record practice sessions weekly to track improvement",
            "Work on maintaining form under pressure and fatigue"
        ]
    else:
        return [
            "Schedule sessions with a qualified table tennis coach",
            "Practice basic posture elements in front of a mirror",
            "Focus on fundamental movement patterns before advancing",
            "Re-analyze technique weekly to track improvement progress"
        ]


# Helper functions for enhanced opponent analysis
def _get_error_exploitation_tip(error) -> str:
    """Get specific tip for exploiting an error pattern"""
    error_type = str(error.pattern_type).lower()
    
    tips = {
        'consistent_incorrect': f"EXPLOIT CONSISTENT FLAW: Attack with aggressive shots when opponent shows this pattern (occurs {error.frequency} times)",
        'posture_drift': f"ENDURANCE STRATEGY: Extend rallies to exploit declining form (severity: {error.severity:.1%})",
        'inconsistent_form': f"RHYTHM DISRUPTION: Use pace variations to increase inconsistency (detected {error.frequency} times)",
        'timing_issues': f"TEMPO CONTROL: Use quick serves and slow returns to disrupt timing"
    }
    
    for key, tip in tips.items():
        if key in error_type:
            return tip
    
    return f"TARGET WEAKNESS: Focus attacks on this vulnerability (frequency: {error.frequency}, severity: {error.severity:.1%})"


def _interpret_consistency(consistency: float) -> str:
    """Interpret consistency rating with tactical advice"""
    if consistency > 0.8:
        return f"VERY CONSISTENT ({consistency:.1%}) - Opponent rarely makes unforced errors. Focus on forcing difficult shots."
    elif consistency > 0.6:
        return f"MODERATELY CONSISTENT ({consistency:.1%}) - Apply steady pressure to increase error rate."
    elif consistency > 0.4:
        return f"INCONSISTENT ({consistency:.1%}) - Maintain patient play, opponent will make errors."
    else:
        return f"VERY INCONSISTENT ({consistency:.1%}) - Apply any pressure, opponent makes frequent errors."


def _interpret_pressure_resistance(pressure_resistance: float) -> str:
    """Interpret pressure resistance with tactical advice"""
    if pressure_resistance > 0.7:
        return f"HIGH PRESSURE RESISTANCE ({pressure_resistance:.1%}) - Use strategic pressure at key moments only."
    elif pressure_resistance > 0.5:
        return f"MODERATE PRESSURE RESISTANCE ({pressure_resistance:.1%}) - Apply consistent pressure throughout match."
    else:
        return f"LOW PRESSURE RESISTANCE ({pressure_resistance:.1%}) - Apply aggressive pressure early and often."


def _interpret_fatigue_factor(fatigue_factor: float) -> str:
    """Interpret fatigue resistance with tactical advice"""
    if fatigue_factor > 0.8:
        return f"EXCELLENT ENDURANCE ({fatigue_factor:.1%}) - Cannot rely on opponent tiring, focus on tactical play."
    elif fatigue_factor > 0.6:
        return f"GOOD ENDURANCE ({fatigue_factor:.1%}) - Extend match length slightly to gain advantage."
    else:
        return f"POOR ENDURANCE ({fatigue_factor:.1%}) - Extend rallies and match length to exploit fatigue."


def _interpret_posture_stability(stability: float) -> str:
    """Interpret posture stability with tactical advice"""
    if stability > 0.7:
        return f"STABLE TECHNIQUE ({stability:.1%}) - Use precise placement and strategic shots."
    elif stability > 0.5:
        return f"MODERATE STABILITY ({stability:.1%}) - Use movement and direction changes to challenge balance."
    else:
        return f"UNSTABLE TECHNIQUE ({stability:.1%}) - Use wide shots and quick direction changes to exploit instability."


def _interpret_shot_quality(chars: dict) -> str:
    """Interpret shot quality distribution"""
    excellent = chars.get('excellent_shot_ratio', 0)
    poor = chars.get('poor_shot_ratio', 0)
    
    if excellent > 0.3:
        return f"HIGH QUALITY SHOTS ({excellent:.1%} excellent) - Expect strong offensive play, focus on defense."
    elif poor > 0.3:
        return f"FREQUENT POOR SHOTS ({poor:.1%} poor quality) - Apply pressure to force more errors."
    else:
        return f"AVERAGE SHOT QUALITY - Standard tactical approach recommended."


def _interpret_performance_trends(chars: dict) -> str:
    """Interpret performance trends over time"""
    trend = chars.get('performance_trend', 0)
    volatility = chars.get('performance_volatility', 0.1)
    
    if trend > 0.01:
        return f"IMPROVING DURING PLAY (trend: +{trend:.3f}) - Apply early pressure before opponent settles."
    elif trend < -0.01:
        return f"DECLINING DURING PLAY (trend: {trend:.3f}) - Be patient, performance drops over time."
    elif volatility > 0.15:
        return f"HIGHLY VOLATILE PERFORMANCE - Expect unpredictable play, stay adaptable."
    else:
        return f"STABLE PERFORMANCE - Consistent tactical approach will work."


def _calculate_overall_rating(opponent_analysis) -> str:
    """Calculate overall opponent rating"""
    accuracy = opponent_analysis.posture_accuracy
    chars = opponent_analysis.playing_characteristics
    error_count = len(opponent_analysis.common_errors)
    
    # Weighted scoring
    score = (accuracy * 0.4 + 
             chars.get('consistency', 0.5) * 0.3 + 
             chars.get('pressure_resistance', 0.6) * 0.2 + 
             max(0, 1 - error_count/10) * 0.1)
    
    if score > 0.8:
        return f"STRONG OPPONENT ({score:.1%}) - Requires high-level tactical play"
    elif score > 0.6:
        return f"COMPETENT OPPONENT ({score:.1%}) - Standard competitive approach"
    elif score > 0.4:
        return f"DEVELOPING OPPONENT ({score:.1%}) - Apply consistent pressure"
    else:
        return f"WEAK OPPONENT ({score:.1%}) - Aggressive approach recommended"


def _identify_opponent_strengths(chars: dict) -> list:
    """Identify opponent's key strengths"""
    strengths = []
    
    if chars.get('consistency', 0) > 0.7:
        strengths.append(f"High consistency ({chars.get('consistency', 0):.1%}) - rarely makes unforced errors")
    
    if chars.get('pressure_resistance', 0) > 0.7:
        strengths.append(f"Pressure resistant ({chars.get('pressure_resistance', 0):.1%}) - performs well under stress")
    
    if chars.get('excellent_shot_ratio', 0) > 0.25:
        strengths.append(f"Quality shot maker ({chars.get('excellent_shot_ratio', 0):.1%} excellent shots)")
    
    if chars.get('fatigue_factor', 0) > 0.8:
        strengths.append(f"Excellent endurance ({chars.get('fatigue_factor', 0):.1%}) - maintains performance")
    
    return strengths if strengths else ["No significant strengths identified"]


def _identify_critical_weaknesses(opponent_analysis) -> list:
    """Identify opponent's critical weaknesses"""
    weaknesses = []
    chars = opponent_analysis.playing_characteristics
    
    if opponent_analysis.posture_accuracy < 0.5:
        weaknesses.append(f"Poor technique accuracy ({opponent_analysis.posture_accuracy:.1%}) - major vulnerability")
    
    if chars.get('consistency', 1) < 0.5:
        weaknesses.append(f"Very inconsistent ({chars.get('consistency', 0):.1%}) - makes frequent errors")
    
    if chars.get('pressure_resistance', 1) < 0.5:
        weaknesses.append(f"Poor under pressure ({chars.get('pressure_resistance', 0):.1%}) - vulnerable to aggressive play")
    
    if chars.get('poor_shot_ratio', 0) > 0.3:
        weaknesses.append(f"High error rate ({chars.get('poor_shot_ratio', 0):.1%} poor shots)")
    
    # Critical error patterns
    for error in opponent_analysis.common_errors:
        if error.severity > 0.7:
            weaknesses.append(f"Critical {str(error.pattern_type).replace('ErrorType.', '').replace('_', ' ')} issue")
    
    return weaknesses if weaknesses else ["No critical weaknesses identified"]


def _identify_exploitable_patterns(opponent_analysis) -> list:
    """Identify specific patterns that can be exploited"""
    patterns = []
    chars = opponent_analysis.playing_characteristics
    
    # Performance trend exploitation
    if chars.get('performance_trend', 0) < -0.01:
        patterns.append(f"Performance declines over time - extend match length")
    
    # Fatigue exploitation
    if chars.get('fatigue_factor', 1) < 0.6:
        patterns.append(f"Tires quickly - use long rallies in later games")
    
    # Volatility exploitation
    if chars.get('performance_volatility', 0) > 0.15:
        patterns.append(f"Inconsistent performance - apply steady pressure")
    
    # Error pattern exploitation
    for error in opponent_analysis.common_errors:
        if error.frequency > 5:
            patterns.append(f"Frequent {str(error.pattern_type).replace('ErrorType.', '').replace('_', ' ')} - target this weakness")
    
    return patterns if patterns else ["No clear exploitable patterns identified"]


def _assess_match_difficulty(opponent_analysis) -> str:
    """Assess expected match difficulty"""
    accuracy = opponent_analysis.posture_accuracy
    chars = opponent_analysis.playing_characteristics
    error_count = len(opponent_analysis.common_errors)
    
    difficulty_score = (accuracy + 
                       chars.get('consistency', 0.5) + 
                       chars.get('pressure_resistance', 0.6)) / 3
    
    if difficulty_score > 0.75 and error_count < 2:
        return "VERY DIFFICULT - Expect a challenging match requiring top performance"
    elif difficulty_score > 0.6:
        return "MODERATE DIFFICULTY - Competitive match, execute game plan carefully"
    elif difficulty_score > 0.4:
        return "MANAGEABLE - Apply consistent pressure and capitalize on weaknesses"
    else:
        return "FAVORABLE MATCHUP - Aggressive approach should yield good results"


@coaching_bp.route('/reports/quick-analysis', methods=['POST'])
def generate_quick_analysis_report():
    """
    Generate a quick analysis report from simple prediction/confidence data.
    This is designed to work with the current frontend implementation.
    
    Expected payload:
    {
        "prediction": "Correct Posture" or "Incorrect Posture",
        "confidence": "0.7812" (as string),
        "player_id": "string" (optional)
    }
    """
    try:
        data = request.get_json()
        if not data:
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        prediction = data.get('prediction', 'Unknown')
        confidence_str = data.get('confidence', '0.5')
        player_id = data.get('player_id', 'anonymous')
        
        try:
            confidence = float(confidence_str)
        except (ValueError, TypeError):
            confidence = 0.5
        
        logger.info(f"Generating quick analysis report: {prediction}, confidence: {confidence}")
        
        # Generate comprehensive report using the same helper functions
        analysis_data = {
            'prediction': prediction,
            'confidence': confidence_str,
            'session_id': f'quick_{datetime.now().strftime("%Y%m%d_%H%M%S")}',
            'video_filename': 'recorded_video.mp4'
        }
        
        # Use the same report generation logic
        report_request = {
            'analysis_data': analysis_data,
            'player_id': player_id,
            'include_charts': True
        }
        
        # Generate the full report
        report_data = {
            'report_id': f"quick_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            'player_id': player_id,
            'generated_at': datetime.utcnow().isoformat(),
            'report_type': 'quick_analysis',
            'analysis_summary': {
                'prediction': prediction,
                'confidence': confidence,
                'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                'overall_assessment': _get_overall_assessment(prediction, confidence)
            },
            'detailed_insights': _generate_detailed_insights(prediction, confidence),
            'performance_metrics': _generate_performance_metrics(prediction, confidence),
            'recommendations': _generate_report_recommendations(prediction, confidence),
            'improvement_areas': _generate_improvement_areas(prediction, confidence),
            'technical_analysis': _generate_technical_analysis(prediction, confidence),
            'summary': _generate_report_summary(prediction, confidence).strip(),
            'next_steps': _generate_next_steps(prediction, confidence)
        }
        
        logger.info(f"Successfully generated quick analysis report for {player_id}")
        
        return format_response(
            success=True,
            data=report_data,
            message="Quick analysis report generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Error generating quick analysis report: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error generating quick report",
            status_code=500
        )


@coaching_bp.route('/analyze', methods=['POST'])
def analyze_posture():
    """
    Process posture data for coaching insights.
    
    Expected payload:
    {
        "session_id": "string",
        "video_data": "base64_encoded_video_or_path",
        "imu_data": "csv_data_or_path",
        "player_id": "string" (optional)
    }
    
    Requirements: 1.1, 1.2
    """
    try:
        # Validate request data
        data = request.get_json()
        if not data:
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        # Validate required fields
        required_fields = ['session_id', 'video_data', 'imu_data']
        validation_result = validate_request_data(data, required_fields)
        if not validation_result['valid']:
            return format_response(
                success=False,
                message=f"Missing required fields: {', '.join(validation_result['missing_fields'])}",
                status_code=400
            )
        
        session_id = data['session_id']
        video_data = data['video_data']
        imu_data = data['imu_data']
        player_id = data.get('player_id', 'anonymous')
        
        logger.info(f"Processing posture analysis for session {session_id}")
        
        # Process posture data using the existing processor
        analysis_result = posture_processor.analyze_session(
            video_data=video_data,
            imu_data=imu_data,
            session_id=session_id
        )
        
        # Generate coaching insights
        coaching_insights = coaching_service.generate_insights(
            analysis_result=analysis_result,
            player_id=player_id
        )
        
        # Get personalized recommendations
        recommendations = coaching_service.get_personalized_recommendations(analysis_result)
        
        # Store session data in database
        coaching_db.create_or_update_player(player_id, f"Player {player_id}")
        coaching_db.store_session_data(
            session_id=session_id,
            player_id=player_id,
            video_file=video_data if not video_data.startswith('data:') else f"session_{session_id}.mp4",
            analysis_results=analysis_result
        )
        
        # Store coaching insights and recommendations
        if recommendations:
            coaching_db.store_coaching_insights(session_id, recommendations)
        
        # Generate coaching notes for the recommendations
        coaching_notes = []
        try:
            error_patterns = analysis_result.get('error_patterns', [])
            coaching_notes = coaching_service.generate_personalized_notes(
                recommendations=recommendations,
                player_id=player_id,
                error_patterns=error_patterns
            )
        except Exception as e:
            logger.warning(f"Error generating coaching notes: {e}")
        
        # Format response
        response_data = {
            'session_id': session_id,
            'player_id': player_id,
            'analysis_timestamp': datetime.utcnow().isoformat(),
            'posture_analysis': analysis_result,
            'coaching_insights': coaching_insights,
            'recommendations': recommendations,
            'coaching_notes': coaching_notes,
            'recommendations_available': len(recommendations) > 0,
            'data_stored': True,
            'analysis_complete': True
        }
        
        logger.info(f"Successfully processed analysis for session {session_id}")
        
        return format_response(
            success=True,
            data=response_data,
            message="Posture analysis completed successfully"
        )
        
    except ValueError as e:
        logger.error(f"Validation error in posture analysis: {str(e)}")
        return format_response(
            success=False,
            message=f"Invalid input data: {str(e)}",
            status_code=400
        )
        
    except Exception as e:
        logger.error(f"Error in posture analysis: {str(e)}")
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error during posture analysis",
            status_code=500
        )


@coaching_bp.route('/health', methods=['GET'])
def coaching_health():
    """Health check for coaching endpoints."""
    try:
        # Check if services are available
        processor_status = posture_processor.health_check()
        coaching_status = coaching_service.health_check()
        database_status = coaching_db.health_check()
        virtual_coach_status = virtual_coach.health_check()
        conversation_status = conversation_manager.health_check()
        report_generator_status = report_generator.health_check()
        
        return format_response(
            success=True,
            data={
                'posture_processor': processor_status,
                'coaching_service': coaching_status,
                'coaching_database': database_status,
                'virtual_coach': virtual_coach_status,
                'conversation_manager': conversation_status,
                'report_generator': report_generator_status,
                'timestamp': datetime.utcnow().isoformat()
            },
            message="Coaching services are healthy"
        )
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return format_response(
            success=False,
            message="Health check failed",
            status_code=500
        )


@coaching_bp.route('/test-recommendations', methods=['POST'])
def test_recommendations():
    """Simple test endpoint for recommendations without validation."""
    try:
        logger.info("Test recommendations endpoint called")
        
        # Generate simple test recommendations
        test_recommendations = coaching_service.get_general_recommendations('test_player')
        
        return format_response(
            success=True,
            data={
                'recommendations': test_recommendations,
                'count': len(test_recommendations),
                'test': True
            },
            message="Test recommendations generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Test recommendations failed: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message=f"Test failed: {str(e)}",
            status_code=500
        )


@coaching_bp.route('/debug-request', methods=['POST'])
def debug_request():
    """Debug endpoint to see what data is being sent."""
    try:
        logger.info("Debug request endpoint called")
        logger.info(f"Content-Type: {request.content_type}")
        logger.info(f"Method: {request.method}")
        logger.info(f"Headers: {dict(request.headers)}")
        
        data = request.get_json()
        logger.info(f"JSON data: {data}")
        logger.info(f"Form data: {dict(request.form)}")
        logger.info(f"Files: {list(request.files.keys())}")
        
        return format_response(
            success=True,
            data={
                'received_json': data,
                'received_form': dict(request.form),
                'received_files': list(request.files.keys()),
                'content_type': request.content_type,
                'method': request.method
            },
            message="Debug data captured"
        )
        
    except Exception as e:
        logger.error(f"Debug request failed: {str(e)}")
        return format_response(
            success=False,
            message=f"Debug failed: {str(e)}",
            status_code=500
        )


@coaching_bp.route('/recommendations/session/<session_id>', methods=['GET'])
def get_session_recommendations(session_id: str):
    """
    Get recommendations for a specific session based on its analysis results.
    This endpoint is specifically designed to be called after video/CSV analysis.
    
    Query parameters:
    - limit: Maximum number of recommendations (default: 5)
    - difficulty: Preferred difficulty level (optional)
    """
    try:
        limit = request.args.get('limit', 5, type=int)
        difficulty_preference = request.args.get('difficulty', 'intermediate')
        
        logger.info(f"Getting recommendations for session {session_id}")
        
        # Get session data from database
        session_data = coaching_db.get_session_data(session_id)
        if not session_data:
            return format_response(
                success=False,
                message=f"Session {session_id} not found",
                status_code=404
            )
        
        player_id = session_data.get('player_id', 'anonymous')
        analysis_result = session_data.get('analysis_results', {})
        
        logger.info(f"Found session data for player {player_id}")
        logger.info(f"Analysis result keys: {list(analysis_result.keys()) if analysis_result else 'None'}")
        
        # Generate recommendations based on the analysis
        if analysis_result:
            recommendations = coaching_service.get_personalized_recommendations(analysis_result)
            logger.info(f"Generated {len(recommendations)} personalized recommendations")
        else:
            recommendations = coaching_service.get_general_recommendations(player_id)
            logger.info(f"Generated {len(recommendations)} general recommendations")
        
        # Apply difficulty filter if specified
        if difficulty_preference != 'intermediate':
            try:
                matching_recs = [r for r in recommendations if r.get('difficulty', 'intermediate') == difficulty_preference]
                other_recs = [r for r in recommendations if r.get('difficulty', 'intermediate') != difficulty_preference]
                recommendations = matching_recs + other_recs
            except Exception as e:
                logger.warning(f"Error applying difficulty filter: {e}")
        
        # Limit recommendations
        recommendations = recommendations[:limit]
        
        # Generate coaching notes
        coaching_notes = []
        try:
            error_patterns = analysis_result.get('error_patterns', []) if analysis_result else []
            coaching_notes = coaching_service.generate_personalized_notes(
                recommendations=recommendations,
                player_id=player_id,
                error_patterns=error_patterns
            )
        except Exception as e:
            logger.warning(f"Error generating coaching notes: {e}")
        
        response_data = {
            'session_id': session_id,
            'player_id': player_id,
            'recommendations': recommendations,
            'coaching_notes': coaching_notes,
            'total_count': len(recommendations),
            'has_analysis_data': bool(analysis_result),
            'difficulty_preference': difficulty_preference,
            'generated_at': datetime.utcnow().isoformat(),
            'based_on_analysis': True
        }
        
        return format_response(
            success=True,
            data=response_data,
            message="Session-based recommendations retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error getting session recommendations: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error retrieving session recommendations",
            status_code=500
        )


@coaching_bp.route('/reports/video-analysis', methods=['POST'])
def generate_video_analysis_report():
    """
    Generate a comprehensive report based on video analysis data.
    This endpoint creates detailed reports from the current video analysis session.
    
    Expected payload:
    {
        "analysis_data": {
            "prediction": "string",
            "confidence": "string",
            "session_id": "string" (optional),
            "video_filename": "string" (optional)
        },
        "player_id": "string" (optional),
        "include_charts": boolean (optional, default: true)
    }
    """
    try:
        data = request.get_json()
        if not data:
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        analysis_data = data.get('analysis_data', {})
        player_id = data.get('player_id', 'anonymous')
        include_charts = data.get('include_charts', True)
        
        logger.info(f"Generating video analysis report for player {player_id}")
        logger.info(f"Analysis data: {analysis_data}")
        
        # Extract analysis information
        prediction = analysis_data.get('prediction', 'Unknown')
        confidence_str = analysis_data.get('confidence', '0.5')
        session_id = analysis_data.get('session_id', f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}')
        video_filename = analysis_data.get('video_filename', 'analysis_video.mp4')
        
        try:
            confidence = float(confidence_str)
        except (ValueError, TypeError):
            confidence = 0.5
        
        # Generate comprehensive analysis report
        report_data = {
            'report_id': f"video_report_{session_id}",
            'player_id': player_id,
            'session_id': session_id,
            'video_filename': video_filename,
            'generated_at': datetime.utcnow().isoformat(),
            'report_type': 'video_analysis',
            'analysis_summary': {
                'prediction': prediction,
                'confidence': confidence,
                'confidence_level': 'High' if confidence > 0.7 else 'Medium' if confidence > 0.5 else 'Low',
                'overall_assessment': _get_overall_assessment(prediction, confidence)
            }
        }
        
        # Generate detailed insights based on prediction and confidence
        insights = _generate_detailed_insights(prediction, confidence)
        report_data['detailed_insights'] = insights
        
        # Generate performance metrics
        metrics = _generate_performance_metrics(prediction, confidence)
        report_data['performance_metrics'] = metrics
        
        # Generate recommendations
        recommendations = _generate_report_recommendations(prediction, confidence)
        report_data['recommendations'] = recommendations
        
        # Generate improvement areas
        improvement_areas = _generate_improvement_areas(prediction, confidence)
        report_data['improvement_areas'] = improvement_areas
        
        # Generate technical analysis
        technical_analysis = _generate_technical_analysis(prediction, confidence)
        report_data['technical_analysis'] = technical_analysis
        
        # Charts disabled for better performance
        
        # Generate summary and next steps
        report_data['summary'] = _generate_report_summary(prediction, confidence)
        report_data['next_steps'] = _generate_next_steps(prediction, confidence)
        
        # Store report in database if session_id is available
        try:
            if session_id and session_id != f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}':
                coaching_db.store_report(session_id, report_data)
                logger.info(f"Stored report for session {session_id}")
        except Exception as e:
            logger.warning(f"Could not store report: {e}")
        
        logger.info(f"Successfully generated video analysis report for {player_id}")
        
        return format_response(
            success=True,
            data=report_data,
            message="Video analysis report generated successfully"
        )
        
    except Exception as e:
        logger.error(f"Error generating video analysis report: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error generating report",
            status_code=500
        )


@coaching_bp.route('/reports', methods=['POST'])
def generate_coaching_report():
    """
    Generate comprehensive coaching reports for players.
    
    Expected payload:
    {
        "player_id": "string",
        "time_period": "last_week|last_month|last_3_months|all_time|custom",
        "start_date": "YYYY-MM-DD" (optional, for custom time period),
        "end_date": "YYYY-MM-DD" (optional, for custom time period),
        "report_type": "player_progress|session_summary" (optional, default: player_progress),
        "include_charts": boolean (optional, default: true)
    }
    
    Requirements: 4.1, 4.2, 4.3
    """
    try:
        # Validate request data
        data = request.get_json()
        if not data:
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        # Validate required fields
        required_fields = ['player_id', 'time_period']
        validation_result = validate_request_data(data, required_fields)
        if not validation_result['valid']:
            return format_response(
                success=False,
                message=f"Missing required fields: {', '.join(validation_result['missing_fields'])}",
                status_code=400
            )
        
        player_id = data['player_id']
        time_period_str = data['time_period']
        start_date_str = data.get('start_date')
        end_date_str = data.get('end_date')
        report_type_str = data.get('report_type', 'player_progress')
        include_charts = data.get('include_charts', True)
        analysis_data = data.get('analysis_data')  # New: video analysis data
        video_filename = data.get('video_filename')  # New: uploaded video filename
        opponent_session_id = data.get('opponent_session_id')  # New: opponent analysis for strategic insights
        
        # Validate time period
        try:
            time_period = TimePeriod(time_period_str)
        except ValueError:
            return format_response(
                success=False,
                message=f"Invalid time period: {time_period_str}. Must be one of: {', '.join([tp.value for tp in TimePeriod])}",
                status_code=400
            )
        
        # Validate report type
        try:
            report_type = ReportType(report_type_str)
        except ValueError:
            return format_response(
                success=False,
                message=f"Invalid report type: {report_type_str}. Must be one of: {', '.join([rt.value for rt in ReportType])}",
                status_code=400
            )
        
        # Parse dates for custom time period
        start_date = None
        end_date = None
        
        if time_period == TimePeriod.CUSTOM:
            if not start_date_str:
                return format_response(
                    success=False,
                    message="start_date is required for custom time period",
                    status_code=400
                )
            
            try:
                start_date = datetime.fromisoformat(start_date_str)
                if end_date_str:
                    end_date = datetime.fromisoformat(end_date_str)
                else:
                    end_date = datetime.now()
            except ValueError as e:
                return format_response(
                    success=False,
                    message=f"Invalid date format: {str(e)}. Use YYYY-MM-DD format",
                    status_code=400
                )
        
        logger.info(f"Generating {report_type.value} report for player {player_id}, period: {time_period.value}")
        
        # Generate the report with optional analysis data
        if analysis_data and video_filename:
            logger.info(f"Generating report with video analysis data from {video_filename}")
            if opponent_session_id:
                logger.info(f"Including opponent analysis from session {opponent_session_id}")
            report = report_generator.compile_video_analysis_report(
                player_id=player_id,
                analysis_data=analysis_data,
                video_filename=video_filename,
                time_period=time_period,
                opponent_session_id=opponent_session_id
            )
        else:
            report = report_generator.compile_player_report(
                player_id=player_id,
                time_period=time_period,
                start_date=start_date,
                end_date=end_date
            )
        
        # Format response data
        response_data = {
            'report_id': report.report_id,
            'player_id': report.player_id,
            'report_type': report.report_type.value,
            'time_period': report.time_period,
            'generated_at': report.generated_at.isoformat(),
            'overall_score': report.overall_score,
            'summary': report.summary,
            'recommendations': report.recommendations,
            'progress_metrics': [
                {
                    'metric_name': metric.metric_name,
                    'current_value': metric.current_value,
                    'previous_value': metric.previous_value,
                    'change_percentage': metric.change_percentage,
                    'trend': metric.trend
                }
                for metric in report.progress_metrics
            ],
            'key_insights': [
                {
                    'category': insight.category,
                    'insight': insight.insight,
                    'recommendation': insight.recommendation,
                    'priority': insight.priority,
                    'confidence': insight.confidence
                }
                for insight in report.key_insights
            ]
        }
        
        # Include charts if requested
        if include_charts:
            response_data['charts'] = report.charts
        else:
            response_data['charts_available'] = len(report.charts)
        
        # Add video-specific fields if available
        if hasattr(report, 'video_filename'):
            response_data['video_filename'] = report.video_filename
        if hasattr(report, 'posture_analysis'):
            response_data['posture_analysis'] = report.posture_analysis
        
        # Add metadata
        response_data['metadata'] = {
            'total_progress_metrics': len(report.progress_metrics),
            'total_insights': len(report.key_insights),
            'total_charts': len(report.charts),
            'has_data': report.overall_score > 0,
            'report_size_kb': len(str(response_data)) / 1024,
            'is_video_analysis': hasattr(report, 'video_filename')
        }
        
        logger.info(f"Successfully generated report {report.report_id} for player {player_id}")
        
        return format_response(
            success=True,
            data=response_data,
            message="Coaching report generated successfully"
        )
        
    except ValueError as e:
        logger.error(f"Validation error in report generation: {str(e)}")
        return format_response(
            success=False,
            message=f"Invalid input data: {str(e)}",
            status_code=400
        )
        
    except Exception as e:
        logger.error(f"Error generating coaching report: {str(e)}")
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error during report generation",
            status_code=500
        )


@coaching_bp.route('/reports/<report_id>', methods=['GET'])
def get_coaching_report(report_id: str):
    """
    Retrieve a previously generated coaching report.
    
    Query parameters:
    - include_charts: Whether to include chart data (default: true)
    - format: Response format - 'json' or 'summary' (default: json)
    """
    try:
        include_charts = request.args.get('include_charts', 'true').lower() == 'true'
        response_format = request.args.get('format', 'json').lower()
        
        # Query database for the report
        import sqlite3
        conn = sqlite3.connect(report_generator.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT report_content, generated_at, player_id, report_period
            FROM generated_reports 
            WHERE id = ?
        """, (report_id,))
        
        result = cursor.fetchone()
        conn.close()
        
        if not result:
            return format_response(
                success=False,
                message=f"Report {report_id} not found",
                status_code=404
            )
        
        report_content, generated_at, player_id, report_period = result
        
        try:
            report_data = json.loads(report_content)
        except json.JSONDecodeError:
            return format_response(
                success=False,
                message="Report data is corrupted",
                status_code=500
            )
        
        # Format response based on requested format
        if response_format == 'summary':
            # Return only summary information
            response_data = {
                'report_id': report_id,
                'player_id': player_id,
                'generated_at': generated_at,
                'time_period': report_period,
                'overall_score': report_data.get('overall_score', 0),
                'summary': report_data.get('summary', ''),
                'total_metrics': len(report_data.get('progress_metrics', [])),
                'total_insights': len(report_data.get('key_insights', [])),
                'total_recommendations': len(report_data.get('recommendations', []))
            }
        else:
            # Return full report data
            response_data = report_data
            
            # Remove charts if not requested
            if not include_charts and 'charts' in response_data:
                charts_count = len(response_data['charts'])
                del response_data['charts']
                response_data['charts_available'] = charts_count
        
        return format_response(
            success=True,
            data=response_data,
            message="Report retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving report: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving report",
            status_code=500
        )


@coaching_bp.route('/reports/player/<player_id>', methods=['GET'])
def list_player_reports(player_id: str):
    """
    List all reports for a specific player.
    
    Query parameters:
    - limit: Maximum number of reports to return (default: 10)
    - offset: Number of reports to skip (default: 0)
    - time_period: Filter by time period (optional)
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        offset = request.args.get('offset', 0, type=int)
        time_period_filter = request.args.get('time_period')
        
        # Query database for player reports
        import sqlite3
        conn = sqlite3.connect(report_generator.db_path)
        cursor = conn.cursor()
        
        query = """
            SELECT id, report_period, generated_at, report_content
            FROM generated_reports 
            WHERE player_id = ?
        """
        params = [player_id]
        
        if time_period_filter:
            query += " AND report_period LIKE ?"
            params.append(f"{time_period_filter}%")
        
        query += " ORDER BY generated_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        # Get total count
        count_query = "SELECT COUNT(*) FROM generated_reports WHERE player_id = ?"
        count_params = [player_id]
        if time_period_filter:
            count_query += " AND report_period LIKE ?"
            count_params.append(f"{time_period_filter}%")
        
        cursor.execute(count_query, count_params)
        total_count = cursor.fetchone()[0]
        
        conn.close()
        
        # Format report summaries
        reports = []
        for report_id, report_period, generated_at, report_content in results:
            try:
                content = json.loads(report_content)
                reports.append({
                    'report_id': report_id,
                    'time_period': report_period,
                    'generated_at': generated_at,
                    'overall_score': content.get('overall_score', 0),
                    'summary': content.get('summary', '')[:200] + '...' if len(content.get('summary', '')) > 200 else content.get('summary', ''),
                    'metrics_count': len(content.get('progress_metrics', [])),
                    'insights_count': len(content.get('key_insights', []))
                })
            except json.JSONDecodeError:
                logger.warning(f"Skipping corrupted report {report_id}")
                continue
        
        response_data = {
            'player_id': player_id,
            'reports': reports,
            'pagination': {
                'total_count': total_count,
                'limit': limit,
                'offset': offset,
                'has_more': offset + limit < total_count
            }
        }
        
        return format_response(
            success=True,
            data=response_data,
            message=f"Retrieved {len(reports)} reports for player {player_id}"
        )
        
    except Exception as e:
        logger.error(f"Error listing player reports: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error listing reports",
            status_code=500
        )


@coaching_bp.route('/chat', methods=['POST'])
def chat_with_virtual_coach():
    """
    Chat endpoint for virtual coaching assistant.
    Provides conversational feedback and coaching advice.
    
    Expected payload:
    {
        "session_id": "string",
        "player_id": "string",
        "message": "string",
        "context": {
            "posture_analysis": {...} (optional),
            "error_patterns": [...] (optional),
            "skill_level": "beginner|intermediate|advanced" (optional)
        } (optional)
    }
    
    Requirements: 3.1, 3.2, 3.3
    """
    try:
        # Validate request data
        data = request.get_json()
        
        # Debug logging to see what the frontend is sending
        logger.info(f"Chat endpoint received data: {data}")
        logger.info(f"Request content type: {request.content_type}")
        logger.info(f"Request method: {request.method}")
        
        if not data:
            logger.warning("No JSON data provided to chat endpoint")
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        # Validate required fields - make player_id optional with fallback
        required_fields = ['session_id', 'message']
        validation_result = validate_request_data(data, required_fields)
        if not validation_result['valid']:
            return format_response(
                success=False,
                message=f"Missing required fields: {', '.join(validation_result['missing_fields'])}",
                status_code=400
            )
        
        session_id = data['session_id']
        player_id = data.get('player_id', f"player_{session_id}")  # Generate player_id if not provided
        user_message = data['message'].strip()
        context_data = data.get('context', {})
        
        logger.info(f"Using player_id: {player_id} for session: {session_id}")
        
        if not user_message:
            return format_response(
                success=False,
                message="Message cannot be empty",
                status_code=400
            )
        
        logger.info(f"Processing chat message for session {session_id}, player {player_id}")
        
        # Get or create conversation session
        conversation_session = conversation_manager.get_session(session_id)
        if not conversation_session:
            # Create new session with initial context
            initial_context = {
                'skill_level': context_data.get('skill_level', 'intermediate'),
                'created_from_chat': True
            }
            if 'posture_analysis' in context_data:
                initial_context['latest_posture_analysis'] = context_data['posture_analysis']
            if 'error_patterns' in context_data:
                initial_context['latest_error_patterns'] = context_data['error_patterns']
            
            conversation_session = conversation_manager.create_session(
                session_id=session_id,
                player_id=player_id,
                initial_context=initial_context
            )
            logger.info(f"Created new conversation session {session_id}")
        
        # Update context if provided
        if context_data:
            context_updates = {}
            if 'posture_analysis' in context_data:
                context_updates['latest_posture_analysis'] = context_data['posture_analysis']
            if 'error_patterns' in context_data:
                context_updates['latest_error_patterns'] = context_data['error_patterns']
            if 'skill_level' in context_data:
                context_updates['skill_level'] = context_data['skill_level']
            
            if context_updates:
                conversation_manager.update_context(session_id, context_updates)
        
        # Add user message to conversation history
        conversation_manager.add_message(
            session_id=session_id,
            role='user',
            content=user_message,
            metadata={'timestamp': datetime.utcnow().isoformat()}
        )
        
        # Build coaching context for virtual coach
        session_context = conversation_manager.get_context(session_id)
        coaching_context = CoachingContext(
            player_id=player_id,
            session_id=session_id,
            posture_analysis=session_context.get('latest_posture_analysis'),
            error_patterns=session_context.get('latest_error_patterns'),
            conversation_history=[
                {'role': msg.role, 'content': msg.content}
                for msg in conversation_manager.get_conversation_history(session_id, limit=10)
            ],
            player_skill_level=session_context.get('skill_level', 'intermediate')
        )
        
        # Determine response type based on message content and context
        response_text = ""
        response_type = "general"
        
        # Check if this is a technique question
        technique_keywords = [
            'how', 'what', 'why', 'when', 'where', 'grip', 'serve', 'forehand', 'backhand',
            'stance', 'position', 'technique', 'improve', 'better', 'practice', 'drill'
        ]
        
        if any(keyword in user_message.lower() for keyword in technique_keywords):
            # Handle as technique question
            response_text = virtual_coach.answer_technique_question(user_message, coaching_context)
            response_type = "technique_advice"
        elif coaching_context.posture_analysis:
            # Generate session feedback if posture analysis is available
            response_text = virtual_coach.generate_session_feedback(
                coaching_context.posture_analysis, coaching_context
            )
            response_type = "session_feedback"
        else:
            # Check if we have player history for personalized advice
            conversation_history = conversation_manager.get_conversation_history(session_id)
            if len(conversation_history) > 2:  # Has some conversation history
                # Extract any posture analysis from conversation context
                player_history = []
                if 'latest_posture_analysis' in session_context:
                    player_history.append(session_context['latest_posture_analysis'])
                
                response_text = virtual_coach.create_personalized_advice(player_history, coaching_context)
                response_type = "personalized_advice"
            else:
                # General technique question handling
                response_text = virtual_coach.answer_technique_question(user_message, coaching_context)
                response_type = "general_advice"
        
        # Add assistant response to conversation history
        conversation_manager.add_message(
            session_id=session_id,
            role='assistant',
            content=response_text,
            metadata={
                'response_type': response_type,
                'timestamp': datetime.utcnow().isoformat()
            }
        )
        
        # Get conversation summary for response
        conversation_summary = conversation_manager.get_session_summary(session_id)
        
        # Format response
        response_data = {
            'session_id': session_id,
            'player_id': player_id,
            'response': response_text,
            'response_type': response_type,
            'conversation_summary': {
                'total_messages': conversation_summary.get('total_messages', 0),
                'session_duration': conversation_summary.get('last_activity', ''),
                'context_available': bool(coaching_context.posture_analysis)
            },
            'suggestions': _generate_follow_up_suggestions(user_message, response_type, coaching_context),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        logger.info(f"Generated {response_type} response for session {session_id}")
        
        return format_response(
            success=True,
            data=response_data,
            message="Chat response generated successfully"
        )
        
    except ValueError as e:
        logger.error(f"Validation error in chat endpoint: {str(e)}")
        return format_response(
            success=False,
            message=f"Invalid input data: {str(e)}",
            status_code=400
        )
        
    except Exception as e:
        logger.error(f"Error in chat endpoint: {str(e)}")
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error during chat processing",
            status_code=500
        )


@coaching_bp.route('/insights', methods=['GET'])
def get_coaching_insights():
    """
    Get coaching insights for a player or session.
    
    Query parameters:
    - player_id: Player identifier (optional)
    - session_id: Session identifier (optional)
    - limit: Maximum number of insights to return (default: 10)
    """
    try:
        player_id = request.args.get('player_id')
        session_id = request.args.get('session_id')
        limit = request.args.get('limit', 10, type=int)
        
        insights = []
        
        if not player_id and not session_id:
            # If no specific player or session requested, return general insights
            # Get recent sessions from database for general insights
            try:
                recent_sessions = coaching_db.get_recent_sessions(limit=limit)
                for session in recent_sessions:
                    session_insights = coaching_db.get_coaching_insights(session['session_id'])
                    insights.extend(session_insights)
            except Exception as e:
                logger.warning(f"Could not get recent sessions: {e}")
                # Return empty insights if no data available
                pass
        
        if session_id:
            # Get insights for specific session
            session_insights = coaching_db.get_coaching_insights(session_id)
            insights.extend(session_insights)
        elif player_id:
            # Get recent insights for player
            player_sessions = coaching_db.get_player_sessions(player_id, limit=limit)
            for session in player_sessions:
                session_insights = coaching_db.get_coaching_insights(session['session_id'])
                insights.extend(session_insights)
        
        # Limit results
        insights = insights[:limit]
        
        response_data = {
            'insights': insights,
            'total_count': len(insights),
            'player_id': player_id,
            'session_id': session_id,
            'retrieved_at': datetime.utcnow().isoformat()
        }
        
        return format_response(
            success=True,
            data=response_data,
            message="Coaching insights retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving coaching insights: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving insights",
            status_code=500
        )


@coaching_bp.route('/progress', methods=['GET'])
def get_player_progress():
    """
    Get player progress data and trends.
    
    Query parameters:
    - player_id: Player identifier (required)
    - time_period: Time period for progress analysis (default: last_month)
    - metrics: Comma-separated list of metrics to include (optional)
    """
    try:
        player_id = request.args.get('player_id')
        if not player_id:
            # If no player_id provided, try to get a default player or return general progress
            try:
                recent_players = coaching_db.get_recent_players(limit=1)
                if recent_players:
                    player_id = recent_players[0]['player_id']
                    logger.info(f"Using default player_id: {player_id}")
                else:
                    return format_response(
                        success=True,
                        data={
                            'message': 'No player data available',
                            'progress_metrics': [],
                            'trends': {},
                            'total_sessions': 0
                        },
                        message="No player progress data available"
                    )
            except Exception as e:
                logger.warning(f"Could not get default player: {e}")
                return format_response(
                    success=True,
                    data={
                        'message': 'No player data available',
                        'progress_metrics': [],
                        'trends': {},
                        'total_sessions': 0
                    },
                    message="No player progress data available"
                )
        
        time_period = request.args.get('time_period', 'last_month')
        metrics_param = request.args.get('metrics', '')
        requested_metrics = [m.strip() for m in metrics_param.split(',') if m.strip()] if metrics_param else []
        
        # Get player sessions for progress analysis
        days_back = {
            'last_week': 7,
            'last_month': 30,
            'last_3_months': 90,
            'all_time': 365
        }.get(time_period, 30)
        
        sessions = coaching_db.get_player_sessions(player_id, limit=50, days_back=days_back)
        
        if not sessions:
            return format_response(
                success=True,
                data={
                    'player_id': player_id,
                    'progress_metrics': [],
                    'trends': {},
                    'message': 'No session data available for progress analysis'
                },
                message="No progress data available"
            )
        
        # Calculate progress metrics
        progress_metrics = calculate_progress_metrics(sessions, requested_metrics)
        trends = calculate_progress_trends(sessions)
        
        response_data = {
            'player_id': player_id,
            'time_period': time_period,
            'total_sessions': len(sessions),
            'progress_metrics': progress_metrics,
            'trends': trends,
            'last_session_date': sessions[0]['session_date'] if sessions else None,
            'analysis_period': f"{days_back} days",
            'retrieved_at': datetime.utcnow().isoformat()
        }
        
        return format_response(
            success=True,
            data=response_data,
            message="Player progress retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving player progress: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving progress",
            status_code=500
        )


@coaching_bp.route('/recommendations', methods=['GET', 'POST'])
def get_recommendations():
    """
    Get personalized drill recommendations.
    
    For GET requests:
    Query parameters:
    - player_id: Player identifier (optional, defaults to 'anonymous')
    - session_id: Session identifier (optional)
    - limit: Maximum number of recommendations (default: 5)
    
    For POST requests:
    Expected payload (all fields optional):
    {
        "player_id": "string" (optional, defaults to 'anonymous'),
        "session_id": "string" (optional),
        "analysis_data": {...} (optional),
        "error_patterns": [...] (optional),
        "skill_level": "beginner|intermediate|advanced" (optional),
        "difficulty_preference": "beginner|intermediate|advanced" (optional)
    }
    """
    try:
        logger.info(f"Recommendations endpoint called with method: {request.method}")
        
        if request.method == 'GET':
            # Handle GET request
            player_id = request.args.get('player_id', 'anonymous')
            session_id = request.args.get('session_id')
            limit = request.args.get('limit', 5, type=int)
            analysis_result = {}
            error_patterns = None
            difficulty_preference = 'intermediate'
            
            logger.info(f"GET request - player_id: {player_id}, session_id: {session_id}")
            
            # Get recent session data for recommendations
            if session_id:
                try:
                    session_data = coaching_db.get_session_data(session_id)
                    if session_data:
                        analysis_result = session_data.get('analysis_results', {})
                        logger.info(f"Retrieved session data for {session_id}")
                except Exception as e:
                    logger.warning(f"Could not retrieve session data: {e}")
                    analysis_result = {}
            else:
                # Get most recent session for player if not anonymous
                if player_id != 'anonymous':
                    try:
                        recent_sessions = coaching_db.get_player_sessions(player_id, limit=1)
                        if recent_sessions:
                            session_data = coaching_db.get_session_data(recent_sessions[0]['session_id'])
                            analysis_result = session_data.get('analysis_results', {}) if session_data else {}
                            logger.info(f"Retrieved recent session data for player {player_id}")
                    except Exception as e:
                        logger.warning(f"Could not retrieve recent session data: {e}")
                        analysis_result = {}
            
        else:
            # Handle POST request
            try:
                data = request.get_json() or {}
                logger.info(f"POST /recommendations received data: {data}")
                logger.info(f"Request content type: {request.content_type}")
            except Exception as e:
                logger.warning(f"Could not parse JSON data: {e}, using empty dict")
                data = {}
            
            # Make all fields optional with sensible defaults
            player_id = data.get('player_id', 'anonymous')
            session_id = data.get('session_id')
            analysis_result = data.get('analysis_data', {})
            limit = data.get('limit', 5)
            error_patterns = data.get('error_patterns')
            difficulty_preference = data.get('difficulty_preference', 'intermediate')
            
            logger.info(f"POST request - player_id: {player_id}, session_id: {session_id}")
            logger.info(f"POST request data keys: {list(data.keys())}")
            
            # If session_id is provided but no analysis_data, try to get session data
            if session_id and not analysis_result:
                try:
                    session_data = coaching_db.get_session_data(session_id)
                    if session_data:
                        analysis_result = session_data.get('analysis_results', {})
                        logger.info(f"Retrieved analysis data for session {session_id}")
                        logger.info(f"Analysis result keys: {list(analysis_result.keys()) if analysis_result else 'None'}")
                    else:
                        logger.warning(f"No session data found for session_id: {session_id}")
                except Exception as e:
                    logger.warning(f"Could not retrieve session data: {e}")
            
            # If still no analysis result, check if we can find any recent analysis for this player
            if not analysis_result and player_id != 'anonymous':
                try:
                    recent_sessions = coaching_db.get_player_sessions(player_id, limit=1)
                    if recent_sessions:
                        recent_session_id = recent_sessions[0]['session_id']
                        session_data = coaching_db.get_session_data(recent_session_id)
                        if session_data:
                            analysis_result = session_data.get('analysis_results', {})
                            logger.info(f"Using recent session {recent_session_id} for recommendations")
                except Exception as e:
                    logger.warning(f"Could not retrieve recent session data: {e}")
            
            logger.info(f"Generating recommendations for player {player_id}, session {session_id}")
            logger.info(f"Has analysis result: {bool(analysis_result)}")
        
        # Generate recommendations
        logger.info(f"Analysis result available: {bool(analysis_result)}")
        logger.info(f"Error patterns available: {bool(error_patterns)}")
        
        if analysis_result or error_patterns:
            if analysis_result:
                logger.info("Using analysis_result for personalized recommendations")
                
                # Check if analysis_result already contains drill_recommendations
                if 'drill_recommendations' in analysis_result and analysis_result['drill_recommendations']:
                    logger.info("Found existing drill_recommendations in analysis_result")
                    drill_recs = analysis_result['drill_recommendations']
                    
                    # Convert to standard format
                    recommendations = []
                    for rec_dict in drill_recs:
                        recommendation = {
                            'type': 'drill',
                            'title': rec_dict.get('drill_name', 'Practice Drill'),
                            'description': rec_dict.get('description', 'Recommended practice drill'),
                            'difficulty': rec_dict.get('difficulty_level', 'intermediate'),
                            'priority': rec_dict.get('priority', 2),
                            'duration': coaching_service.estimate_drill_duration(rec_dict.get('drill_name', '')),
                            'equipment': coaching_service.get_equipment_requirements(rec_dict.get('drill_name', '')),
                            'progression_tips': coaching_service.get_progression_tips(rec_dict.get('drill_name', ''))
                        }
                        recommendations.append(recommendation)
                    
                    logger.info(f"Converted {len(recommendations)} drill recommendations from analysis")
                else:
                    # Check if this is a simple prediction/confidence format from the frontend
                    if 'prediction' in analysis_result and 'confidence' in analysis_result:
                        logger.info("Detected simple prediction/confidence format from frontend")
                        
                        # Extract prediction and confidence
                        prediction_text = analysis_result.get('prediction', '')
                        confidence_str = analysis_result.get('confidence', '0.5')
                        
                        try:
                            confidence = float(confidence_str)
                        except (ValueError, TypeError):
                            confidence = 0.5
                        
                        # Generate recommendations based on prediction and confidence
                        if 'Correct' in prediction_text and confidence > 0.7:
                            # Good posture - provide maintenance and advanced drills
                            recommendations = [
                                {
                                    'type': 'drill',
                                    'title': 'Consistency Training',
                                    'description': 'Maintain your excellent form with consistency drills',
                                    'difficulty': 'intermediate',
                                    'priority': 1,
                                    'duration': '20-25 minutes',
                                    'equipment': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
                                    'progression_tips': [
                                        'Focus on maintaining current form quality',
                                        'Gradually increase rally length',
                                        'Add movement patterns while keeping form'
                                    ]
                                },
                                {
                                    'type': 'drill',
                                    'title': 'Advanced Technique Refinement',
                                    'description': 'Fine-tune your technique for competitive play',
                                    'difficulty': 'advanced',
                                    'priority': 2,
                                    'duration': '15-20 minutes',
                                    'equipment': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
                                    'progression_tips': [
                                        'Focus on subtle technique improvements',
                                        'Practice under pressure situations',
                                        'Work on timing and rhythm variations'
                                    ]
                                }
                            ]
                        elif 'Correct' in prediction_text and confidence <= 0.7:
                            # Correct but low confidence - need consistency work
                            recommendations = [
                                {
                                    'type': 'drill',
                                    'title': 'Form Stabilization',
                                    'description': 'Build consistency in your correct posture',
                                    'difficulty': 'intermediate',
                                    'priority': 1,
                                    'duration': '15-20 minutes',
                                    'equipment': ['Table tennis racket', 'Mirror (optional)'],
                                    'progression_tips': [
                                        'Practice slow, controlled movements',
                                        'Focus on muscle memory development',
                                        'Gradually increase speed while maintaining form'
                                    ]
                                },
                                {
                                    'type': 'drill',
                                    'title': 'Repetition Training',
                                    'description': 'Increase confidence through repetitive practice',
                                    'difficulty': 'beginner',
                                    'priority': 2,
                                    'duration': '20-25 minutes',
                                    'equipment': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
                                    'progression_tips': [
                                        'Start with 10 consecutive correct strokes',
                                        'Gradually increase to 25+ consecutive strokes',
                                        'Focus on consistency over speed'
                                    ]
                                }
                            ]
                        else:
                            # Incorrect posture - need fundamental work
                            recommendations = [
                                {
                                    'type': 'drill',
                                    'title': 'Basic Posture Correction',
                                    'description': 'Focus on fundamental posture improvements',
                                    'difficulty': 'beginner',
                                    'priority': 1,
                                    'duration': '15-20 minutes',
                                    'equipment': ['Table tennis racket', 'Mirror'],
                                    'progression_tips': [
                                        'Practice basic stance in front of mirror',
                                        'Focus on one aspect at a time',
                                        'Hold correct position for 30 seconds'
                                    ]
                                },
                                {
                                    'type': 'drill',
                                    'title': 'Slow Motion Practice',
                                    'description': 'Practice strokes in slow motion to build correct form',
                                    'difficulty': 'beginner',
                                    'priority': 1,
                                    'duration': '10-15 minutes',
                                    'equipment': ['Table tennis racket'],
                                    'progression_tips': [
                                        'Start at 25% normal speed',
                                        'Focus on perfect form over speed',
                                        'Gradually increase speed only when form is perfect'
                                    ]
                                },
                                {
                                    'type': 'drill',
                                    'title': 'Wall Rally Practice',
                                    'description': 'Build consistent form through wall practice',
                                    'difficulty': 'beginner',
                                    'priority': 2,
                                    'duration': '15-20 minutes',
                                    'equipment': ['Wall', 'Table tennis ball', 'Table tennis racket'],
                                    'progression_tips': [
                                        'Start close to wall with gentle taps',
                                        'Focus on maintaining correct posture',
                                        'Gradually increase intensity'
                                    ]
                                }
                            ]
                        
                        logger.info(f"Generated {len(recommendations)} recommendations based on prediction: {prediction_text}, confidence: {confidence}")
                    else:
                        # Use coaching service to generate recommendations
                        recommendations = coaching_service.get_personalized_recommendations(analysis_result)
                        logger.info(f"Generated {len(recommendations)} recommendations from coaching service")
            else:
                # Use error patterns to generate drill recommendations
                try:
                    # Convert error patterns from dict to objects if needed
                    if error_patterns and isinstance(error_patterns[0], dict):
                        from posture_analysis_processor import ErrorPattern, ErrorType
                        pattern_objects = []
                        for pattern_dict in error_patterns:
                            try:
                                pattern = ErrorPattern(
                                    pattern_type=ErrorType(pattern_dict['pattern_type']),
                                    frequency=pattern_dict['frequency'],
                                    severity=pattern_dict['severity'],
                                    affected_frames=pattern_dict['affected_frames'],
                                    description=pattern_dict['description']
                                )
                                pattern_objects.append(pattern)
                            except (KeyError, ValueError) as e:
                                logger.warning(f"Skipping invalid error pattern: {e}")
                                continue
                        error_patterns = pattern_objects
                    
                    # Generate drill recommendations using posture processor
                    drill_recommendations = posture_processor.generate_drill_recommendations(error_patterns or [])
                    
                    # Convert to coaching service format
                    recommendations = []
                    for rec in drill_recommendations:
                        recommendation = {
                            'type': 'drill',
                            'title': rec.drill_name,
                            'description': rec.description,
                            'difficulty': rec.difficulty_level.value,
                            'priority': rec.priority,
                            'duration': coaching_service.estimate_drill_duration(rec.drill_name),
                            'equipment': coaching_service.get_equipment_requirements(rec.drill_name),
                            'progression_tips': coaching_service.get_progression_tips(rec.drill_name)
                        }
                        recommendations.append(recommendation)
                        
                except Exception as e:
                    logger.error(f"Error processing error patterns: {e}")
                    recommendations = coaching_service.get_general_recommendations(player_id)
        else:
            # Generate general recommendations based on player history
            logger.info("No analysis result or error patterns, generating general recommendations")
            recommendations = coaching_service.get_general_recommendations(player_id)
        
        # Ensure we always have some recommendations
        if not recommendations:
            logger.warning("No recommendations generated, providing fallback recommendations")
            recommendations = [
                {
                    'type': 'drill',
                    'title': 'Basic Stance Practice',
                    'description': 'Practice maintaining proper ready position and stance',
                    'difficulty': 'beginner',
                    'priority': 1,
                    'duration': '10-15 minutes',
                    'equipment': ['Table tennis racket'],
                    'progression_tips': [
                        'Start with static stance, hold for 30 seconds',
                        'Add gentle weight shifting',
                        'Practice stance while shadow playing'
                    ]
                },
                {
                    'type': 'drill',
                    'title': 'Mirror Practice',
                    'description': 'Practice strokes in front of a mirror to check form',
                    'difficulty': 'beginner',
                    'priority': 2,
                    'duration': '15-20 minutes',
                    'equipment': ['Mirror', 'Table tennis racket'],
                    'progression_tips': [
                        'Start with slow, controlled movements',
                        'Focus on one stroke type at a time',
                        'Gradually increase speed while maintaining form'
                    ]
                }
            ]
        
        # Apply difficulty preference filter if specified
        if difficulty_preference and difficulty_preference != 'intermediate':
            try:
                # Prioritize recommendations matching the preferred difficulty
                matching_recs = [r for r in recommendations if r.get('difficulty', 'intermediate') == difficulty_preference]
                other_recs = [r for r in recommendations if r.get('difficulty', 'intermediate') != difficulty_preference]
                recommendations = matching_recs + other_recs
                logger.info(f"Applied difficulty filter: {difficulty_preference}")
            except Exception as e:
                logger.warning(f"Error applying difficulty filter: {e}")
        
        # Limit recommendations
        recommendations = recommendations[:limit] if recommendations else []
        
        # Generate coaching notes
        coaching_notes = []
        try:
            coaching_notes = coaching_service.generate_personalized_notes(
                recommendations=recommendations,
                player_id=player_id,
                error_patterns=error_patterns or []
            )
        except Exception as e:
            logger.warning(f"Error generating coaching notes: {e}")
        
        response_data = {
            'player_id': player_id,
            'session_id': session_id,
            'recommendations': recommendations,
            'coaching_notes': coaching_notes,
            'total_count': len(recommendations),
            'has_analysis_data': bool(analysis_result),
            'difficulty_preference': difficulty_preference,
            'generated_at': datetime.utcnow().isoformat()
        }
        
        return format_response(
            success=True,
            data=response_data,
            message="Recommendations retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving recommendations: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving recommendations",
            status_code=500
        )


@coaching_bp.route('/chat/sessions/<session_id>', methods=['GET'])
def get_chat_session(session_id: str):
    """
    Get chat session information and history.
    
    Query parameters:
    - limit: Maximum number of messages to return (default: 20)
    - include_context: Whether to include session context (default: false)
    """
    try:
        limit = request.args.get('limit', 20, type=int)
        include_context = request.args.get('include_context', 'false').lower() == 'true'
        
        # Get session summary
        session_summary = conversation_manager.get_session_summary(session_id)
        if not session_summary:
            return format_response(
                success=False,
                message=f"Chat session {session_id} not found",
                status_code=404
            )
        
        # Get conversation history
        messages = conversation_manager.get_conversation_history(session_id, limit=limit)
        formatted_messages = [
            {
                'role': msg.role,
                'content': msg.content,
                'timestamp': msg.timestamp.isoformat(),
                'metadata': msg.metadata
            }
            for msg in messages
        ]
        
        response_data = {
            'session_summary': session_summary,
            'messages': formatted_messages,
            'message_count': len(formatted_messages)
        }
        
        if include_context:
            response_data['context'] = conversation_manager.get_context(session_id)
        
        return format_response(
            success=True,
            data=response_data,
            message="Chat session retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving chat session: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving chat session",
            status_code=500
        )


@coaching_bp.route('/chat/sessions/<session_id>', methods=['DELETE'])
def end_chat_session(session_id: str):
    """End a chat session."""
    try:
        success = conversation_manager.end_session(session_id)
        
        if success:
            return format_response(
                success=True,
                message=f"Chat session {session_id} ended successfully"
            )
        else:
            return format_response(
                success=False,
                message=f"Chat session {session_id} not found",
                status_code=404
            )
        
    except Exception as e:
        logger.error(f"Error ending chat session: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error ending chat session",
            status_code=500
        )


def _generate_follow_up_suggestions(user_message: str, response_type: str, context: CoachingContext) -> List[str]:
    """Generate follow-up suggestions based on the conversation context."""
    suggestions = []
    
    message_lower = user_message.lower()
    
    if response_type == "technique_advice":
        if 'grip' in message_lower:
            suggestions.extend([
                "Can you show me different grip styles?",
                "How do I know if my grip is correct?",
                "What are common grip mistakes?"
            ])
        elif 'serve' in message_lower:
            suggestions.extend([
                "What are different types of serves?",
                "How can I improve my serve accuracy?",
                "What's the proper serve technique?"
            ])
        elif any(word in message_lower for word in ['forehand', 'backhand']):
            suggestions.extend([
                "How do I add more power to my strokes?",
                "What's the proper follow-through?",
                "How can I improve my stroke consistency?"
            ])
        else:
            suggestions.extend([
                "What should I practice next?",
                "How often should I train?",
                "Can you recommend some drills?"
            ])
    
    elif response_type == "session_feedback":
        suggestions.extend([
            "What specific drills can help me improve?",
            "How can I maintain better consistency?",
            "What should I focus on in my next practice?"
        ])
    
    elif response_type == "personalized_advice":
        suggestions.extend([
            "How can I track my progress?",
            "What are my biggest weaknesses?",
            "Can you suggest a training schedule?"
        ])
    
    else:  # general_advice
        suggestions.extend([
            "How do I improve my overall game?",
            "What are the fundamentals I should master?",
            "Can you analyze my technique?"
        ])
    
    # Add context-specific suggestions
    if context.posture_analysis:
        suggestions.append("Can you explain my posture analysis results?")
    
    if context.error_patterns:
        suggestions.append("How do I fix my most common errors?")
    
    # Limit to 3-4 suggestions
    return suggestions[:4]


@coaching_bp.errorhandler(404)
def coaching_not_found(error):
    """Handle 404 errors for coaching endpoints."""
    return format_response(
        success=False,
        message="Coaching endpoint not found",
        status_code=404
    )


@coaching_bp.errorhandler(405)
def method_not_allowed(error):
    """Handle method not allowed errors."""
    return format_response(
        success=False,
        message="Method not allowed for this endpoint",
        status_code=405
    )


# Duplicate route removed - functionality consolidated into the main recommendations endpoint above


@coaching_bp.route('/opponent-analysis', methods=['POST'])
def analyze_opponent():
    """
    Analyze opponent videos and generate strategic recommendations.
    
    Expected payload:
    {
        "opponent_name": "string",
        "video_path": "string",
        "imu_data_path": "string" (optional),
        "player_session_id": "string" (optional, for comparison),
        "generate_strategy": boolean (optional, default: true)
    }
    
    Requirements: 2.1, 2.2, 2.3
    """
    try:
        logger.info("Received opponent analysis request")
        logger.info(f"Request content type: {request.content_type}")
        logger.info(f"Request files: {list(request.files.keys())}")
        logger.info(f"Request form: {dict(request.form)}")
        
        # Handle both JSON and form data with file uploads
        if request.content_type and 'application/json' in request.content_type:
            # Handle JSON request
            data = request.get_json()
            if not data:
                return format_response(
                    success=False,
                    message="No JSON data provided",
                    status_code=400
                )
            
            opponent_name = data.get('opponent_name')
            video_path = data.get('video_path')
            player_id = data.get('player_id', 'anonymous')
            
        else:
            # Handle form data with file upload
            if 'video' not in request.files:
                return format_response(
                    success=False,
                    message="Video file is required for opponent analysis",
                    status_code=400
                )
            
            opponent_name = request.form.get('opponent_name', 'Unknown Opponent')
            player_id = request.form.get('player_id', 'anonymous')
            
            # Save uploaded video file
            video_file = request.files['video']
            if video_file.filename == '':
                return format_response(
                    success=False,
                    message="No video file selected",
                    status_code=400
                )
            
            import uuid
            import os
            video_filename = f"opponent_{uuid.uuid4().hex}.mp4"
            video_path = os.path.join('uploads', video_filename)
            video_file.save(video_path)
        
        if not opponent_name:
            return format_response(
                success=False,
                message="opponent_name is required",
                status_code=400
            )
        
        opponent_name = data['opponent_name']
        video_path = data['video_path']
        imu_data_path = data.get('imu_data_path')
        player_session_id = data.get('player_session_id')
        generate_strategy = data.get('generate_strategy', True)
        
        logger.info(f"Analyzing opponent: {opponent_name}")
        
        # Analyze opponent video
        opponent_analysis = opponent_analyzer.analyze_opponent_video(
            video_path=video_path,
            imu_data_path=imu_data_path,
            opponent_name=opponent_name
        )
        
        # Check if analysis was successful
        if opponent_analysis.total_frames == 0:
            return format_response(
                success=False,
                message="Failed to analyze opponent video - no valid frames processed",
                status_code=400
            )
        
        # Enhanced response with detailed analysis
        chars = opponent_analysis.playing_characteristics
        response_data = {
            'opponent_analysis': {
                'opponent_name': opponent_analysis.opponent_name,
                'posture_accuracy': opponent_analysis.posture_accuracy,
                'total_frames_analyzed': opponent_analysis.total_frames,
                'analysis_timestamp': opponent_analysis.analysis_timestamp.isoformat(),
                'video_file': opponent_analysis.video_file,
                
                # Detailed error analysis with actionable insights
                'common_errors': [
                    {
                        'pattern_type': str(error.pattern_type).replace('ErrorType.', '').replace('_', ' ').title(),
                        'frequency': error.frequency,
                        'severity': error.severity,
                        'severity_level': 'CRITICAL' if error.severity > 0.7 else 'MODERATE' if error.severity > 0.4 else 'MINOR',
                        'description': getattr(error, 'description', f"Detected {error.pattern_type}"),
                        'exploitation_tip': _get_error_exploitation_tip(error)
                    }
                    for error in opponent_analysis.common_errors
                ],
                
                # Enhanced playing characteristics with interpretations
                'playing_characteristics': {
                    'raw_data': chars,
                    'interpretations': {
                        'consistency_rating': _interpret_consistency(chars.get('consistency', 0.5)),
                        'pressure_resistance': _interpret_pressure_resistance(chars.get('pressure_resistance', 0.6)),
                        'fatigue_vulnerability': _interpret_fatigue_factor(chars.get('fatigue_factor', 0.7)),
                        'technique_stability': _interpret_posture_stability(chars.get('posture_stability', 0.5)),
                        'shot_quality_profile': _interpret_shot_quality(chars),
                        'performance_trends': _interpret_performance_trends(chars)
                    }
                },
                
                # Performance summary with specific insights
                'performance_summary': {
                    'overall_rating': _calculate_overall_rating(opponent_analysis),
                    'key_strengths': _identify_opponent_strengths(chars),
                    'critical_weaknesses': _identify_critical_weaknesses(opponent_analysis),
                    'exploitable_patterns': _identify_exploitable_patterns(opponent_analysis),
                    'match_difficulty': _assess_match_difficulty(opponent_analysis)
                }
            }
        }
        
        # Generate strategic recommendations if requested
        if generate_strategy:
            if player_session_id:
                # Compare with player data if available
                try:
                    # This would typically retrieve player analysis from database
                    # For now, we'll create a sample player analysis
                    from posture_analysis_processor import PostureAnalysis
                    from datetime import datetime
                    
                    sample_player_analysis = PostureAnalysis(
                        session_id=player_session_id,
                        timestamp=datetime.now(),
                        model_prediction=0.75,  # Sample player accuracy
                        confidence_score=0.85,
                        frame_sequence=None
                    )
                    
                    # Generate comparison
                    comparison = opponent_analyzer.compare_playing_styles(
                        player_analysis=sample_player_analysis,
                        opponent_analysis=opponent_analysis
                    )
                    
                    # Generate detailed strategy tips
                    strategy_tips = opponent_analyzer.generate_strategy_recommendations(comparison)
                    
                    response_data['strategic_analysis'] = {
                        'player_strengths': comparison.player_strengths,
                        'opponent_weaknesses': comparison.opponent_weaknesses,
                        'tactical_advantages': comparison.tactical_advantages,
                        'recommended_strategies': comparison.recommended_strategies,
                        'detailed_tips': [
                            {
                                'category': tip.category,
                                'tip': tip.tip,
                                'priority': tip.priority,
                                'explanation': tip.explanation
                            }
                            for tip in strategy_tips
                        ]
                    }
                    
                except Exception as e:
                    logger.warning(f"Could not generate player comparison: {str(e)}")
                    # Continue without comparison
            
            # Generate general strategic recommendations based on opponent analysis alone
            if 'strategic_analysis' not in response_data:
                general_strategies = opponent_analyzer._generate_strategic_recommendations(opponent_analysis)
                response_data['strategic_analysis'] = {
                    'general_strategies': general_strategies,
                    'opponent_weaknesses': [
                        f"Posture accuracy: {opponent_analysis.posture_accuracy:.2f}",
                        f"Common errors: {len(opponent_analysis.common_errors)} patterns detected"
                    ]
                }
        
        # Add coaching insights
        response_data['coaching_insights'] = {
            'key_observations': coaching_service.generate_opponent_insights(opponent_analysis),
            'preparation_tips': coaching_service.generate_preparation_tips(opponent_analysis),
            'match_strategy_summary': coaching_service.summarize_match_strategy(
                response_data.get('strategic_analysis', {})
            )
        }
        
        logger.info(f"Successfully analyzed opponent {opponent_name}")
        
        return format_response(
            success=True,
            data=response_data,
            message=f"Opponent analysis completed for {opponent_name}"
        )
        
    except FileNotFoundError as e:
        logger.error(f"Video file not found: {str(e)}")
        return format_response(
            success=False,
            message=f"Video file not found: {str(e)}",
            status_code=404
        )
        
    except ValueError as e:
        logger.error(f"Validation error in opponent analysis: {str(e)}")
        return format_response(
            success=False,
            message=f"Invalid input data: {str(e)}",
            status_code=400
        )
        
    except Exception as e:
        logger.error(f"Error in opponent analysis: {str(e)}")
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error during opponent analysis",
            status_code=500
        )


@coaching_bp.errorhandler(500)
def coaching_internal_error(error):
    """Handle internal server errors for coaching endpoints."""
    logger.error(f"Internal error in coaching blueprint: {str(error)}")
    return format_response(
        success=False,
        message="Internal server error in coaching service",
        status_code=500
    )

@coaching_bp.route('/data/sessions/<player_id>', methods=['GET'])
def get_player_session_history(player_id: str):
    """
    Get session history for a player from the database.
    
    Query parameters:
    - limit: Maximum number of sessions to return (default: 10)
    - days_back: Number of days to look back (default: 30)
    """
    try:
        limit = request.args.get('limit', 10, type=int)
        days_back = request.args.get('days_back', 30, type=int)
        
        sessions = coaching_db.get_player_sessions(player_id, limit, days_back)
        player_info = coaching_db.get_player_info(player_id)
        
        return format_response(
            success=True,
            data={
                'player_info': player_info,
                'sessions': sessions,
                'total_sessions': len(sessions),
                'query_params': {
                    'limit': limit,
                    'days_back': days_back
                }
            },
            message=f"Retrieved {len(sessions)} sessions for player {player_id}"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving player session history: {e}")
        return format_response(
            success=False,
            message="Internal server error retrieving session history",
            status_code=500
        )

@coaching_bp.route('/data/insights/<session_id>', methods=['GET'])
def get_session_insights(session_id: str):
    """Get coaching insights for a specific session from the database."""
    try:
        session_data = coaching_db.get_session_data(session_id)
        if not session_data:
            return format_response(
                success=False,
                message=f"Session {session_id} not found",
                status_code=404
            )
        
        insights = coaching_db.get_coaching_insights(session_id)
        
        return format_response(
            success=True,
            data={
                'session_data': session_data,
                'coaching_insights': insights,
                'total_insights': len(insights)
            },
            message="Session insights retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving session insights: {e}")
        return format_response(
            success=False,
            message="Internal server error retrieving session insights",
            status_code=500
        )

@coaching_bp.route('/data/cleanup', methods=['POST'])
def cleanup_coaching_data():
    """
    Clean up old coaching data.
    
    Expected payload:
    {
        "days_to_keep": integer (default: 90)
    }
    """
    try:
        data = request.get_json() or {}
        days_to_keep = data.get('days_to_keep', 90)
        
        if not isinstance(days_to_keep, int) or days_to_keep < 1:
            return format_response(
                success=False,
                message="days_to_keep must be a positive integer",
                status_code=400
            )
        
        sessions_deleted, insights_deleted, reports_deleted = coaching_db.cleanup_old_data(days_to_keep)
        
        return format_response(
            success=True,
            data={
                'sessions_deleted': sessions_deleted,
                'insights_deleted': insights_deleted,
                'reports_deleted': reports_deleted,
                'days_kept': days_to_keep,
                'cleanup_timestamp': datetime.utcnow().isoformat()
            },
            message="Database cleanup completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Error during database cleanup: {e}")
        return format_response(
            success=False,
            message="Internal server error during cleanup",
            status_code=500
        )

@coaching_bp.route('/data/stats', methods=['GET'])
def get_coaching_database_stats():
    """Get coaching database statistics."""
    try:
        stats = coaching_db.get_database_stats()
        
        return format_response(
            success=True,
            data=stats,
            message="Database statistics retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving database stats: {e}")
        return format_response(
            success=False,
            message="Internal server error retrieving database stats",
            status_code=500
        )


def calculate_progress_metrics(sessions: List[Dict], requested_metrics: List[str] = None) -> List[Dict]:
    """
    Calculate progress metrics from session data.
    
    Args:
        sessions: List of session data dictionaries
        requested_metrics: Specific metrics to calculate (optional)
        
    Returns:
        List of progress metric dictionaries
    """
    if not sessions:
        return []
    
    # Default metrics to calculate
    default_metrics = ['overall_accuracy', 'consistency', 'improvement_rate', 'session_frequency']
    metrics_to_calc = requested_metrics if requested_metrics else default_metrics
    
    progress_metrics = []
    
    try:
        # Calculate overall accuracy trend
        if 'overall_accuracy' in metrics_to_calc:
            accuracies = []
            for session in sessions:
                analysis_results = session.get('analysis_results', {})
                if isinstance(analysis_results, dict) and 'overall_accuracy' in analysis_results:
                    accuracies.append(float(analysis_results['overall_accuracy']))
            
            if accuracies:
                current_avg = sum(accuracies[:5]) / min(5, len(accuracies))  # Last 5 sessions
                previous_avg = sum(accuracies[5:10]) / min(5, len(accuracies[5:10])) if len(accuracies) > 5 else current_avg
                
                progress_metrics.append({
                    'metric_name': 'Overall Accuracy',
                    'current_value': round(current_avg, 1),
                    'previous_value': round(previous_avg, 1),
                    'change_percentage': round(((current_avg - previous_avg) / previous_avg * 100), 1) if previous_avg > 0 else 0,
                    'trend': 'improving' if current_avg > previous_avg else 'declining' if current_avg < previous_avg else 'stable',
                    'unit': '%'
                })
        
        # Calculate consistency metric
        if 'consistency' in metrics_to_calc and len(sessions) >= 3:
            recent_scores = []
            for session in sessions[:10]:  # Last 10 sessions
                analysis_results = session.get('analysis_results', {})
                if isinstance(analysis_results, dict) and 'overall_accuracy' in analysis_results:
                    recent_scores.append(float(analysis_results['overall_accuracy']))
            
            if len(recent_scores) >= 3:
                import statistics
                consistency_score = 100 - (statistics.stdev(recent_scores) * 2)  # Lower std dev = higher consistency
                consistency_score = max(0, min(100, consistency_score))
                
                progress_metrics.append({
                    'metric_name': 'Consistency',
                    'current_value': round(consistency_score, 1),
                    'previous_value': round(consistency_score, 1),  # Placeholder
                    'change_percentage': 0,  # Placeholder
                    'trend': 'stable',
                    'unit': '%'
                })
        
        # Calculate session frequency
        if 'session_frequency' in metrics_to_calc and len(sessions) >= 2:
            from datetime import datetime, timedelta
            
            # Calculate average days between sessions
            session_dates = []
            for session in sessions:
                try:
                    session_date = datetime.fromisoformat(session['session_date'].replace('Z', '+00:00'))
                    session_dates.append(session_date)
                except:
                    continue
            
            if len(session_dates) >= 2:
                session_dates.sort(reverse=True)
                intervals = []
                for i in range(len(session_dates) - 1):
                    interval = (session_dates[i] - session_dates[i + 1]).days
                    intervals.append(interval)
                
                avg_interval = sum(intervals) / len(intervals)
                sessions_per_week = 7 / avg_interval if avg_interval > 0 else 0
                
                progress_metrics.append({
                    'metric_name': 'Training Frequency',
                    'current_value': round(sessions_per_week, 1),
                    'previous_value': round(sessions_per_week, 1),  # Placeholder
                    'change_percentage': 0,  # Placeholder
                    'trend': 'stable',
                    'unit': 'sessions/week'
                })
        
    except Exception as e:
        logger.error(f"Error calculating progress metrics: {str(e)}")
    
    return progress_metrics


def calculate_progress_trends(sessions: List[Dict]) -> Dict:
    """
    Calculate progress trends from session data.
    
    Args:
        sessions: List of session data dictionaries
        
    Returns:
        Dictionary containing trend analysis
    """
    trends = {
        'overall_trend': 'stable',
        'recent_performance': 'average',
        'areas_of_improvement': [],
        'areas_needing_work': [],
        'trend_confidence': 'low'
    }
    
    if len(sessions) < 3:
        return trends
    
    try:
        # Analyze overall accuracy trend
        accuracies = []
        for session in sessions:
            analysis_results = session.get('analysis_results', {})
            if isinstance(analysis_results, dict) and 'overall_accuracy' in analysis_results:
                accuracies.append(float(analysis_results['overall_accuracy']))
        
        if len(accuracies) >= 3:
            # Simple trend analysis
            recent_avg = sum(accuracies[:3]) / 3
            older_avg = sum(accuracies[-3:]) / 3
            
            if recent_avg > older_avg + 5:
                trends['overall_trend'] = 'improving'
            elif recent_avg < older_avg - 5:
                trends['overall_trend'] = 'declining'
            else:
                trends['overall_trend'] = 'stable'
            
            # Recent performance assessment
            if recent_avg >= 85:
                trends['recent_performance'] = 'excellent'
            elif recent_avg >= 75:
                trends['recent_performance'] = 'good'
            elif recent_avg >= 65:
                trends['recent_performance'] = 'average'
            else:
                trends['recent_performance'] = 'needs_improvement'
            
            trends['trend_confidence'] = 'high' if len(accuracies) >= 5 else 'medium'
        
        # Analyze common improvement areas (placeholder logic)
        trends['areas_of_improvement'] = ['Consistency', 'Follow-through']
        trends['areas_needing_work'] = ['Stance stability', 'Timing']
        
    except Exception as e:
        logger.error(f"Error calculating progress trends: {str(e)}")
    
    return trends


def _generate_follow_up_suggestions(user_message: str, response_type: str, coaching_context: CoachingContext) -> List[str]:
    """
    Generate follow-up suggestions based on the conversation context.
    
    Args:
        user_message: The user's message
        response_type: Type of response generated
        coaching_context: Current coaching context
        
    Returns:
        List of follow-up suggestion strings
    """
    suggestions = []
    
    # Base suggestions based on response type
    if response_type == "technique_advice":
        suggestions.extend([
            "Can you show me a drill to practice this?",
            "What are common mistakes to avoid?",
            "How often should I practice this technique?"
        ])
    elif response_type == "session_feedback":
        suggestions.extend([
            "What specific drills can help me improve?",
            "How does this compare to my previous sessions?",
            "What should I focus on in my next practice?"
        ])
    elif response_type == "personalized_advice":
        suggestions.extend([
            "Can you create a practice plan for me?",
            "What are my biggest weaknesses?",
            "How can I track my improvement?"
        ])
    else:
        suggestions.extend([
            "Can you analyze my latest session?",
            "What techniques should I work on?",
            "How can I improve my consistency?"
        ])
    
    # Add context-specific suggestions
    if coaching_context.posture_analysis:
        suggestions.append("Can you explain my posture analysis results?")
    
    if coaching_context.error_patterns:
        suggestions.append("What drills target my specific error patterns?")
    
    # Limit to 3-4 suggestions
    return suggestions[:4]


# ============================================================================
# OPPONENT ANALYSIS ENDPOINTS
# ============================================================================

@coaching_bp.route('/opponent/analyze', methods=['POST'])
def analyze_opponent_video():
    """
    Analyze opponent video to identify weaknesses and generate strategic insights.
    
    Expected payload:
    {
        "opponent_name": "string",
        "video_file": "file upload or path",
        "player_id": "string" (optional, for comparison)
    }
    
    Returns opponent analysis with weaknesses and strategic recommendations.
    """
    try:
        logger.info("Received opponent analysis request")
        logger.info(f"Request content type: {request.content_type}")
        logger.info(f"Request files: {list(request.files.keys())}")
        logger.info(f"Request form: {dict(request.form)}")
        
        # Handle file upload
        if 'video' not in request.files:
            return format_response(
                success=False,
                message="Video file is required for opponent analysis",
                status_code=400
            )
        
        video_file = request.files['video']
        opponent_name = request.form.get('opponent_name', 'Opponent')
        player_id = request.form.get('player_id', 'current_player')
        model_type = request.form.get('model_type', 'backhand')  # Default to backhand
        
        if video_file.filename == '':
            return format_response(
                success=False,
                message="No video file selected",
                status_code=400
            )
        
        # Save uploaded video temporarily
        import os
        import uuid
        from werkzeug.utils import secure_filename
        
        upload_dir = 'uploads/opponents'
        os.makedirs(upload_dir, exist_ok=True)
        
        session_id = str(uuid.uuid4())
        filename = f"{session_id}_{secure_filename(video_file.filename)}"
        video_path = os.path.join(upload_dir, filename)
        video_file.save(video_path)
        
        logger.info(f"Analyzing opponent video: {video_path}")
        
        # Analyze opponent video with specified model type
        opponent_analysis = opponent_analyzer.analyze_opponent_video(
            video_path=video_path,
            opponent_name=opponent_name,
            model_type=model_type
        )
        
        # Store opponent analysis in database
        coaching_db.store_opponent_analysis(
            session_id=session_id,
            player_id=player_id,
            opponent_name=opponent_name,
            analysis_results=opponent_analysis,
            model_type=model_type
        )
        
        # Format response data
        response_data = {
            'session_id': session_id,
            'opponent_name': opponent_analysis.opponent_name,
            'analysis_timestamp': opponent_analysis.analysis_timestamp.isoformat(),
            'posture_accuracy': opponent_analysis.posture_accuracy,
            'total_frames_analyzed': opponent_analysis.total_frames,
            'playing_characteristics': opponent_analysis.playing_characteristics,
            'common_errors': [
                {
                    'pattern_type': error.pattern_type.value if hasattr(error.pattern_type, 'value') else str(error.pattern_type),
                    'frequency': error.frequency,
                    'severity': error.severity,
                    'affected_frames': error.affected_frames,
                    'description': error.description
                }
                for error in opponent_analysis.common_errors
            ],
            'weaknesses_identified': len(opponent_analysis.common_errors),
            'strategic_recommendations': opponent_analyzer._generate_strategic_recommendations(opponent_analysis)
        }
        
        logger.info(f"Opponent analysis completed for {opponent_name}")
        
        return format_response(
            success=True,
            data=response_data,
            message=f"Opponent analysis completed for {opponent_name}"
        )
        
    except ValueError as e:
        # Handle specific analysis failures (video format, insufficient data, etc.)
        logger.error(f"Opponent analysis validation error: {str(e)}")
        
        # Clean up uploaded file if analysis failed
        try:
            if 'video_path' in locals() and os.path.exists(video_path):
                os.remove(video_path)
        except:
            pass
        
        return format_response(
            success=False,
            message=f"Opponent analysis failed: {str(e)}",
            status_code=400
        )
    
    except Exception as e:
        logger.error(f"Error in opponent analysis: {str(e)}")
        logger.error(traceback.format_exc())
        
        # Clean up uploaded file if analysis failed
        try:
            if 'video_path' in locals() and os.path.exists(video_path):
                os.remove(video_path)
        except:
            pass
        
        return format_response(
            success=False,
            message="Internal server error during opponent analysis",
            status_code=500
        )


@coaching_bp.route('/opponent/compare', methods=['POST'])
def compare_with_opponent():
    """
    Compare player performance with opponent analysis to generate tactical advantages.
    
    Expected payload:
    {
        "player_id": "string",
        "opponent_session_id": "string",
        "player_session_id": "string" (optional)
    }
    
    Returns comparison analysis with tactical recommendations.
    """
    try:
        data = request.get_json()
        if not data:
            return format_response(
                success=False,
                message="No JSON data provided",
                status_code=400
            )
        
        player_id = data.get('player_id')
        opponent_session_id = data.get('opponent_session_id')
        player_session_id = data.get('player_session_id')
        
        if not player_id or not opponent_session_id:
            return format_response(
                success=False,
                message="player_id and opponent_session_id are required",
                status_code=400
            )
        
        logger.info(f"Comparing player {player_id} with opponent session {opponent_session_id}")
        
        # Get opponent session data directly from database
        opponent_sessions = coaching_db.get_opponent_sessions(player_id, limit=50)
        opponent_session = None
        
        for session in opponent_sessions:
            if session['session_id'] == opponent_session_id:
                opponent_session = session
                break
        
        if not opponent_session:
            return format_response(
                success=False,
                message="Opponent session not found",
                status_code=404
            )
        
        # Generate comparison analysis based on opponent weaknesses
        opponent_errors = opponent_session.get('common_errors', [])
        opponent_accuracy = opponent_session.get('posture_accuracy', 0.5)
        opponent_name = opponent_session.get('opponent_name', 'Unknown Opponent')
        
        # Generate player strengths based on opponent weaknesses
        player_strengths = []
        opponent_weaknesses = []
        tactical_advantages = []
        recommended_strategies = []
        
        # Analyze opponent weaknesses and generate strategic insights
        for error in opponent_errors:
            error_type = error.get('pattern_type', '')
            description = error.get('description', '')
            severity = error.get('severity', 0)
            
            opponent_weaknesses.append(description)
            
            # Generate corresponding player advantages
            if 'consistent_incorrect' in error_type:
                player_strengths.append("Consistent technique execution")
                tactical_advantages.append("Exploit opponent's technique inconsistencies with steady pressure")
                recommended_strategies.append("Maintain consistent shot placement to capitalize on opponent's errors")
            
            elif 'low_confidence' in error_type:
                player_strengths.append("Confident shot execution")
                tactical_advantages.append("Apply psychological pressure to exploit opponent's uncertainty")
                recommended_strategies.append("Use aggressive shot selection to increase opponent's doubt")
            
            elif 'intermittent' in error_type:
                player_strengths.append("Stable performance under pressure")
                tactical_advantages.append("Maintain steady rhythm to disrupt opponent's inconsistent play")
                recommended_strategies.append("Vary shot patterns to increase opponent's inconsistency")
        
        # Add general strategies based on accuracy
        if opponent_accuracy < 0.4:
            recommended_strategies.append("Apply aggressive pressure - opponent has significant weaknesses")
            tactical_advantages.append("Opponent struggles with basic technique execution")
        elif opponent_accuracy < 0.6:
            recommended_strategies.append("Use strategic placement to exploit positioning errors")
            tactical_advantages.append("Opponent has moderate technique inconsistencies")
        else:
            recommended_strategies.append("Focus on mental pressure and strategic positioning")
            tactical_advantages.append("Look for subtle technique variations to exploit")
        
        # Ensure we have at least some data
        if not player_strengths:
            player_strengths = ["Consistent technique", "Strategic positioning", "Mental toughness"]
        if not opponent_weaknesses:
            opponent_weaknesses = ["Room for technique improvement", "Consistency under pressure"]
        if not recommended_strategies:
            recommended_strategies = ["Maintain steady pressure", "Focus on consistent placement", "Vary shot selection strategically"]
        
        # Generate strategy tips with priorities
        strategy_tips = [
            {
                'category': 'game_plan',
                'tip': recommended_strategies[0] if recommended_strategies else "Maintain consistent pressure",
                'priority': 'high',
                'explanation': f"Based on opponent's {opponent_accuracy:.1%} accuracy rate"
            },
            {
                'category': 'shot_selection',
                'tip': "Target opponent's weaker areas consistently",
                'priority': 'high',
                'explanation': f"Exploit the {len(opponent_errors)} identified weaknesses"
            },
            {
                'category': 'positioning',
                'tip': "Use strategic positioning to create pressure",
                'priority': 'medium',
                'explanation': "Force opponent into uncomfortable positions"
            }
        ]
        
        # Format response
        response_data = {
            'player_id': player_id,
            'opponent_name': opponent_name,
            'opponent_session_id': opponent_session_id,
            'comparison_timestamp': datetime.now().isoformat(),
            'opponent_accuracy': opponent_accuracy,
            'weaknesses_analyzed': len(opponent_errors),
            'player_strengths': player_strengths[:5],  # Limit to top 5
            'opponent_weaknesses': opponent_weaknesses[:5],
            'tactical_advantages': tactical_advantages[:5],
            'recommended_strategies': recommended_strategies[:5],
            'strategy_tips': strategy_tips,
            'match_preparation': {
                'focus_areas': opponent_weaknesses[:3],
                'key_strategies': recommended_strategies[:3],
                'high_priority_tips': [tip['tip'] for tip in strategy_tips if tip['priority'] == 'high']
            },
            'confidence_score': min(0.9, 0.5 + (len(opponent_errors) * 0.1))  # Higher confidence with more data
        }
        
        # Store comparison results
        coaching_db.store_comparison_analysis(
            player_id=player_id,
            opponent_session_id=opponent_session_id,
            comparison_results=response_data
        )
        
        logger.info(f"Comparison analysis completed for player {player_id}")
        
        return format_response(
            success=True,
            data=response_data,
            message="Player-opponent comparison completed successfully"
        )
        
    except Exception as e:
        logger.error(f"Error in player-opponent comparison: {str(e)}")
        logger.error(traceback.format_exc())
        return format_response(
            success=False,
            message="Internal server error during comparison analysis",
            status_code=500
        )


@coaching_bp.route('/opponent/sessions', methods=['GET'])
def get_opponent_sessions():
    """
    Get list of analyzed opponent sessions for a player.
    
    Query parameters:
    - player_id: Player identifier
    - limit: Number of sessions to return (default: 10)
    """
    try:
        player_id = request.args.get('player_id')
        limit = request.args.get('limit', 10, type=int)
        
        if not player_id:
            return format_response(
                success=False,
                message="player_id parameter is required",
                status_code=400
            )
        
        # Get opponent sessions for the player
        opponent_sessions = coaching_db.get_opponent_sessions(player_id, limit)
        
        response_data = {
            'player_id': player_id,
            'total_sessions': len(opponent_sessions),
            'sessions': [
                {
                    'session_id': session['session_id'],
                    'opponent_name': session['opponent_name'],
                    'analysis_date': session['analysis_timestamp'],
                    'posture_accuracy': session['posture_accuracy'],
                    'weaknesses_identified': len(session.get('common_errors', [])),
                    'common_errors': session.get('common_errors', []),
                    'total_frames_analyzed': session.get('total_frames', 0),
                    'strategic_recommendations': session.get('strategic_recommendations', []),
                    'video_file': session.get('video_file', '')
                }
                for session in opponent_sessions
            ]
        }
        
        return format_response(
            success=True,
            data=response_data,
            message=f"Retrieved {len(opponent_sessions)} opponent sessions"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving opponent sessions: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving opponent sessions",
            status_code=500
        )


@coaching_bp.route('/opponent/<session_id>', methods=['GET'])
def get_opponent_analysis(session_id: str):
    """
    Get detailed opponent analysis results.
    
    Args:
        session_id: Opponent analysis session identifier
    """
    try:
        opponent_analysis = coaching_db.get_opponent_analysis(session_id)
        
        if not opponent_analysis:
            return format_response(
                success=False,
                message="Opponent analysis not found",
                status_code=404
            )
        
        response_data = {
            'session_id': session_id,
            'opponent_name': opponent_analysis.opponent_name,
            'analysis_timestamp': opponent_analysis.analysis_timestamp.isoformat(),
            'posture_accuracy': opponent_analysis.posture_accuracy,
            'total_frames': opponent_analysis.total_frames,
            'playing_characteristics': opponent_analysis.playing_characteristics,
            'common_errors': [
                {
                    'pattern_type': error.pattern_type,
                    'frequency': error.frequency,
                    'severity': error.severity,
                    'description': error.description
                }
                for error in opponent_analysis.common_errors
            ],
            'strategic_recommendations': opponent_analyzer._generate_strategic_recommendations(opponent_analysis),
            'video_file': opponent_analysis.video_file
        }
        
        return format_response(
            success=True,
            data=response_data,
            message="Opponent analysis retrieved successfully"
        )
        
    except Exception as e:
        logger.error(f"Error retrieving opponent analysis: {str(e)}")
        return format_response(
            success=False,
            message="Internal server error retrieving opponent analysis",
            status_code=500
        )