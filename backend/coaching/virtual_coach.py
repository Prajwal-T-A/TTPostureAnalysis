"""
Virtual coaching assistant powered by Ollama for natural language feedback.
"""

import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import ollama
from dataclasses import dataclass

try:
    from coaching_config import OLLAMA_CONFIG
except ImportError:
    OLLAMA_CONFIG = {}

logger = logging.getLogger(__name__)


@dataclass
class CoachingContext:
    """Context information for coaching conversations."""
    player_id: str
    session_id: str
    posture_analysis: Optional[Dict[str, Any]] = None
    error_patterns: Optional[List[Dict[str, Any]]] = None
    conversation_history: Optional[List[Dict[str, str]]] = None
    player_skill_level: str = "intermediate"


class VirtualCoach:
    """
    Virtual coaching assistant using Ollama for natural language processing.
    Provides conversational feedback and coaching advice based on posture analysis.
    """
    
    def __init__(
        self,
        ollama_model: str = OLLAMA_CONFIG.get("model", "qwen3.5:4b"),
        ollama_host: str = OLLAMA_CONFIG.get("base_url", "http://localhost:11434")
    ):
        """
        Initialize the virtual coach with Ollama client.
        
        Args:
            ollama_model: Name of the Ollama model to use
            ollama_host: Ollama server host URL
        """
        self.model = ollama_model
        self.ollama_host = ollama_host
        self.logger = logging.getLogger(__name__)
        
        # Template fallback responses for when Ollama is unavailable
        self.fallback_responses = {
            "connection_error": "I'm having trouble connecting to my AI assistant right now. Here's some general advice: Focus on maintaining a stable stance with your feet shoulder-width apart, keep your paddle at ready position, and maintain good posture throughout your strokes.",
            "timeout_error": "My response is taking longer than expected. Let me give you quick feedback: Based on common table tennis fundamentals, ensure you're keeping your eye on the ball, maintaining proper grip pressure, and following through with your strokes.",
            "model_error": "The AI assistant is temporarily unavailable. Here are some standard recommendations: Practice your basic strokes slowly and focus on consistency. Work on your footwork and positioning. Remember to stay relaxed and maintain good balance.",
            "general_error": "I encountered an issue processing your request. In the meantime, focus on the fundamentals: proper stance, consistent stroke mechanics, and regular practice. Consider working with a human coach for personalized guidance."
        }
        
        # Initialize Ollama client
        try:
            self.client = ollama.Client(host=ollama_host)
            self._test_connection()
        except Exception as e:
            self.logger.warning(f"Failed to initialize Ollama client: {str(e)}")
            self.client = None
    
    def _test_connection(self) -> bool:
        """
        Test connection to Ollama service.
        
        Returns:
            True if connection successful, False otherwise
        """
        try:
            if self.client is None:
                return False
            
            # Try to list models to test connection
            models_response = self.client.list()
            
            # Handle different response formats (dict or ollama ListResponse)
            if isinstance(models_response, dict):
                models_list = models_response.get('models', [])
            elif hasattr(models_response, 'models'):
                models_list = models_response.models
            else:
                models_list = models_response
            
            # Check if our model is available
            available_models = []
            for model in models_list:
                if isinstance(model, dict):
                    # Handle both 'name' and 'model' keys
                    model_name = model.get('name') or model.get('model', '')
                    if model_name:
                        available_models.append(model_name)
                elif hasattr(model, 'model') and model.model:
                    available_models.append(model.model)
                elif isinstance(model, str):
                    available_models.append(model)
            
            self.logger.info(f"Available Ollama models: {available_models}")
            
            # Check if our model is available (allow partial matches)
            model_available = any(self.model in model_name for model_name in available_models)
            
            if not model_available:
                self.logger.warning(f"Model {self.model} not found. Available models: {available_models}")
                # Try to pull the model if it's not available
                try:
                    self.logger.info(f"Attempting to pull model {self.model}")
                    self.client.pull(self.model)
                    self.logger.info(f"Successfully pulled model {self.model}")
                except Exception as pull_error:
                    self.logger.error(f"Failed to pull model {self.model}: {str(pull_error)}")
                    # Don't return False here - the model might still work
                    self.logger.warning("Continuing without model verification")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Ollama connection test failed: {str(e)}")
            return False
    
    def generate_session_feedback(self, posture_analysis: Dict[str, Any], context: Optional[CoachingContext] = None) -> str:
        """
        Generate coaching feedback based on posture analysis results.
        
        Args:
            posture_analysis: Results from PostureAnalysisProcessor
            context: Additional context for personalized feedback
            
        Returns:
            Natural language coaching feedback
        """
        try:
            # Build coaching prompt
            prompt = self._build_session_feedback_prompt(posture_analysis, context)
            
            # Try to get response from Ollama
            if self.client and self._test_connection():
                response = self._query_ollama(prompt)
                if response:
                    self.logger.info("Generated session feedback using Ollama")
                    return response
            
            # Fallback to template response
            return self._generate_fallback_session_feedback(posture_analysis)
            
        except Exception as e:
            self.logger.error(f"Error generating session feedback: {str(e)}")
            return self.fallback_responses["general_error"]
    
    def answer_technique_question(self, question: str, context: Optional[CoachingContext] = None) -> str:
        """
        Answer player questions about table tennis technique.
        
        Args:
            question: Player's question about technique
            context: Additional context about the player
            
        Returns:
            Natural language answer to the question
        """
        try:
            # Build technique question prompt
            prompt = self._build_technique_question_prompt(question, context)
            
            # Try to get response from Ollama
            if self.client and self._test_connection():
                response = self._query_ollama(prompt)
                if response:
                    self.logger.info("Answered technique question using Ollama")
                    return response
            
            # Fallback to template response
            return self._generate_fallback_technique_answer(question)
            
        except Exception as e:
            self.logger.error(f"Error answering technique question: {str(e)}")
            return self.fallback_responses["general_error"]
    
    def create_personalized_advice(self, player_history: List[Dict[str, Any]], context: Optional[CoachingContext] = None) -> str:
        """
        Generate personalized coaching advice based on player progress history.
        
        Args:
            player_history: List of previous posture analysis results
            context: Additional context about the player
            
        Returns:
            Personalized coaching advice
        """
        try:
            # Build personalized advice prompt
            prompt = self._build_personalized_advice_prompt(player_history, context)
            
            # Try to get response from Ollama
            if self.client and self._test_connection():
                response = self._query_ollama(prompt)
                if response:
                    self.logger.info("Generated personalized advice using Ollama")
                    return response
            
            # Fallback to template response
            return self._generate_fallback_personalized_advice(player_history)
            
        except Exception as e:
            self.logger.error(f"Error creating personalized advice: {str(e)}")
            return self.fallback_responses["general_error"]
    
    def _query_ollama(self, prompt: str, max_retries: int = 2) -> Optional[str]:
        """
        Query Ollama with the given prompt.
        
        Args:
            prompt: The prompt to send to Ollama
            max_retries: Maximum number of retry attempts
            
        Returns:
            Response from Ollama or None if failed
        """
        # Try only once with a quick timeout, then fallback
        try:
            response = self.client.generate(
                model=self.model,
                prompt=prompt,
                options={
                    'temperature': 0.7,
                    'top_p': 0.9,
                    'max_tokens': 300,  # Reduced for faster response
                    'stop': ['Human:', 'User:', '\n\n---']
                }
            )
            
            if response and 'response' in response:
                return response['response'].strip()
                
        except Exception as e:
            self.logger.warning(f"Ollama query failed quickly, using fallback: {str(e)}")
            return None
        
        return None
    
    def _build_session_feedback_prompt(self, posture_analysis: Dict[str, Any], context: Optional[CoachingContext] = None) -> str:
        """Build prompt for session feedback generation."""
        skill_level = context.player_skill_level if context else "intermediate"
        
        prompt = f"""You are an experienced table tennis coach providing feedback to a {skill_level} player after analyzing their posture during practice.

Analysis Results:
- Model Prediction Score: {posture_analysis.get('model_prediction', 'N/A')}
- Confidence Score: {posture_analysis.get('confidence_score', 'N/A')}
- Error Patterns: {json.dumps(posture_analysis.get('error_patterns', []), indent=2)}

Please provide encouraging, constructive feedback that:
1. Acknowledges what the player did well
2. Identifies 1-2 key areas for improvement
3. Suggests specific, actionable steps
4. Uses positive, motivational language
5. Keeps the response concise (2-3 sentences)

Coaching Feedback:"""
        
        return prompt
    
    def _build_technique_question_prompt(self, question: str, context: Optional[CoachingContext] = None) -> str:
        """Build prompt for answering technique questions."""
        skill_level = context.player_skill_level if context else "intermediate"
        
        prompt = f"""You are an experienced table tennis coach answering a technique question from a {skill_level} player.

Player's Question: "{question}"

Please provide a clear, helpful answer that:
1. Directly addresses their question
2. Uses simple, easy-to-understand language
3. Includes specific, actionable advice
4. Mentions common mistakes to avoid
5. Keeps the response focused and concise

Coach's Answer:"""
        
        return prompt
    
    def _build_personalized_advice_prompt(self, player_history: List[Dict[str, Any]], context: Optional[CoachingContext] = None) -> str:
        """Build prompt for personalized advice generation."""
        skill_level = context.player_skill_level if context else "intermediate"
        
        # Summarize player history
        history_summary = self._summarize_player_history(player_history)
        
        prompt = f"""You are an experienced table tennis coach providing personalized advice to a {skill_level} player based on their practice history.

Player Progress Summary:
{history_summary}

Please provide personalized coaching advice that:
1. Recognizes their progress and improvements
2. Identifies patterns in their performance
3. Suggests specific next steps for improvement
4. Provides motivation and encouragement
5. Keeps the advice practical and achievable

Personalized Coaching Advice:"""
        
        return prompt
    
    def _summarize_player_history(self, player_history: List[Dict[str, Any]]) -> str:
        """Summarize player history for prompt context."""
        if not player_history:
            return "No previous session data available."
        
        recent_sessions = player_history[-5:]  # Last 5 sessions
        
        avg_prediction = sum(session.get('model_prediction', 0) for session in recent_sessions) / len(recent_sessions)
        avg_confidence = sum(session.get('confidence_score', 0) for session in recent_sessions) / len(recent_sessions)
        
        summary = f"""
- Recent Sessions: {len(recent_sessions)}
- Average Posture Score: {avg_prediction:.2f}
- Average Confidence: {avg_confidence:.2f}
- Total Sessions Analyzed: {len(player_history)}
"""
        
        # Add trend analysis
        if len(player_history) >= 2:
            first_half = player_history[:len(player_history)//2]
            second_half = player_history[len(player_history)//2:]
            
            first_avg = sum(session.get('model_prediction', 0) for session in first_half) / len(first_half)
            second_avg = sum(session.get('model_prediction', 0) for session in second_half) / len(second_half)
            
            if second_avg > first_avg + 0.1:
                summary += "- Trend: Improving performance over time\n"
            elif second_avg < first_avg - 0.1:
                summary += "- Trend: Performance declining, needs attention\n"
            else:
                summary += "- Trend: Consistent performance\n"
        
        return summary
    
    def _generate_fallback_session_feedback(self, posture_analysis: Dict[str, Any]) -> str:
        """Generate fallback feedback when Ollama is unavailable."""
        prediction = posture_analysis.get('model_prediction', 0.5)
        confidence = posture_analysis.get('confidence_score', 0.5)
        
        if prediction >= 0.8 and confidence >= 0.8:
            return "Excellent work! Your posture analysis shows strong technique consistency. Keep practicing at this level and focus on maintaining this quality during longer sessions."
        elif prediction >= 0.6:
            return "Good progress on your posture! There's room for improvement in consistency. Focus on maintaining proper form throughout your entire practice session, especially when you start to feel tired."
        elif prediction >= 0.4:
            return "Your posture needs some attention. Focus on the fundamentals: stable stance, proper grip, and controlled movements. Practice slowly at first to build muscle memory, then gradually increase speed."
        else:
            return "Let's work on improving your basic posture. Start with mirror practice to check your form, focus on one element at a time, and consider working with a coach for personalized guidance."
    
    def _generate_fallback_technique_answer(self, question: str) -> str:
        """Generate fallback answer for technique questions."""
        question_lower = question.lower()
        
        if any(word in question_lower for word in ['grip', 'hold', 'paddle', 'racket']):
            return "For proper grip, hold the paddle like you're shaking hands with it. Your thumb and index finger should form a 'V' shape pointing toward the paddle edge. Keep your grip relaxed but secure."
        elif any(word in question_lower for word in ['stance', 'position', 'feet']):
            return "Maintain a balanced stance with feet shoulder-width apart, knees slightly bent, and weight on the balls of your feet. Stay light and ready to move in any direction."
        elif any(word in question_lower for word in ['serve', 'serving']):
            return "For a basic serve, start with the ball in your open palm, toss it up at least 6 inches, and contact it on the way down. Keep your serve simple and consistent rather than trying to be too fancy."
        elif any(word in question_lower for word in ['forehand', 'backhand']):
            return "Focus on smooth, controlled strokes. Start your swing early, contact the ball at the peak of its bounce, and follow through in the direction you want the ball to go. Practice slowly first."
        else:
            return "That's a great question! For specific technique advice, I recommend practicing the fundamentals slowly and consistently. Consider recording yourself to analyze your form, or work with a coach for personalized guidance."
    
    def _generate_fallback_personalized_advice(self, player_history: List[Dict[str, Any]]) -> str:
        """Generate fallback personalized advice."""
        if not player_history:
            return "Start with consistent practice sessions focusing on basic strokes and footwork. Record your progress and celebrate small improvements along the way."
        
        recent_avg = sum(session.get('model_prediction', 0) for session in player_history[-3:]) / min(3, len(player_history))
        
        if recent_avg >= 0.7:
            return "You're showing consistent improvement! Continue your current training approach and consider adding more challenging drills to push your skills to the next level."
        elif recent_avg >= 0.5:
            return "You're making steady progress. Focus on consistency in your practice routine and pay attention to maintaining good form even when tired. Keep up the good work!"
        else:
            return "Focus on building strong fundamentals through regular practice. Work on one technique element at a time, and don't rush the learning process. Consistent practice will lead to improvement."
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check for the virtual coach service.
        
        Returns:
            Health check status including Ollama connectivity
        """
        try:
            ollama_status = "connected" if self._test_connection() else "disconnected"
            
            return {
                'status': 'healthy',
                'service': 'VirtualCoach',
                'ollama_model': self.model,
                'ollama_status': ollama_status,
                'fallback_available': True,
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'service': 'VirtualCoach',
                'error': str(e),
                'fallback_available': True,
                'timestamp': datetime.utcnow().isoformat()
            }