"""
Coaching module for AI-powered table tennis coaching features.
"""

from .virtual_coach import VirtualCoach, CoachingContext
from .services import CoachingService
from .conversation_manager import ConversationManager, ConversationMessage, ConversationSession, conversation_manager
from .report_generator import ReportGenerator, CoachingReport, ProgressMetric, ActionableInsight, ReportType, TimePeriod

__all__ = [
    'VirtualCoach', 
    'CoachingContext', 
    'CoachingService',
    'ConversationManager',
    'ConversationMessage',
    'ConversationSession',
    'conversation_manager',
    'ReportGenerator',
    'CoachingReport',
    'ProgressMetric',
    'ActionableInsight',
    'ReportType',
    'TimePeriod'
]