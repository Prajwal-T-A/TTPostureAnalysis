"""
Coaching services for processing analysis results and generating insights.
"""

import logging
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

logger = logging.getLogger(__name__)


class CoachingService:
    """Service for generating coaching insights from posture analysis results."""
    
    def __init__(self):
        """Initialize the coaching service."""
        self.logger = logging.getLogger(__name__)
        
    def generate_insights(self, analysis_result: Dict[str, Any], player_id: str) -> Dict[str, Any]:
        """
        Generate coaching insights from posture analysis results.
        
        Args:
            analysis_result: Results from PostureAnalysisProcessor
            player_id: Identifier for the player
            
        Returns:
            Dictionary containing coaching insights
        """
        try:
            insights = {
                'player_id': player_id,
                'analysis_timestamp': datetime.utcnow().isoformat(),
                'error_patterns': [],
                'strengths': [],
                'improvement_areas': [],
                'confidence_score': analysis_result.get('confidence_score', 0.0)
            }
            
            # Extract error patterns from analysis
            if 'error_patterns' in analysis_result:
                insights['error_patterns'] = self._process_error_patterns(
                    analysis_result['error_patterns']
                )
            
            # Identify strengths and improvement areas
            if 'model_prediction' in analysis_result:
                prediction = analysis_result['model_prediction']
                confidence = analysis_result.get('confidence_score', 0.0)
                
                if prediction >= 0.7 and confidence >= 0.8:
                    insights['strengths'].append({
                        'area': 'Overall Posture',
                        'description': 'Demonstrates good posture consistency',
                        'score': prediction
                    })
                elif prediction < 0.5:
                    insights['improvement_areas'].append({
                        'area': 'Posture Accuracy',
                        'description': 'Needs improvement in maintaining correct posture',
                        'priority': 'high',
                        'score': prediction
                    })
            
            # Add general coaching notes
            insights['coaching_notes'] = self._generate_coaching_notes(analysis_result)
            
            self.logger.info(f"Generated insights for player {player_id}")
            return insights
            
        except Exception as e:
            self.logger.error(f"Error generating insights: {str(e)}")
            return {
                'player_id': player_id,
                'error': f"Failed to generate insights: {str(e)}",
                'analysis_timestamp': datetime.utcnow().isoformat()
            }
    
    def _process_error_patterns(self, error_patterns: List[Dict]) -> List[Dict]:
        """Process and categorize error patterns."""
        processed_patterns = []
        
        for pattern in error_patterns:
            processed_pattern = {
                'type': pattern.get('pattern_type', 'unknown'),
                'frequency': pattern.get('frequency', 0),
                'severity': pattern.get('severity', 0.0),
                'description': self._get_pattern_description(pattern.get('pattern_type', 'unknown')),
                'coaching_tip': self._get_coaching_tip(pattern.get('pattern_type', 'unknown'))
            }
            processed_patterns.append(processed_pattern)
        
        return processed_patterns
    
    def _get_pattern_description(self, pattern_type: str) -> str:
        """Get description for error pattern type."""
        descriptions = {
            'consistent_incorrect_posture': 'Consistently maintaining incorrect posture throughout the session',
            'posture_drift': 'Gradual deterioration of posture during the session',
            'inconsistent_form': 'Inconsistent posture maintenance with frequent corrections needed',
            'timing_issues': 'Posture timing not aligned with movement phases'
        }
        return descriptions.get(pattern_type, 'Unidentified posture pattern detected')
    
    def _get_coaching_tip(self, pattern_type: str) -> str:
        """Get coaching tip for error pattern type."""
        tips = {
            'consistent_incorrect_posture': 'Focus on fundamental posture drills and muscle memory exercises',
            'posture_drift': 'Work on endurance and maintaining form under fatigue',
            'inconsistent_form': 'Practice slow, controlled movements with emphasis on consistency',
            'timing_issues': 'Focus on rhythm and timing drills with metronome practice'
        }
        return tips.get(pattern_type, 'Consult with a coach for personalized guidance')
    
    def _generate_coaching_notes(self, analysis_result: Dict[str, Any]) -> List[str]:
        """Generate general coaching notes based on analysis."""
        notes = []
        
        confidence = analysis_result.get('confidence_score', 0.0)
        prediction = analysis_result.get('model_prediction', 0.0)
        
        if confidence < 0.6:
            notes.append("Analysis confidence is low - consider recording in better lighting or with clearer movement")
        
        if prediction >= 0.8:
            notes.append("Excellent posture demonstrated - focus on maintaining this consistency")
        elif prediction >= 0.6:
            notes.append("Good posture with room for refinement - continue current training approach")
        elif prediction >= 0.4:
            notes.append("Moderate posture issues detected - focus on fundamental corrections")
        else:
            notes.append("Significant posture improvements needed - recommend working with a coach")
        
        return notes
    
    def estimate_drill_duration(self, drill_name: str) -> str:
        """
        Estimate duration for a specific drill.
        
        Args:
            drill_name: Name of the drill
            
        Returns:
            Estimated duration as string
        """
        duration_map = {
            'Mirror Practice': '10-15 minutes',
            'Wall Rally': '15-20 minutes',
            'Shadow Play': '5-10 minutes',
            'Consistency Drill': '20-25 minutes',
            'Slow Motion Practice': '10-15 minutes',
            'Posture Check Points': '15-20 minutes',
            'Endurance Training': '20-30 minutes',
            'Fatigue Resistance': '25-35 minutes',
            'Progressive Difficulty': '20-30 minutes',
            'Basic Fundamentals': '15-25 minutes',
            'Video Analysis': '10-20 minutes',
            'Guided Practice': '30-45 minutes'
        }
        return duration_map.get(drill_name, '15-20 minutes')
    
    def get_equipment_requirements(self, drill_name: str) -> List[str]:
        """
        Get equipment requirements for a specific drill.
        
        Args:
            drill_name: Name of the drill
            
        Returns:
            List of required equipment
        """
        equipment_map = {
            'Mirror Practice': ['Mirror', 'Table tennis racket'],
            'Wall Rally': ['Wall', 'Table tennis ball', 'Table tennis racket'],
            'Shadow Play': ['Table tennis racket'],
            'Consistency Drill': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
            'Slow Motion Practice': ['Table tennis racket', 'Table tennis ball (optional)'],
            'Posture Check Points': ['Table tennis racket', 'Checklist or coach'],
            'Endurance Training': ['Table tennis table', 'Multiple balls', 'Table tennis racket'],
            'Fatigue Resistance': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
            'Progressive Difficulty': ['Table tennis table', 'Multiple balls', 'Table tennis racket'],
            'Basic Fundamentals': ['Table tennis racket', 'Mirror (optional)'],
            'Video Analysis': ['Camera/phone', 'Table tennis racket', 'Video playback device'],
            'Guided Practice': ['Table tennis table', 'Table tennis ball', 'Table tennis racket', 'Coach/partner']
        }
        return equipment_map.get(drill_name, ['Table tennis racket'])
    
    def get_progression_tips(self, drill_name: str) -> List[str]:
        """
        Get progression tips for a specific drill.
        
        Args:
            drill_name: Name of the drill
            
        Returns:
            List of progression tips
        """
        progression_map = {
            'Mirror Practice': [
                'Start with static positions, progress to slow movements',
                'Focus on one body part at a time',
                'Gradually increase movement speed while maintaining form'
            ],
            'Wall Rally': [
                'Begin with gentle taps, increase intensity gradually',
                'Start close to wall, move back as control improves',
                'Add footwork once basic stroke is consistent'
            ],
            'Shadow Play': [
                'Master basic stroke first, then add variations',
                'Increase speed while maintaining precision',
                'Add combination strokes once individual strokes are solid'
            ],
            'Consistency Drill': [
                'Start with 5 consecutive correct strokes',
                'Gradually increase target to 20+ consecutive strokes',
                'Add movement and different shot types'
            ],
            'Slow Motion Practice': [
                'Begin at 25% normal speed',
                'Gradually increase to 50%, then 75% speed',
                'Only progress when form is perfect at current speed'
            ],
            'Posture Check Points': [
                'Start with 3 checkpoints per rally',
                'Reduce checkpoints as muscle memory develops',
                'Eventually eliminate conscious checking'
            ]
        }
        return progression_map.get(drill_name, [
            'Start slowly and focus on correct form',
            'Gradually increase intensity as technique improves',
            'Practice regularly for best results'
        ])
    
    def generate_personalized_notes(self, recommendations: List, player_id: str, error_patterns: List) -> List[str]:
        """
        Generate personalized coaching notes based on recommendations and error patterns.
        
        Args:
            recommendations: List of drill recommendations
            player_id: Player identifier
            error_patterns: List of detected error patterns
            
        Returns:
            List of personalized coaching notes
        """
        notes = []
        
        if not recommendations:
            notes.append("No specific issues detected. Continue with regular practice routine.")
            return notes
        
        # Analyze error pattern severity
        if error_patterns:
            high_severity_patterns = [p for p in error_patterns if getattr(p, 'severity', 0) > 0.7]
            if high_severity_patterns:
                notes.append("Focus on fundamental posture corrections before advancing to complex drills.")
        
        # Provide drill-specific guidance
        if len(recommendations) == 1:
            drill_name = recommendations[0].get('title', 'recommended drill') if isinstance(recommendations[0], dict) else getattr(recommendations[0], 'drill_name', 'recommended drill')
            notes.append(f"Concentrate on the {drill_name} for maximum improvement.")
        elif len(recommendations) > 1:
            notes.append(f"Rotate between {len(recommendations)} recommended drills to address different aspects of your technique.")
        
        # Add motivational and practical notes
        notes.extend([
            "Practice consistently for 15-20 minutes daily rather than long infrequent sessions.",
            "Record yourself practicing to monitor progress and identify improvements.",
            "Consider working with a coach if you're not seeing improvement after 2 weeks."
        ])
        
        return notes
    
    def generate_opponent_insights(self, opponent_analysis) -> List[str]:
        """
        Generate key observations about opponent's playing style.
        
        Args:
            opponent_analysis: OpponentAnalysis object
            
        Returns:
            List of key insights about the opponent
        """
        insights = []
        
        # Analyze accuracy level
        accuracy = opponent_analysis.posture_accuracy
        if accuracy >= 0.8:
            insights.append(f"Opponent demonstrates high posture accuracy ({accuracy:.1%}) - expect consistent technique")
        elif accuracy >= 0.6:
            insights.append(f"Opponent shows moderate posture accuracy ({accuracy:.1%}) - some technical inconsistencies")
        else:
            insights.append(f"Opponent has low posture accuracy ({accuracy:.1%}) - significant technical weaknesses")
        
        # Analyze error patterns
        if opponent_analysis.common_errors:
            error_count = len(opponent_analysis.common_errors)
            insights.append(f"Identified {error_count} recurring error patterns in opponent's technique")
            
            # Highlight most frequent errors
            for error in opponent_analysis.common_errors[:2]:  # Top 2 errors
                insights.append(f"Frequent issue: {error.pattern_type} (occurs {error.frequency} times)")
        
        # Analyze playing characteristics
        chars = opponent_analysis.playing_characteristics
        if chars.get('consistency', 0) < 0.5:
            insights.append("Opponent shows inconsistent performance - varies significantly during play")
        
        if chars.get('posture_stability', 0) < 0.5:
            insights.append("Opponent has unstable posture - vulnerable to pressure and quick exchanges")
        
        return insights
    
    def generate_preparation_tips(self, opponent_analysis) -> List[str]:
        """
        Generate preparation tips for playing against this opponent.
        
        Args:
            opponent_analysis: OpponentAnalysis object
            
        Returns:
            List of preparation tips
        """
        tips = []
        
        # Based on accuracy level
        accuracy = opponent_analysis.posture_accuracy
        if accuracy < 0.5:
            tips.extend([
                "Practice consistent placement shots to exploit technical weaknesses",
                "Focus on maintaining steady rhythm to capitalize on opponent's errors",
                "Prepare for longer rallies as opponent may struggle with winners"
            ])
        elif accuracy >= 0.8:
            tips.extend([
                "Prepare for high-quality consistent shots from opponent",
                "Focus on your own technique precision to match opponent's level",
                "Practice varied shot patterns to break opponent's rhythm"
            ])
        
        # Based on error patterns
        error_types = [error.pattern_type for error in opponent_analysis.common_errors]
        if 'inconsistent_posture' in error_types:
            tips.append("Practice applying pressure at key moments to exploit inconsistency")
        
        if 'posture_drift' in error_types:
            tips.append("Prepare for longer matches - opponent may weaken as match progresses")
        
        # Based on playing characteristics
        chars = opponent_analysis.playing_characteristics
        if chars.get('consistency', 1.0) < 0.6:
            tips.append("Practice patience - wait for opponent's errors rather than forcing winners")
        
        return tips
    
    def summarize_match_strategy(self, strategic_analysis: Dict[str, Any]) -> str:
        """
        Create a concise match strategy summary.
        
        Args:
            strategic_analysis: Strategic analysis data
            
        Returns:
            Concise strategy summary
        """
        if not strategic_analysis:
            return "Insufficient data for strategic analysis. Focus on your own consistent play."
        
        summary_parts = []
        
        # Player strengths
        strengths = strategic_analysis.get('player_strengths', [])
        if strengths:
            summary_parts.append(f"Your advantages: {', '.join(strengths[:2])}")
        
        # Opponent weaknesses
        weaknesses = strategic_analysis.get('opponent_weaknesses', [])
        if weaknesses:
            summary_parts.append(f"Target: {', '.join(weaknesses[:2])}")
        
        # Key strategy
        strategies = strategic_analysis.get('recommended_strategies', [])
        if strategies:
            summary_parts.append(f"Key approach: {strategies[0]}")
        
        if summary_parts:
            return ". ".join(summary_parts) + "."
        else:
            return "Play your natural game and stay consistent."
    
    def get_personalized_recommendations(self, session_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Get personalized recommendations based on session analysis.
        
        Args:
            session_analysis: Session analysis results from PostureAnalysisProcessor
            
        Returns:
            List of personalized recommendations
        """
        try:
            recommendations = []
            
            # Extract drill recommendations from session analysis
            drill_recommendations = session_analysis.get('drill_recommendations', [])
            
            for drill in drill_recommendations:
                recommendation = {
                    'type': 'drill',
                    'title': drill.get('drill_name', 'Practice Drill'),
                    'description': drill.get('description', 'Recommended practice drill'),
                    'difficulty': drill.get('difficulty_level', 'intermediate'),
                    'priority': drill.get('priority', 2),
                    'duration': self.estimate_drill_duration(drill.get('drill_name', '')),
                    'equipment': self.get_equipment_requirements(drill.get('drill_name', '')),
                    'progression_tips': self.get_progression_tips(drill.get('drill_name', ''))
                }
                recommendations.append(recommendation)
            
            # Add general recommendations based on overall performance
            overall_assessment = session_analysis.get('overall_assessment', '')
            if 'Significant' in overall_assessment:
                recommendations.append({
                    'type': 'general',
                    'title': 'Focus on Fundamentals',
                    'description': 'Concentrate on basic posture and stance before advancing to complex techniques',
                    'priority': 1
                })
            elif 'Excellent' in overall_assessment:
                recommendations.append({
                    'type': 'general',
                    'title': 'Maintain Consistency',
                    'description': 'Continue current training approach and focus on match application',
                    'priority': 3
                })
            
            # Sort by priority
            recommendations.sort(key=lambda x: x.get('priority', 2))
            
            return recommendations[:5]  # Return top 5 recommendations
            
        except Exception as e:
            self.logger.error(f"Error getting personalized recommendations: {e}")
            return [{
                'type': 'general',
                'title': 'Continue Practice',
                'description': 'Keep practicing regularly to improve your technique',
                'priority': 2
            }]
    
    def get_general_recommendations(self, player_id: str) -> List[Dict[str, Any]]:
        """
        Get general recommendations for a player when no specific analysis data is available.
        
        Args:
            player_id: Player identifier
            
        Returns:
            List of general recommendations
        """
        try:
            # Return general recommendations for table tennis improvement
            general_recommendations = [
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
                },
                {
                    'type': 'drill',
                    'title': 'Consistency Training',
                    'description': 'Focus on consistent ball placement and stroke technique',
                    'difficulty': 'intermediate',
                    'priority': 2,
                    'duration': '20-25 minutes',
                    'equipment': ['Table tennis table', 'Table tennis ball', 'Table tennis racket'],
                    'progression_tips': [
                        'Start with 10 consecutive successful shots',
                        'Gradually increase target to 25+ shots',
                        'Add movement and different shot types'
                    ]
                },
                {
                    'type': 'general',
                    'title': 'Regular Practice Schedule',
                    'description': 'Maintain consistent practice routine for steady improvement',
                    'priority': 3,
                    'duration': '30-45 minutes per session',
                    'equipment': [],
                    'progression_tips': [
                        'Practice 3-4 times per week minimum',
                        'Focus on quality over quantity',
                        'Track progress with regular self-assessment'
                    ]
                },
                {
                    'type': 'general',
                    'title': 'Video Analysis',
                    'description': 'Record and review your practice sessions',
                    'priority': 3,
                    'duration': '10-15 minutes review time',
                    'equipment': ['Camera/phone', 'Video playback device'],
                    'progression_tips': [
                        'Record from different angles',
                        'Compare with professional players',
                        'Focus on one technique aspect per review'
                    ]
                }
            ]
            
            self.logger.info(f"Generated general recommendations for player {player_id}")
            return general_recommendations
            
        except Exception as e:
            self.logger.error(f"Error getting general recommendations: {e}")
            return [{
                'type': 'general',
                'title': 'Continue Practice',
                'description': 'Keep practicing regularly to improve your technique',
                'priority': 2
            }]
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check for the coaching service."""
        try:
            return {
                'status': 'healthy',
                'service': 'CoachingService',
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'service': 'CoachingService',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }


class CoachingServices:
    """Integrated coaching services that combine all coaching components."""
    
    def __init__(self, db_path: str = "coaching_data.db"):
        """Initialize integrated coaching services."""
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        
        # Initialize all coaching components
        try:
            from posture_analysis_processor import PostureAnalysisProcessor
            from coaching.virtual_coach import VirtualCoach
            from coaching.report_generator import ReportGenerator
            from coaching.conversation_manager import ConversationManager
            
            self.posture_processor = PostureAnalysisProcessor()
            self.virtual_coach = VirtualCoach()
            self.report_generator = ReportGenerator(db_path)
            self.conversation_manager = ConversationManager()  # Use default parameters
            self.coaching_service = CoachingService()
            
            self.logger.info("CoachingServices initialized successfully")
            
        except Exception as e:
            self.logger.error(f"Error initializing CoachingServices: {e}")
            raise
    
    def analyze_and_coach(self, video_data: str, imu_data: str, player_id: str, session_id: str) -> Dict[str, Any]:
        """
        Complete analysis and coaching workflow.
        
        Args:
            video_data: Video data for analysis
            imu_data: IMU sensor data
            player_id: Player identifier
            session_id: Session identifier
            
        Returns:
            Complete coaching analysis results
        """
        try:
            # Step 1: Analyze posture
            posture_analysis = self.posture_processor.analyze_session(
                video_data=video_data,
                imu_data=imu_data,
                session_id=session_id
            )
            
            # Step 2: Generate coaching feedback
            from coaching.virtual_coach import CoachingContext
            context = CoachingContext(
                player_id=player_id,
                session_id=session_id,
                player_skill_level="intermediate"  # Default, could be retrieved from database
            )
            
            coaching_feedback = self.virtual_coach.generate_session_feedback(
                posture_analysis, context
            )
            
            # Step 3: Generate coaching insights
            coaching_insights = self.coaching_service.generate_insights(
                posture_analysis, player_id
            )
            
            # Step 4: Get personalized recommendations
            recommendations = self.coaching_service.get_personalized_recommendations(
                posture_analysis
            )
            
            # Combine all results
            result = {
                'posture_analysis': posture_analysis,
                'coaching_feedback': coaching_feedback,
                'coaching_insights': coaching_insights,
                'recommendations': recommendations,
                'session_id': session_id,
                'player_id': player_id,
                'timestamp': datetime.utcnow().isoformat()
            }
            
            self.logger.info(f"Complete coaching analysis completed for {player_id}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error in analyze_and_coach: {e}")
            return {
                'error': f"Analysis failed: {str(e)}",
                'session_id': session_id,
                'player_id': player_id,
                'timestamp': datetime.utcnow().isoformat()
            }
    
    def health_check(self) -> Dict[str, Any]:
        """Check health of all coaching services."""
        try:
            components = {}
            
            # Check each component
            components['posture_processor'] = self.posture_processor.health_check()
            components['virtual_coach'] = self.virtual_coach.health_check()
            components['report_generator'] = self.report_generator.health_check()
            components['coaching_service'] = self.coaching_service.health_check()
            
            # Overall status
            all_healthy = all(
                comp.get('status') == 'healthy' 
                for comp in components.values()
            )
            
            return {
                'status': 'healthy' if all_healthy else 'degraded',
                'service': 'CoachingServices',
                'components': components,
                'timestamp': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                'status': 'unhealthy',
                'service': 'CoachingServices',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }