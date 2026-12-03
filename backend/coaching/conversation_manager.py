"""
Conversation management for virtual coaching assistant.
Handles session-based conversation memory and context management.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
import json
import threading
from collections import defaultdict

logger = logging.getLogger(__name__)


@dataclass
class ConversationMessage:
    """Represents a single message in a conversation."""
    role: str  # 'user' or 'assistant'
    content: str
    timestamp: datetime
    session_id: str
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConversationSession:
    """Represents a conversation session with context and history."""
    session_id: str
    player_id: str
    created_at: datetime
    last_activity: datetime
    messages: List[ConversationMessage] = field(default_factory=list)
    context: Dict[str, Any] = field(default_factory=dict)
    is_active: bool = True


class ConversationManager:
    """
    Manages conversation sessions and context for the virtual coaching assistant.
    Provides session-based conversation memory and context management.
    """
    
    def __init__(self, session_timeout_minutes: int = 30, max_messages_per_session: int = 50):
        """
        Initialize the conversation manager.
        
        Args:
            session_timeout_minutes: Minutes after which inactive sessions expire
            max_messages_per_session: Maximum messages to keep per session
        """
        self.session_timeout = timedelta(minutes=session_timeout_minutes)
        self.max_messages_per_session = max_messages_per_session
        self.sessions: Dict[str, ConversationSession] = {}
        self.player_sessions: Dict[str, List[str]] = defaultdict(list)  # player_id -> session_ids
        self.lock = threading.RLock()
        self.logger = logging.getLogger(__name__)
        
        # Start cleanup thread
        self._start_cleanup_thread()
    
    def start_conversation(self, player_id: str, session_id: str, initial_context: Optional[Dict[str, Any]] = None) -> str:
        """
        Start a new conversation for a player.
        
        Args:
            player_id: Player identifier
            session_id: Session identifier
            initial_context: Initial context data
            
        Returns:
            Conversation ID (same as session_id)
        """
        session = self.create_session(session_id, player_id, initial_context)
        return session.session_id
    
    def create_session(self, session_id: str, player_id: str, initial_context: Optional[Dict[str, Any]] = None) -> ConversationSession:
        """
        Create a new conversation session.
        
        Args:
            session_id: Unique identifier for the session
            player_id: Player identifier
            initial_context: Initial context data for the session
            
        Returns:
            Created conversation session
        """
        with self.lock:
            now = datetime.utcnow()
            
            session = ConversationSession(
                session_id=session_id,
                player_id=player_id,
                created_at=now,
                last_activity=now,
                context=initial_context or {}
            )
            
            self.sessions[session_id] = session
            self.player_sessions[player_id].append(session_id)
            
            self.logger.info(f"Created conversation session {session_id} for player {player_id}")
            return session
    
    def get_session(self, session_id: str) -> Optional[ConversationSession]:
        """
        Get an existing conversation session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Conversation session or None if not found
        """
        with self.lock:
            session = self.sessions.get(session_id)
            
            if session and self._is_session_active(session):
                session.last_activity = datetime.utcnow()
                return session
            elif session:
                # Session expired
                self._deactivate_session(session_id)
                return None
            
            return None
    
    def add_message(self, session_id: str, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Add a message to a conversation session.
        
        Args:
            session_id: Session identifier
            role: Message role ('user' or 'assistant')
            content: Message content
            metadata: Optional metadata for the message
            
        Returns:
            True if message was added successfully, False otherwise
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                self.logger.warning(f"Attempted to add message to non-existent session {session_id}")
                return False
            
            message = ConversationMessage(
                role=role,
                content=content,
                timestamp=datetime.utcnow(),
                session_id=session_id,
                metadata=metadata or {}
            )
            
            session.messages.append(message)
            session.last_activity = datetime.utcnow()
            
            # Trim messages if we exceed the limit
            if len(session.messages) > self.max_messages_per_session:
                # Keep the most recent messages
                session.messages = session.messages[-self.max_messages_per_session:]
                self.logger.info(f"Trimmed messages for session {session_id} to {self.max_messages_per_session}")
            
            self.logger.debug(f"Added {role} message to session {session_id}")
            return True
    
    def get_conversation_history(self, session_id: str, limit: Optional[int] = None) -> List[ConversationMessage]:
        """
        Get conversation history for a session.
        
        Args:
            session_id: Session identifier
            limit: Maximum number of messages to return (most recent first)
            
        Returns:
            List of conversation messages
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                return []
            
            messages = session.messages
            if limit:
                messages = messages[-limit:]
            
            return messages.copy()
    
    def update_context(self, session_id: str, context_updates: Dict[str, Any]) -> bool:
        """
        Update context for a conversation session.
        
        Args:
            session_id: Session identifier
            context_updates: Dictionary of context updates
            
        Returns:
            True if context was updated successfully, False otherwise
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                return False
            
            session.context.update(context_updates)
            session.last_activity = datetime.utcnow()
            
            self.logger.debug(f"Updated context for session {session_id}")
            return True
    
    def get_context(self, session_id: str) -> Dict[str, Any]:
        """
        Get context for a conversation session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session context dictionary
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                return {}
            
            return session.context.copy()
    
    def get_player_sessions(self, player_id: str, active_only: bool = True) -> List[str]:
        """
        Get all session IDs for a player.
        
        Args:
            player_id: Player identifier
            active_only: Whether to return only active sessions
            
        Returns:
            List of session IDs
        """
        with self.lock:
            session_ids = self.player_sessions.get(player_id, [])
            
            if active_only:
                active_sessions = []
                for session_id in session_ids:
                    session = self.sessions.get(session_id)
                    if session and self._is_session_active(session):
                        active_sessions.append(session_id)
                return active_sessions
            
            return session_ids.copy()
    
    def end_session(self, session_id: str) -> bool:
        """
        End a conversation session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            True if session was ended successfully, False otherwise
        """
        with self.lock:
            return self._deactivate_session(session_id)
    
    def get_session_summary(self, session_id: str) -> Dict[str, Any]:
        """
        Get a summary of a conversation session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session summary dictionary
        """
        with self.lock:
            session = self.get_session(session_id)
            if not session:
                return {}
            
            user_messages = [msg for msg in session.messages if msg.role == 'user']
            assistant_messages = [msg for msg in session.messages if msg.role == 'assistant']
            
            return {
                'session_id': session_id,
                'player_id': session.player_id,
                'created_at': session.created_at.isoformat(),
                'last_activity': session.last_activity.isoformat(),
                'total_messages': len(session.messages),
                'user_messages': len(user_messages),
                'assistant_messages': len(assistant_messages),
                'is_active': session.is_active,
                'context_keys': list(session.context.keys())
            }
    
    def _is_session_active(self, session: ConversationSession) -> bool:
        """Check if a session is still active (not expired)."""
        if not session.is_active:
            return False
        
        time_since_activity = datetime.utcnow() - session.last_activity
        return time_since_activity < self.session_timeout
    
    def _deactivate_session(self, session_id: str) -> bool:
        """Deactivate a session."""
        session = self.sessions.get(session_id)
        if session:
            session.is_active = False
            self.logger.info(f"Deactivated session {session_id}")
            return True
        return False
    
    def _cleanup_expired_sessions(self):
        """Clean up expired sessions."""
        with self.lock:
            expired_sessions = []
            
            for session_id, session in self.sessions.items():
                if not self._is_session_active(session):
                    expired_sessions.append(session_id)
            
            for session_id in expired_sessions:
                session = self.sessions[session_id]
                self._deactivate_session(session_id)
                
                # Remove from player sessions list
                if session.player_id in self.player_sessions:
                    try:
                        self.player_sessions[session.player_id].remove(session_id)
                    except ValueError:
                        pass  # Already removed
            
            if expired_sessions:
                self.logger.info(f"Cleaned up {len(expired_sessions)} expired sessions")
    
    def _start_cleanup_thread(self):
        """Start background thread for cleaning up expired sessions."""
        import threading
        import time
        
        def cleanup_worker():
            while True:
                try:
                    time.sleep(300)  # Run cleanup every 5 minutes
                    self._cleanup_expired_sessions()
                except Exception as e:
                    self.logger.error(f"Error in cleanup thread: {str(e)}")
        
        cleanup_thread = threading.Thread(target=cleanup_worker, daemon=True)
        cleanup_thread.start()
        self.logger.info("Started conversation cleanup thread")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about conversation sessions.
        
        Returns:
            Statistics dictionary
        """
        with self.lock:
            active_sessions = sum(1 for s in self.sessions.values() if self._is_session_active(s))
            total_messages = sum(len(s.messages) for s in self.sessions.values())
            
            return {
                'total_sessions': len(self.sessions),
                'active_sessions': active_sessions,
                'total_players': len(self.player_sessions),
                'total_messages': total_messages,
                'session_timeout_minutes': self.session_timeout.total_seconds() / 60,
                'max_messages_per_session': self.max_messages_per_session
            }
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check for the conversation manager.
        
        Returns:
            Health check status
        """
        try:
            stats = self.get_stats()
            
            return {
                'status': 'healthy',
                'service': 'ConversationManager',
                'stats': stats,
                'timestamp': datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'service': 'ConversationManager',
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }


# Global conversation manager instance
conversation_manager = ConversationManager()