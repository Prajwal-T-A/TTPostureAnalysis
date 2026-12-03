"""
ReportGenerator for creating comprehensive coaching reports.
Implements data aggregation, progress tracking, and chart generation.
"""

import sqlite3
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import json
import base64
import io
import logging
from enum import Enum

logger = logging.getLogger(__name__)

class ReportType(Enum):
    PLAYER_PROGRESS = "player_progress"
    SESSION_SUMMARY = "session_summary"

class TimePeriod(Enum):
    LAST_WEEK = "last_week"
    LAST_MONTH = "last_month"
    LAST_3_MONTHS = "last_3_months"
    ALL_TIME = "all_time"
    CUSTOM = "custom"
    CURRENT_SESSION = "current_session"

@dataclass
class ProgressMetric:
    metric_name: str
    current_value: float
    previous_value: float
    change_percentage: float
    trend: str

@dataclass
class ActionableInsight:
    category: str
    insight: str
    recommendation: str
    priority: int
    confidence: float

@dataclass
class CoachingReport:
    report_id: str
    player_id: str
    report_type: ReportType
    time_period: str
    generated_at: datetime
    overall_score: float
    progress_metrics: List[ProgressMetric]
    key_insights: List[ActionableInsight]
    charts: Dict[str, str]
    summary: str
    recommendations: List[str]

