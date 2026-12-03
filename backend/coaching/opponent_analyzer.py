"""
Opponent analysis module for strategic recommendations.
Analyzes opponent videos and generates strategic insights.
"""

import os
import torch
import numpy as np
import cv2
import mediapipe as mp
import time
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import pandas as pd

from posture_analysis_processor import PostureAnalysisProcessor, PostureAnalysis, ErrorPattern, ErrorType


@dataclass
class OpponentAnalysis:
    """Analysis results for an opponent's playing style"""
    opponent_name: str
    posture_accuracy: float
    common_errors: List[ErrorPattern]
    playing_characteristics: Dict[str, float]
    analysis_timestamp: datetime
    video_file: str
    total_frames: int


@dataclass
class Comparison:
    """Comparison between player and opponent"""
    player_strengths: List[str]
    opponent_weaknesses: List[str]
    tactical_advantages: List[str]
    recommended_strategies: List[str]


@dataclass
class StrategyTip:
    """Strategic recommendation for match play"""
    category: str  # 'positioning', 'shot_selection', 'game_plan'
    tip: str
    priority: str  # 'high', 'medium', 'low'
    explanation: str


class OpponentAnalyzer:
    """Analyzes opponent videos and generates strategic recommendations"""
    
    def __init__(self):
        self.posture_processor = PostureAnalysisProcessor()
        self.mp_pose = mp.solutions.pose.Pose(
            static_image_mode=False,
            model_complexity=1,
            enable_segmentation=False,
            min_detection_confidence=0.5
        )
        
    def analyze_opponent_video(self, video_path: str, imu_data_path: Optional[str] = None, 
                             opponent_name: str = "Opponent", model_type: str = "backhand") -> OpponentAnalysis:
        """
        Analyze opponent video using existing posture analysis pipeline
        
        Args:
            video_path: Path to opponent's video file
            imu_data_path: Optional path to IMU data (can be None for video-only analysis)
            opponent_name: Name identifier for the opponent
            model_type: Either "backhand" or "fronthand" to specify which model to use
            
        Returns:
            OpponentAnalysis with playing style insights
        """
        try:
            # Process video through existing pipeline
            if imu_data_path and os.path.exists(imu_data_path):
                # Use full multimodal analysis if IMU data available
                analysis_results = self.posture_processor.analyze_video_with_imu(
                    video_path, imu_data_path
                )
            else:
                # Video-only analysis
                analysis_results = self._analyze_video_only(video_path, model_type)
            
            # Extract opponent characteristics
            playing_characteristics = self._extract_playing_characteristics(analysis_results)
            
            # Identify common error patterns
            common_errors = self.posture_processor.identify_error_patterns(analysis_results)
            
            # Calculate overall accuracy
            accuracies = [result.model_prediction for result in analysis_results]
            overall_accuracy = np.mean(accuracies) if accuracies else 0.0
            
            return OpponentAnalysis(
                opponent_name=opponent_name,
                posture_accuracy=overall_accuracy,
                common_errors=common_errors,
                playing_characteristics=playing_characteristics,
                analysis_timestamp=datetime.now(),
                video_file=video_path,
                total_frames=len(analysis_results)
            )
            
        except Exception as e:
            print(f"Error analyzing opponent video: {e}")
            raise e
    
    def _analyze_video_only(self, video_path: str, model_type: str = "backhand") -> List[PostureAnalysis]:
        """Analyze video without IMU data using MediaPipe pose estimation and AI models"""
        results = []
        
        print(f"🎥 Starting video analysis for: {video_path}")
        print(f"🤖 Using model type: {model_type}")
        
        # Try multiple video opening methods for robustness
        cap = None
        for attempt in range(3):
            try:
                cap = cv2.VideoCapture(video_path)
                if cap.isOpened():
                    break
                cap.release()
                time.sleep(0.1)  # Brief pause between attempts
            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {e}")
        
        if not cap or not cap.isOpened():
            print(f"❌ Could not open video file: {video_path}")
            raise ValueError(f"Could not open video file: {video_path}")
        
        # Get video properties
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration_seconds = total_frames / fps if fps > 0 else 0
        print(f"📹 Video info: {total_frames} frames at {fps:.1f} FPS ({duration_seconds:.1f} seconds)")
        
        # Validate video has sufficient frames for analysis
        if total_frames < 80:
            cap.release()
            raise ValueError(f"Video too short: {total_frames} frames ({duration_seconds:.1f}s) - Need minimum 8+ seconds of video showing opponent performing table tennis strokes")
        
        frame_count = 0
        pose_sequences = []
        successful_frames = 0
        processed_sequences = 0
        
        print("🔍 Processing frames with MediaPipe pose detection...")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
                
            try:
                # Extract pose using MediaPipe
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                pose_results = self.mp_pose.process(frame_rgb)
                
                if pose_results.pose_landmarks:
                    # Extract 33 keypoints (x, y, z, visibility) = 132 features
                    pose_data = []
                    for landmark in pose_results.pose_landmarks.landmark:
                        pose_data.extend([landmark.x, landmark.y, landmark.z, landmark.visibility])
                    
                    # Pad with zeros for missing IMU data (10 channels)
                    imu_data = [0.0] * 10
                    combined_data = pose_data + imu_data  # 142 features total
                    pose_sequences.append(combined_data)
                    successful_frames += 1
                    
                    # Log first successful detection
                    if successful_frames == 1:
                        print(f"✅ First pose detected at frame {frame_count}")
                else:
                    # If no pose detected, pad with zeros to maintain sequence
                    zero_data = [0.0] * 142
                    pose_sequences.append(zero_data)
                    
                    # Log pose detection issues for first few frames
                    if frame_count <= 5:
                        print(f"⚠️ No pose detected in frame {frame_count}")
                
                frame_count += 1
                
                # Process in chunks of 80 frames (model requirement)
                if len(pose_sequences) == 80:
                    try:
                        # Create analysis result for this sequence using specified model
                        sequence_array = np.array(pose_sequences)
                        
                        print(f"🧠 Analyzing sequence {processed_sequences + 1} with AI model...")
                        
                        # Use the posture processor with the specified model type
                        analysis = self.posture_processor.analyze_with_model(
                            input_data=sequence_array,
                            model_type=model_type,
                            session_id=f"opponent_{model_type}_{processed_sequences}"
                        )
                        
                        results.append(analysis)
                        processed_sequences += 1
                        print(f"✅ Sequence {processed_sequences} analyzed - Prediction: {analysis.model_prediction:.3f}")
                        
                    except Exception as e:
                        print(f"⚠️ Error analyzing sequence {processed_sequences}: {e}")
                        # Skip this sequence - don't create fallback analysis
                        processed_sequences += 1
                    
                    pose_sequences = []  # Reset for next sequence
                    
            except Exception as e:
                print(f"⚠️ Error processing frame {frame_count}: {e}")
                frame_count += 1
                continue
        
        cap.release()
        
        print(f"📊 Analysis complete:")
        print(f"   - Total frames processed: {frame_count}")
        print(f"   - Successful pose detections: {successful_frames}")
        print(f"   - AI model sequences analyzed: {processed_sequences}")
        print(f"   - Success rate: {(successful_frames/frame_count*100):.1f}%" if frame_count > 0 else "   - Success rate: 0%")
        
        # Require minimum successful analysis sequences
        if not results:
            raise ValueError("No valid sequences processed from video - insufficient pose detection or model analysis failures")
        
        if len(results) < 3:
            raise ValueError(f"Insufficient analysis data: only {len(results)} sequences analyzed (minimum 3 required)")
        
        # Require minimum pose detection success rate
        if frame_count > 0:
            success_rate = (successful_frames / frame_count) * 100
            if success_rate < 30.0:
                raise ValueError(f"Poor pose detection: {success_rate:.1f}% detection rate. Ensure opponent is clearly visible, well-lit, and performing table tennis movements in the video")
        
        print(f"✅ Real video analysis completed with {len(results)} sequences")
        return results
    

    
    def _extract_playing_characteristics(self, analysis_results: List[PostureAnalysis]) -> Dict[str, float]:
        """Extract detailed playing style characteristics from analysis results"""
        if not analysis_results:
            return {
                'consistency': 0.5,
                'average_accuracy': 0.5,
                'posture_stability': 0.5,
                'technique_variation': 0.3,
                'pressure_resistance': 0.6,
                'fatigue_factor': 0.7,
                'error_recovery': 0.5
            }
        
        characteristics = {}
        predictions = [result.model_prediction for result in analysis_results]
        confidences = [result.confidence_score for result in analysis_results]
        
        # Core performance metrics
        characteristics['consistency'] = max(0.0, 1.0 - np.std(predictions))
        characteristics['average_accuracy'] = np.mean(predictions)
        characteristics['confidence_level'] = np.mean(confidences)
        
        # Advanced stability analysis
        characteristics['posture_stability'] = self._calculate_posture_stability(analysis_results)
        characteristics['technique_variation'] = np.std(predictions)
        
        # Performance under pressure analysis
        characteristics['pressure_resistance'] = self._analyze_pressure_resistance(analysis_results)
        
        # Fatigue and endurance analysis
        characteristics['fatigue_factor'] = self._analyze_fatigue_patterns(analysis_results)
        
        # Error recovery capability
        characteristics['error_recovery'] = self._analyze_error_recovery(analysis_results)
        
        # Shot quality distribution
        characteristics.update(self._analyze_shot_quality_distribution(predictions))
        
        # Temporal performance patterns
        characteristics.update(self._analyze_temporal_patterns(analysis_results))
        
        return characteristics
    
    def _calculate_posture_stability(self, analysis_results: List[PostureAnalysis]) -> float:
        """Calculate how stable the opponent's posture is across frames"""
        if len(analysis_results) < 2:
            return 0.0
        
        stability_scores = []
        for i in range(1, len(analysis_results)):
            prev_frame = analysis_results[i-1].frame_sequence
            curr_frame = analysis_results[i].frame_sequence
            
            # Calculate frame-to-frame variation
            if prev_frame is not None and curr_frame is not None:
                variation = np.mean(np.abs(curr_frame - prev_frame))
                stability_scores.append(1.0 / (1.0 + variation))  # Higher stability = lower variation
        
        return np.mean(stability_scores) if stability_scores else 0.0
    
    def _analyze_pressure_resistance(self, analysis_results: List[PostureAnalysis]) -> float:
        """Analyze how well opponent maintains technique under pressure"""
        if len(analysis_results) < 5:
            return 0.6  # Default moderate resistance
        
        # Simulate pressure scenarios by analyzing technique consistency in different phases
        predictions = [result.model_prediction for result in analysis_results]
        
        # Early phase (first 30% of frames) vs late phase (last 30%)
        early_phase = predictions[:len(predictions)//3]
        late_phase = predictions[-len(predictions)//3:]
        
        if early_phase and late_phase:
            early_avg = np.mean(early_phase)
            late_avg = np.mean(late_phase)
            
            # Higher resistance = smaller performance drop
            resistance = 1.0 - abs(early_avg - late_avg)
            return max(0.0, min(1.0, resistance))
        
        return 0.6
    
    def _analyze_fatigue_patterns(self, analysis_results: List[PostureAnalysis]) -> float:
        """Analyze opponent's fatigue resistance based on performance over time"""
        if len(analysis_results) < 10:
            return 0.7  # Default good endurance
        
        predictions = [result.model_prediction for result in analysis_results]
        
        # Divide into quarters and analyze performance decline
        quarter_size = len(predictions) // 4
        quarters = [
            predictions[i*quarter_size:(i+1)*quarter_size] 
            for i in range(4)
        ]
        
        quarter_averages = [np.mean(q) for q in quarters if q]
        
        if len(quarter_averages) >= 3:
            # Calculate performance decline rate
            decline_rate = (quarter_averages[0] - quarter_averages[-1]) / quarter_averages[0]
            fatigue_resistance = 1.0 - abs(decline_rate)
            return max(0.3, min(1.0, fatigue_resistance))
        
        return 0.7
    
    def _analyze_error_recovery(self, analysis_results: List[PostureAnalysis]) -> float:
        """Analyze how quickly opponent recovers from errors"""
        if len(analysis_results) < 5:
            return 0.5
        
        predictions = [result.model_prediction for result in analysis_results]
        recovery_scores = []
        
        # Find error points (low predictions) and analyze recovery
        for i in range(len(predictions) - 2):
            if predictions[i] < 0.4:  # Error detected
                # Check recovery in next 2 frames
                recovery_frames = predictions[i+1:i+3]
                if recovery_frames:
                    recovery_improvement = np.mean(recovery_frames) - predictions[i]
                    recovery_scores.append(min(1.0, recovery_improvement * 2))
        
        return np.mean(recovery_scores) if recovery_scores else 0.5
    
    def _analyze_shot_quality_distribution(self, predictions: List[float]) -> Dict[str, float]:
        """Analyze distribution of shot quality levels"""
        if not predictions:
            return {}
        
        excellent_shots = sum(1 for p in predictions if p > 0.85) / len(predictions)
        good_shots = sum(1 for p in predictions if 0.65 <= p <= 0.85) / len(predictions)
        average_shots = sum(1 for p in predictions if 0.45 <= p < 0.65) / len(predictions)
        poor_shots = sum(1 for p in predictions if p < 0.45) / len(predictions)
        
        return {
            'excellent_shot_ratio': excellent_shots,
            'good_shot_ratio': good_shots,
            'average_shot_ratio': average_shots,
            'poor_shot_ratio': poor_shots,
            'shot_quality_variance': np.var(predictions)
        }
    
    def _analyze_temporal_patterns(self, analysis_results: List[PostureAnalysis]) -> Dict[str, float]:
        """Analyze performance patterns over time"""
        if len(analysis_results) < 8:
            return {}
        
        predictions = [result.model_prediction for result in analysis_results]
        
        # Analyze performance trends
        x = np.arange(len(predictions))
        trend_slope = np.polyfit(x, predictions, 1)[0]
        
        # Analyze performance volatility
        volatility = np.std(np.diff(predictions))
        
        # Analyze momentum (consecutive good/bad performances)
        momentum_changes = 0
        for i in range(1, len(predictions)):
            if (predictions[i] > 0.6) != (predictions[i-1] > 0.6):
                momentum_changes += 1
        
        momentum_stability = 1.0 - (momentum_changes / len(predictions))
        
        return {
            'performance_trend': trend_slope,  # Positive = improving, Negative = declining
            'performance_volatility': volatility,
            'momentum_stability': momentum_stability,
            'peak_performance': max(predictions),
            'lowest_performance': min(predictions),
            'performance_range': max(predictions) - min(predictions)
        }
    
    def compare_playing_styles(self, player_analysis: PostureAnalysis, 
                             opponent_analysis: OpponentAnalysis) -> Comparison:
        """Compare player and opponent to identify specific tactical advantages"""
        
        player_strengths = []
        opponent_weaknesses = []
        tactical_advantages = []
        
        player_accuracy = player_analysis.model_prediction
        opponent_accuracy = opponent_analysis.posture_accuracy
        opponent_chars = opponent_analysis.playing_characteristics
        
        # Detailed accuracy comparison with specific advantages
        accuracy_diff = player_accuracy - opponent_accuracy
        if accuracy_diff > 0.15:
            player_strengths.append(f"SIGNIFICANT TECHNIQUE ADVANTAGE: Your {player_accuracy:.1%} vs opponent's {opponent_accuracy:.1%} accuracy")
            tactical_advantages.append(f"DOMINATE WITH CONSISTENCY: Your {accuracy_diff:.1%} accuracy advantage means you can win through steady, error-free play")
        elif accuracy_diff > 0.05:
            player_strengths.append(f"MODERATE TECHNIQUE EDGE: {accuracy_diff:.1%} accuracy advantage")
            tactical_advantages.append(f"PRESSURE STRATEGY: Use your superior technique to apply consistent pressure and force opponent errors")
        elif accuracy_diff < -0.1:
            opponent_weaknesses.append(f"OPPONENT'S TECHNIQUE ADVANTAGE: They have {abs(accuracy_diff):.1%} better accuracy")
            tactical_advantages.append(f"TACTICAL COMPENSATION: Use strategic play, placement, and mental pressure to overcome technique gap")
        
        # Detailed error pattern analysis with specific exploitation tactics
        for error in opponent_analysis.common_errors:
            error_type = str(error.pattern_type).replace('ErrorType.', '').replace('_', ' ').title()
            severity_desc = "CRITICAL" if error.severity > 0.7 else "MODERATE" if error.severity > 0.4 else "MINOR"
            
            opponent_weaknesses.append(f"{severity_desc} {error_type}: Occurs {error.frequency} times ({error.severity:.1%} severity)")
            
            # Specific tactical advice for each error type
            if 'consistent_incorrect' in str(error.pattern_type).lower():
                tactical_advantages.append(f"EXPLOIT CONSISTENT FLAW: Attack opponent's {error_type.lower()} with aggressive shots to their weak side")
            elif 'posture_drift' in str(error.pattern_type).lower():
                tactical_advantages.append(f"ENDURANCE STRATEGY: Extend rallies to exploit opponent's declining posture over time")
            elif 'inconsistent' in str(error.pattern_type).lower():
                tactical_advantages.append(f"RHYTHM DISRUPTION: Use pace and spin variations to increase opponent's inconsistency")
            else:
                tactical_advantages.append(f"TARGET WEAKNESS: Focus attacks on opponent's {error_type.lower()} vulnerability")
        
        # Advanced playing characteristics comparison
        if opponent_chars.get('consistency', 1.0) < 0.6:
            consistency_val = opponent_chars.get('consistency', 0.5)
            opponent_weaknesses.append(f"LOW CONSISTENCY: Only {consistency_val:.1%} technique reliability")
            tactical_advantages.append(f"PATIENCE STRATEGY: Maintain steady play - opponent will make {(1-consistency_val)*100:.0f}% more errors than average")
        
        if opponent_chars.get('posture_stability', 1.0) < 0.6:
            stability_val = opponent_chars.get('posture_stability', 0.5)
            opponent_weaknesses.append(f"UNSTABLE POSTURE: Only {stability_val:.1%} balance consistency")
            tactical_advantages.append(f"MOVEMENT ATTACK: Use wide shots and direction changes - opponent loses {(1-stability_val)*100:.0f}% stability when moving")
        
        if opponent_chars.get('pressure_resistance', 1.0) < 0.6:
            pressure_val = opponent_chars.get('pressure_resistance', 0.5)
            opponent_weaknesses.append(f"POOR PRESSURE RESISTANCE: {pressure_val:.1%} performance under stress")
            tactical_advantages.append(f"PRESSURE TACTICS: Apply aggressive pressure at key points - opponent's performance drops {(1-pressure_val)*100:.0f}% under stress")
        
        if opponent_chars.get('fatigue_factor', 1.0) < 0.7:
            fatigue_val = opponent_chars.get('fatigue_factor', 0.6)
            opponent_weaknesses.append(f"FATIGUE VULNERABILITY: {fatigue_val:.1%} endurance rating")
            tactical_advantages.append(f"ENDURANCE STRATEGY: Extend match length - opponent's performance drops {(1-fatigue_val)*100:.0f}% when tired")
        
        # Advanced tactical insights based on shot quality distribution
        if opponent_chars.get('poor_shot_ratio', 0) > 0.2:
            poor_ratio = opponent_chars.get('poor_shot_ratio', 0.2)
            opponent_weaknesses.append(f"HIGH ERROR RATE: {poor_ratio:.1%} of shots are poor quality")
            tactical_advantages.append(f"FORCE ERRORS: Apply pressure to increase opponent's {poor_ratio:.1%} error rate")
        
        # Performance trend analysis
        if opponent_chars.get('performance_trend', 0) < -0.01:
            trend_val = opponent_chars.get('performance_trend', 0)
            opponent_weaknesses.append(f"DECLINING PERFORMANCE: {abs(trend_val):.3f} negative trend over time")
            tactical_advantages.append(f"LATE-MATCH ADVANTAGE: Opponent's performance declines - save energy for later games")
        
        return Comparison(
            player_strengths=player_strengths,
            opponent_weaknesses=opponent_weaknesses,
            tactical_advantages=tactical_advantages,
            recommended_strategies=self._generate_strategic_recommendations(opponent_analysis)
        )
    
    def _generate_strategic_recommendations(self, opponent_analysis: OpponentAnalysis) -> List[str]:
        """Generate highly specific strategic recommendations based on detailed opponent analysis"""
        strategies = []
        
        accuracy = opponent_analysis.posture_accuracy
        chars = opponent_analysis.playing_characteristics
        errors = opponent_analysis.common_errors
        
        # Detailed accuracy-based strategies with specific tactics
        if accuracy < 0.4:
            strategies.extend([
                f"EXPLOIT MAJOR WEAKNESSES: Opponent shows {accuracy:.1%} accuracy - apply aggressive pressure with fast-paced shots to their weaker side",
                f"TARGET POSITIONING ERRORS: Use wide-angle shots to exploit poor court positioning (detected in {len([e for e in errors if 'posture' in e.description.lower()])} error patterns)",
                f"PRESSURE SERVE RETURN: Opponent struggles with basic technique - serve to their backhand corner and follow up with aggressive forehand attacks"
            ])
        elif accuracy < 0.6:
            strategies.extend([
                f"CAPITALIZE ON INCONSISTENCY: Opponent's {accuracy:.1%} accuracy suggests technique breaks down under pressure - extend rallies and vary shot placement",
                f"EXPLOIT TIMING ISSUES: Use pace changes and spin variations to disrupt opponent's rhythm (observed {chars.get('technique_variation', 0.3):.1%} variation in technique)",
                f"TARGET WEAK TRANSITIONS: Attack during opponent's movement between shots - they show instability in {chars.get('posture_stability', 0.5):.1%} of analyzed frames"
            ])
        elif accuracy < 0.75:
            strategies.extend([
                f"PRESSURE UNDER STRESS: Opponent has decent technique ({accuracy:.1%}) but shows {len(errors)} error patterns - apply strategic pressure at key points",
                f"EXPLOIT SUBTLE WEAKNESSES: Use precise placement to corners and short balls to test opponent's movement and positioning",
                f"MENTAL PRESSURE TACTICS: Opponent's technique is solid but inconsistent - use strategic timeouts and pace changes to disrupt confidence"
            ])
        else:
            strategies.extend([
                f"HIGH-LEVEL TACTICAL PLAY: Opponent shows strong technique ({accuracy:.1%}) - focus on strategic positioning and mental game",
                f"FIND MICRO-WEAKNESSES: Look for slight technique variations under extreme pressure - use deceptive shots and unexpected angles",
                f"ENDURANCE STRATEGY: Test opponent's stamina with long rallies - even strong players show {chars.get('consistency', 0.8):.1%} consistency over time"
            ])
        
        # Specific error pattern exploitation with actionable tactics
        error_strategies = {
            'consistent_incorrect_posture': f"STANCE EXPLOITATION: Opponent consistently maintains incorrect posture - attack their off-balance moments with quick direction changes",
            'posture_drift': f"FATIGUE TARGETING: Opponent's posture deteriorates over time - extend points in later games to exploit declining form",
            'inconsistent_form': f"RHYTHM DISRUPTION: Opponent shows inconsistent form - use irregular timing and mixed pace to increase their error rate",
            'timing_issues': f"TEMPO CONTROL: Opponent struggles with timing - use quick serves followed by slow loops to disrupt their rhythm"
        }
        
        for error in errors:
            error_key = error.pattern_type.value if hasattr(error.pattern_type, 'value') else str(error.pattern_type)
            if error_key in error_strategies:
                strategies.append(f"{error_strategies[error_key]} (detected {error.frequency} times with {error.severity:.1%} severity)")
        
        # Playing characteristics with specific tactical advice
        if chars.get('consistency', 1.0) < 0.6:
            strategies.append(f"CONSISTENCY ATTACK: Opponent only maintains {chars.get('consistency', 0.5):.1%} consistency - use steady, deep shots to force errors rather than winners")
        
        if chars.get('posture_stability', 1.0) < 0.65:
            strategies.append(f"MOVEMENT PRESSURE: Opponent shows {chars.get('posture_stability', 0.5):.1%} posture stability - use wide shots and quick direction changes to exploit balance issues")
        
        if chars.get('average_accuracy', 0.5) < 0.55:
            strategies.append(f"PLACEMENT PRECISION: Opponent's accuracy is {chars.get('average_accuracy', 0.5):.1%} - use precise corner shots and force them into difficult positions")
        
        # Advanced tactical recommendations based on frame analysis
        total_frames = opponent_analysis.total_frames
        if total_frames > 0:
            error_rate = len(errors) / total_frames * 100
            if error_rate > 15:
                strategies.append(f"HIGH ERROR RATE EXPLOITATION: Opponent shows errors in {error_rate:.1f}% of analyzed frames - maintain pressure and wait for mistakes")
            elif error_rate > 8:
                strategies.append(f"MODERATE PRESSURE STRATEGY: {error_rate:.1f}% error rate suggests selective pressure points - attack after opponent's weaker shots")
        
        # Ensure we have comprehensive strategies
        if len(strategies) < 4:
            advanced_strategies = [
                f"SERVE STRATEGY: Target opponent's weaker return side based on {accuracy:.1%} accuracy analysis",
                f"RALLY CONTROL: Use {chars.get('consistency', 0.7):.1%} consistency data to determine optimal rally length",
                f"PRESSURE POINTS: Apply maximum pressure during opponent's {len(errors)} identified weak patterns",
                f"ADAPTATION TACTICS: Monitor opponent's {chars.get('technique_variation', 0.3):.1%} variation rate and adjust strategy mid-match"
            ]
            strategies.extend(advanced_strategies[:4-len(strategies)])
        
        return strategies[:6]  # Return top 6 detailed strategies
    
    def generate_strategy_recommendations(self, comparison: Comparison) -> List[StrategyTip]:
        """Generate detailed strategy tips from comparison analysis"""
        tips = []
        
        # High priority tips based on major weaknesses
        for weakness in comparison.opponent_weaknesses:
            if "inconsistent" in weakness.lower():
                tips.append(StrategyTip(
                    category="game_plan",
                    tip="Maintain consistent pressure throughout the match",
                    priority="high",
                    explanation=f"Opponent shows {weakness} - steady pressure will amplify this weakness"
                ))
            
            if "posture" in weakness.lower():
                tips.append(StrategyTip(
                    category="shot_selection",
                    tip="Focus on placement over power",
                    priority="high",
                    explanation=f"Opponent has {weakness} - precise placement will be more effective than power"
                ))
        
        # Medium priority tips based on tactical advantages
        for advantage in comparison.tactical_advantages:
            tips.append(StrategyTip(
                category="positioning",
                tip=advantage,
                priority="medium",
                explanation="Leverage your technical advantage"
            ))
        
        # General strategic recommendations
        for strategy in comparison.recommended_strategies:
            tips.append(StrategyTip(
                category="game_plan",
                tip=strategy,
                priority="medium",
                explanation="Based on opponent analysis patterns"
            ))
        
        return tips