class ReportGenerator:
    def __init__(self, db_path: str = "coaching_data.db"):
        self.db_path = db_path
        self.chart_style = {
            'figure_size': (10, 6),
            'dpi': 100,
            'color_palette': ['#2E86AB', '#A23B72', '#F18F01'],
            'background_color': '#FFFFFF'
        }
        logger.info("ReportGenerator initialized")

    def compile_player_report(self, player_id: str, time_period: TimePeriod, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> CoachingReport:
        try:
            date_range = self._get_date_range(time_period, start_date, end_date)
            session_data = self._fetch_player_sessions(player_id, date_range)
            
            if not session_data:
                return self._create_empty_report(player_id, time_period, "No session data found")
            
            progress_metrics = self._calculate_progress_metrics(session_data, date_range)
            insights = self._generate_insights(session_data, progress_metrics)
            charts = self._create_progress_charts(session_data, player_id)
            overall_score = self._calculate_overall_score(session_data)
            summary = self._generate_report_summary(session_data, progress_metrics, insights)
            recommendations = self._generate_recommendations(insights, progress_metrics)
            
            report = CoachingReport(
                report_id=f"report_{player_id}_{int(datetime.now().timestamp())}",
                player_id=player_id,
                report_type=ReportType.PLAYER_PROGRESS,
                time_period=f"{time_period.value}_{date_range[0].strftime('%Y%m%d')}_{date_range[1].strftime('%Y%m%d')}",
                generated_at=datetime.now(),
                overall_score=overall_score,
                progress_metrics=progress_metrics,
                key_insights=insights,
                charts=charts,
                summary=summary,
                recommendations=recommendations
            )
            
            self._save_report(report)
            return report
            
        except Exception as e:
            logger.error(f"Error compiling player report: {e}")
            return self._create_empty_report(player_id, time_period, f"Error: {str(e)}")

    def _get_date_range(self, time_period: TimePeriod, start_date: Optional[datetime] = None, end_date: Optional[datetime] = None) -> Tuple[datetime, datetime]:
        end_date = end_date or datetime.now()
        
        if time_period == TimePeriod.LAST_WEEK:
            start_date = end_date - timedelta(days=7)
        elif time_period == TimePeriod.LAST_MONTH:
            start_date = end_date - timedelta(days=30)
        elif time_period == TimePeriod.LAST_3_MONTHS:
            start_date = end_date - timedelta(days=90)
        elif time_period == TimePeriod.ALL_TIME:
            start_date = datetime(2020, 1, 1)
        elif time_period == TimePeriod.CURRENT_SESSION:
            start_date = end_date  # For current session, start and end are the same
        elif time_period == TimePeriod.CUSTOM:
            if not start_date:
                start_date = end_date - timedelta(days=30)
        
        return start_date, end_date

    def _fetch_player_sessions(self, player_id: str, date_range: Tuple[datetime, datetime]) -> List[Dict[str, Any]]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            query = """
                SELECT ps.*, ci.insight_data, ci.insight_type
                FROM posture_sessions ps
                LEFT JOIN coaching_insights ci ON ps.id = ci.session_id
                WHERE ps.player_id = ? AND ps.session_date BETWEEN ? AND ?
                ORDER BY ps.session_date ASC
            """
            
            cursor.execute(query, (player_id, date_range[0], date_range[1]))
            rows = cursor.fetchall()
            
            columns = [desc[0] for desc in cursor.description]
            sessions = []
            
            for row in rows:
                session_dict = dict(zip(columns, row))
                
                if session_dict.get('model_predictions'):
                    try:
                        session_dict['model_predictions'] = json.loads(session_dict['model_predictions'])
                    except json.JSONDecodeError:
                        session_dict['model_predictions'] = {}
                
                if session_dict.get('analysis_summary'):
                    try:
                        session_dict['analysis_summary'] = json.loads(session_dict['analysis_summary'])
                    except json.JSONDecodeError:
                        session_dict['analysis_summary'] = {}
                
                sessions.append(session_dict)
            
            conn.close()
            return sessions
            
        except Exception as e:
            logger.error(f"Error fetching player sessions: {e}")
            return []

    def _calculate_progress_metrics(self, session_data: List[Dict[str, Any]], date_range: Tuple[datetime, datetime]) -> List[ProgressMetric]:
        if not session_data:
            return []
        
        metrics = []
        
        try:
            mid_point = max(1, len(session_data) // 2)
            first_half = session_data[:mid_point]
            second_half = session_data[mid_point:]
            
            first_half_accuracy = self._calculate_average_accuracy(first_half)
            second_half_accuracy = self._calculate_average_accuracy(second_half)
            
            if first_half_accuracy > 0:
                accuracy_change = ((second_half_accuracy - first_half_accuracy) / first_half_accuracy) * 100
                accuracy_trend = "improving" if accuracy_change > 5 else "declining" if accuracy_change < -5 else "stable"
                
                metrics.append(ProgressMetric(
                    metric_name="Posture Accuracy",
                    current_value=second_half_accuracy,
                    previous_value=first_half_accuracy,
                    change_percentage=accuracy_change,
                    trend=accuracy_trend
                ))
            
            days_in_period = (date_range[1] - date_range[0]).days
            sessions_per_week = (len(session_data) / days_in_period) * 7 if days_in_period > 0 else 0
            
            metrics.append(ProgressMetric(
                metric_name="Training Frequency",
                current_value=sessions_per_week,
                previous_value=0,
                change_percentage=0,
                trend="stable"
            ))
            
            return metrics
            
        except Exception as e:
            logger.error(f"Error calculating progress metrics: {e}")
            return []

    def _calculate_average_accuracy(self, sessions: List[Dict[str, Any]]) -> float:
        if not sessions:
            return 0.0
        
        total_accuracy = 0.0
        count = 0
        
        for session in sessions:
            analysis = session.get('analysis_summary', {})
            if isinstance(analysis, dict) and 'average_accuracy' in analysis:
                total_accuracy += analysis['average_accuracy']
                count += 1
            elif session.get('model_predictions'):
                predictions = session['model_predictions']
                if isinstance(predictions, dict) and 'model_prediction' in predictions:
                    total_accuracy += predictions['model_prediction']
                    count += 1
        
        return total_accuracy / count if count > 0 else 0.0

    def _generate_insights(self, session_data: List[Dict[str, Any]], progress_metrics: List[ProgressMetric]) -> List[ActionableInsight]:
        insights = []
        
        try:
            accuracy_metric = next((m for m in progress_metrics if m.metric_name == "Posture Accuracy"), None)
            if accuracy_metric:
                if accuracy_metric.trend == "improving" and accuracy_metric.change_percentage > 10:
                    insights.append(ActionableInsight(
                        category="Performance",
                        insight=f"Posture accuracy has improved by {accuracy_metric.change_percentage:.1f}%",
                        recommendation="Continue current training approach and gradually increase difficulty",
                        priority=1,
                        confidence=0.9
                    ))
                elif accuracy_metric.trend == "declining" and accuracy_metric.change_percentage < -10:
                    insights.append(ActionableInsight(
                        category="Performance",
                        insight=f"Posture accuracy has declined by {abs(accuracy_metric.change_percentage):.1f}%",
                        recommendation="Review fundamental techniques and consider additional coaching support",
                        priority=1,
                        confidence=0.9
                    ))
            
            return insights
            
        except Exception as e:
            logger.error(f"Error generating insights: {e}")
            return []

    def _create_progress_charts(self, session_data: List[Dict[str, Any]], player_id: str) -> Dict[str, str]:
        charts = {}
        
        try:
            accuracy_chart = self._create_accuracy_trend_chart(session_data)
            if accuracy_chart:
                charts["accuracy_trend"] = accuracy_chart
            
            return charts
            
        except Exception as e:
            logger.error(f"Error creating charts: {e}")
            return {}

    def _create_accuracy_trend_chart(self, session_data: List[Dict[str, Any]]) -> Optional[str]:
        if not session_data:
            return None
        
        try:
            dates = []
            accuracies = []
            
            for session in session_data:
                session_date = session.get('session_date')
                if session_date:
                    if isinstance(session_date, str):
                        session_date = datetime.fromisoformat(session_date.replace('Z', '+00:00'))
                    dates.append(session_date)
                    
                    analysis = session.get('analysis_summary', {})
                    if isinstance(analysis, dict) and 'average_accuracy' in analysis:
                        accuracies.append(analysis['average_accuracy'])
                    else:
                        accuracies.append(0.5)
            
            if not dates or not accuracies:
                return None
            
            fig, ax = plt.subplots(figsize=self.chart_style['figure_size'], dpi=self.chart_style['dpi'])
            
            ax.plot(dates, accuracies, color=self.chart_style['color_palette'][0], linewidth=2, marker='o', markersize=4)
            ax.fill_between(dates, accuracies, alpha=0.3, color=self.chart_style['color_palette'][0])
            
            ax.set_title('Posture Accuracy Trend Over Time', fontsize=14, fontweight='bold', pad=20)
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Accuracy Score', fontsize=12)
            ax.set_ylim(0, 1)
            
            if len(dates) > 1:
                ax.xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
                plt.xticks(rotation=45)
            
            plt.tight_layout()
            
            buffer = io.BytesIO()
            plt.savefig(buffer, format='png', bbox_inches='tight', facecolor=self.chart_style['background_color'])
            buffer.seek(0)
            chart_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close(fig)
            
            return chart_base64
            
        except Exception as e:
            logger.error(f"Error creating accuracy trend chart: {e}")
            return None

    def _calculate_overall_score(self, session_data: List[Dict[str, Any]]) -> float:
        if not session_data:
            return 0.0
        
        try:
            accuracy = self._calculate_average_accuracy(session_data)
            frequency = min(1.0, len(session_data) / 20)
            overall_score = (accuracy * 0.8) + (frequency * 0.2)
            return min(1.0, max(0.0, overall_score))
            
        except Exception as e:
            logger.error(f"Error calculating overall score: {e}")
            return 0.0

    def _generate_report_summary(self, session_data: List[Dict[str, Any]], progress_metrics: List[ProgressMetric], insights: List[ActionableInsight]) -> str:
        try:
            num_sessions = len(session_data)
            avg_accuracy = self._calculate_average_accuracy(session_data)
            
            summary = f"Analysis of {num_sessions} training sessions with an average posture accuracy of {avg_accuracy:.1%}."
            
            if avg_accuracy >= 0.8:
                summary += " Overall performance is excellent with consistent technique."
            elif avg_accuracy >= 0.6:
                summary += " Good progress with room for refinement in specific areas."
            else:
                summary += " Significant improvement opportunities identified."
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating summary: {e}")
            return "Report summary could not be generated."

    def _generate_recommendations(self, insights: List[ActionableInsight], progress_metrics: List[ProgressMetric]) -> List[str]:
        recommendations = []
        
        try:
            high_priority = [i for i in insights if i.priority == 1]
            for insight in high_priority[:3]:
                recommendations.append(insight.recommendation)
            
            if not recommendations:
                recommendations.extend([
                    "Continue regular practice sessions to maintain current progress.",
                    "Consider video analysis to identify subtle technique improvements.",
                    "Track progress weekly to monitor improvement trends."
                ])
            
            return recommendations[:5]
            
        except Exception as e:
            logger.error(f"Error generating recommendations: {e}")
            return ["Consult with a coach for personalized guidance."]

    def _create_empty_report(self, player_id: str, time_period: TimePeriod, reason: str) -> CoachingReport:
        return CoachingReport(
            report_id=f"empty_report_{player_id}_{int(datetime.now().timestamp())}",
            player_id=player_id,
            report_type=ReportType.PLAYER_PROGRESS,
            time_period=time_period.value,
            generated_at=datetime.now(),
            overall_score=0.0,
            progress_metrics=[],
            key_insights=[],
            charts={},
            summary=f"No report data available: {reason}",
            recommendations=["Start training sessions to generate progress reports."]
        )

    def _save_report(self, report: CoachingReport) -> None:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            report_data = {
                'report_id': report.report_id,
                'player_id': report.player_id,
                'report_type': report.report_type.value,
                'time_period': report.time_period,
                'generated_at': report.generated_at.isoformat(),
                'overall_score': report.overall_score,
                'progress_metrics': [asdict(m) for m in report.progress_metrics],
                'key_insights': [asdict(i) for i in report.key_insights],
                'charts': report.charts,
                'summary': report.summary,
                'recommendations': report.recommendations
            }
            
            cursor.execute("""
                INSERT INTO generated_reports (id, player_id, report_period, report_content, generated_at)
                VALUES (?, ?, ?, ?, ?)
            """, (
                report.report_id,
                report.player_id,
                report.time_period,
                json.dumps(report_data),
                report.generated_at
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            logger.error(f"Error saving report: {e}")

    def compile_video_analysis_report(self, player_id: str, analysis_data: Dict[str, Any], video_filename: str, time_period: TimePeriod, opponent_session_id: Optional[str] = None) -> CoachingReport:
        """
        Generate a report based on video analysis data using AI insights from Ollama.
        Optionally includes opponent analysis for strategic recommendations.
        """
        try:
            from .virtual_coach import VirtualCoach
            from .database import CoachingDatabase
            from .opponent_analyzer import OpponentAnalyzer
            
            # Initialize services
            virtual_coach = VirtualCoach()
            coaching_db = CoachingDatabase()
            opponent_analyzer = OpponentAnalyzer()
            
            # Get opponent analysis if provided
            opponent_analysis = None
            comparison_data = None
            if opponent_session_id:
                opponent_analysis = coaching_db.get_opponent_analysis(opponent_session_id)
                if opponent_analysis:
                    # Create player analysis for comparison
                    from posture_analysis_processor import PostureAnalysis
                    player_analysis = PostureAnalysis(
                        session_id=analysis_data.get('technical_details', {}).get('session_id', ''),
                        timestamp=datetime.now(),
                        model_prediction=analysis_data.get('posture_score', 0.5),
                        confidence_score=analysis_data.get('confidence', 0.0),
                        frame_sequence=None
                    )
                    comparison_data = opponent_analyzer.compare_playing_styles(player_analysis, opponent_analysis)
            
            # Extract key metrics from analysis data
            posture_score = analysis_data.get('posture_score', 0.0)
            confidence = analysis_data.get('confidence', 0.0)
            frame_count = analysis_data.get('frame_count', 0)
            analysis_summary = analysis_data.get('summary', 'Video analysis completed')
            
            # Create progress metrics based on analysis
            progress_metrics = [
                ProgressMetric(
                    metric_name="Posture Score",
                    current_value=posture_score,
                    previous_value=0.0,
                    change_percentage=0.0,
                    trend="current_session"
                ),
                ProgressMetric(
                    metric_name="Analysis Confidence",
                    current_value=confidence,
                    previous_value=0.0,
                    change_percentage=0.0,
                    trend="current_session"
                )
            ]
            
            # Generate AI insights using Ollama
            model_info = analysis_data.get('technical_details', {})
            model_predictions = analysis_data.get('model_predictions', {})
            
            # Build AI prompt with optional opponent analysis
            opponent_section = ""
            if opponent_analysis and comparison_data:
                opponent_section = f"""
            
            OPPONENT ANALYSIS AVAILABLE:
            - Opponent: {opponent_analysis.opponent_name}
            - Opponent Posture Score: {opponent_analysis.posture_accuracy:.1%}
            - Opponent Weaknesses: {', '.join(comparison_data.opponent_weaknesses)}
            - Your Tactical Advantages: {', '.join(comparison_data.tactical_advantages)}
            - Strategic Recommendations: {', '.join(comparison_data.recommended_strategies[:3])}
            """
            
            ai_prompt = f"""
            Analyze this table tennis video analysis data and provide detailed coaching insights:
            
            VIDEO ANALYSIS RESULTS:
            - Video: {video_filename}
            - Posture Score: {posture_score:.1%} (AI Model Prediction)
            - Analysis Confidence: {confidence:.1%}
            - Frames Analyzed: {frame_count}
            - Model Used: {model_info.get('model_used', 'best_checkpoint.pt')}
            
            TECHNICAL DETAILS:
            - Overall Assessment: {analysis_summary}
            - Model Prediction: {model_predictions.get('model_prediction', posture_score)}
            - Session ID: {model_info.get('session_id', 'N/A')}
            {opponent_section}
            
            As an expert table tennis coach, please provide:
            
            1. TECHNIQUE ANALYSIS:
            - What does this posture score indicate about the player's current skill level?
            - Key strengths observed in the analysis
            - Primary areas needing improvement
            
            2. SPECIFIC RECOMMENDATIONS:
            - 3-5 actionable training recommendations
            - Drill suggestions based on the analysis
            - Focus areas for next practice sessions
            
            3. PROGRESS PATHWAY:
            - Short-term goals (next 2 weeks)
            - Medium-term objectives (next month)
            - What to expect with consistent practice
            
            {"4. STRATEGIC ANALYSIS (vs " + opponent_analysis.opponent_name + "):" if opponent_analysis else ""}
            {f"- How to exploit opponent's weaknesses: {', '.join(comparison_data.opponent_weaknesses)}" if comparison_data else ""}
            {f"- Key tactical advantages to leverage: {', '.join(comparison_data.tactical_advantages)}" if comparison_data else ""}
            {f"- Match preparation focus: {', '.join(comparison_data.recommended_strategies[:2])}" if comparison_data else ""}
            
            Please be specific, encouraging, and provide practical advice that a player can immediately implement.
            """
            
            try:
                ai_response = virtual_coach.get_coaching_advice(ai_prompt, player_id)
                ai_insights_text = ai_response.get('response', 'AI analysis not available')
            except Exception as e:
                logger.warning(f"Failed to get AI insights: {e}")
                ai_insights_text = "AI analysis temporarily unavailable. Manual analysis completed."
            
            # Parse AI response into structured insights
            insights = self._parse_ai_insights(ai_insights_text, posture_score)
            
            # Generate recommendations from AI insights
            recommendations = self._extract_recommendations_from_ai(ai_insights_text)
            
            # Create personalized summary combining analysis data and AI insights
            performance_level = (
                "Excellent technique demonstrated" if posture_score > 0.8 else
                "Good technique with room for refinement" if posture_score > 0.6 else
                "Developing technique with clear improvement opportunities" if posture_score > 0.4 else
                "Foundational technique needs attention"
            )
            
            confidence_assessment = (
                "High confidence analysis" if confidence > 0.8 else
                "Good confidence analysis" if confidence > 0.6 else
                "Moderate confidence analysis" if confidence > 0.4 else
                "Lower confidence - consider better lighting/positioning"
            )
            
            # Build opponent analysis section for summary
            opponent_summary = ""
            if opponent_analysis and comparison_data:
                opponent_summary = f"""

OPPONENT ANALYSIS SUMMARY:
Opponent: {opponent_analysis.opponent_name} (Posture Score: {opponent_analysis.posture_accuracy:.1%})
Key Weaknesses Identified: {len(comparison_data.opponent_weaknesses)} areas
Your Tactical Advantages: {len(comparison_data.tactical_advantages)} opportunities
Strategic Focus: {comparison_data.recommended_strategies[0] if comparison_data.recommended_strategies else 'Maintain consistent pressure'}"""

            summary = f"""PERSONALIZED VIDEO ANALYSIS REPORT

Video: {video_filename}
Analysis Date: {datetime.now().strftime('%B %d, %Y at %I:%M %p')}
Model: best_checkpoint.pt (Advanced AI Posture Analysis)

PERFORMANCE OVERVIEW:
Your posture score of {posture_score:.1%} indicates {performance_level.lower()}. The AI model analyzed {frame_count} frames with {confidence_assessment.lower()}.

KEY FINDINGS:
{ai_insights_text[:300] if len(ai_insights_text) > 300 else ai_insights_text}

OVERALL ASSESSMENT:
{performance_level}. {'Continue your excellent form and focus on advanced techniques.' if posture_score > 0.8 else 'You show good fundamentals - focus on consistency and the specific areas highlighted below.' if posture_score > 0.6 else 'Great potential identified - the recommendations below will help you improve significantly with focused practice.'}
{opponent_summary}"""
            
            # Calculate overall score
            overall_score = (posture_score * 0.7) + (confidence * 0.3)
            
            report = CoachingReport(
                report_id=f"video_report_{player_id}_{int(datetime.now().timestamp())}",
                player_id=player_id,
                report_type=ReportType.SESSION_SUMMARY,
                time_period=f"video_analysis_{datetime.now().strftime('%Y%m%d')}",
                generated_at=datetime.now(),
                overall_score=overall_score,
                progress_metrics=progress_metrics,
                key_insights=insights,
                charts={},  # No charts for single video analysis
                summary=summary,
                recommendations=recommendations
            )
            
            # Add video-specific data to the report
            report.video_filename = video_filename
            report.posture_analysis = f"Posture score: {posture_score:.1%}, Confidence: {confidence:.1%}"
            
            self._save_report(report)
            return report
            
        except Exception as e:
            logger.error(f"Error compiling video analysis report: {e}")
            return self._create_empty_report(player_id, time_period, f"Video analysis error: {str(e)}")

    def _parse_ai_insights(self, ai_text: str, posture_score: float) -> List[ActionableInsight]:
        """Parse AI response into structured insights."""
        insights = []
        
        try:
            # Create insights based on posture score and AI text
            if posture_score > 0.8:
                insights.append(ActionableInsight(
                    category="Performance",
                    insight="Excellent posture and technique demonstrated",
                    recommendation="Maintain current form and consider advanced techniques",
                    priority=2,
                    confidence=0.9
                ))
            elif posture_score > 0.6:
                insights.append(ActionableInsight(
                    category="Technique",
                    insight="Good posture with room for refinement",
                    recommendation="Focus on consistency and minor adjustments",
                    priority=1,
                    confidence=0.8
                ))
            else:
                insights.append(ActionableInsight(
                    category="Fundamentals",
                    insight="Posture needs significant improvement",
                    recommendation="Work on basic stance and body positioning",
                    priority=1,
                    confidence=0.9
                ))
            
            # Add AI-specific insight
            insights.append(ActionableInsight(
                category="AI Analysis",
                insight="Comprehensive video analysis completed",
                recommendation="Review detailed feedback and practice recommendations",
                priority=2,
                confidence=0.8
            ))
            
            return insights
            
        except Exception as e:
            logger.error(f"Error parsing AI insights: {e}")
            return []

    def _extract_recommendations_from_ai(self, ai_text: str) -> List[str]:
        """Extract actionable recommendations from AI response."""
        try:
            # Default recommendations based on common coaching advice
            recommendations = [
                "Review the video analysis results and focus on highlighted areas",
                "Practice the specific techniques mentioned in the AI assessment",
                "Record another video after implementing suggested improvements",
                "Consider working with a coach for personalized guidance",
                "Maintain consistent practice schedule for continued improvement"
            ]
            
            # Try to extract specific recommendations from AI text
            if "recommend" in ai_text.lower():
                lines = ai_text.split('\n')
                ai_recommendations = [line.strip() for line in lines if 'recommend' in line.lower()]
                if ai_recommendations:
                    recommendations = ai_recommendations[:3] + recommendations[3:]
            
            return recommendations[:5]  # Limit to 5 recommendations
            
        except Exception as e:
            logger.error(f"Error extracting recommendations: {e}")
            return ["Consult with a coach for personalized guidance."]

    def health_check(self) -> Dict[str, Any]:
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM posture_sessions")
            session_count = cursor.fetchone()[0]
            conn.close()
            
            return {
                'status': 'healthy',
                'service': 'ReportGenerator',
                'database_path': self.db_path,
                'total_sessions': session_count,
                'timestamp': datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                'status': 'unhealthy',
                'service': 'ReportGenerator',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }