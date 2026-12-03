"""
Database operations for coaching data persistence.
Handles storing and retrieving coaching insights, session data, and reports.
"""

import sqlite3
import json
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import logging
from contextlib import contextmanager

logger = logging.getLogger(__name__)


class CoachingDatabase:
    """Database service for coaching data persistence."""
    
    def __init__(self, db_path: str = "coaching_data.db"):
        """Initialize the coaching database service."""
        self.db_path = db_path
        self.logger = logging.getLogger(__name__)
        
        # Ensure database exists
        self._initialize_database()
    
    def _initialize_database(self):
        """Initialize database if it doesn't exist."""
        try:
            from database_setup import DatabaseSetup
            db_setup = DatabaseSetup(self.db_path)
            db_setup.create_database()
        except Exception as e:
            self.logger.error(f"Error initializing database: {e}")
    
    @contextmanager
    def get_connection(self):
        """Context manager for database connections."""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row  # Enable dict-like access
            yield conn
        except sqlite3.Error as e:
            if conn:
                conn.rollback()
            self.logger.error(f"Database error: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def store_session_data(
        self, 
        session_id: str, 
        player_id: str, 
        video_file: str, 
        analysis_results: Dict[str, Any]
    ) -> bool:
        """
        Store posture analysis session data.
        
        Args:
            session_id: Unique session identifier
            player_id: Player identifier
            video_file: Path to video file
            analysis_results: Analysis results from PostureAnalysisProcessor
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Prepare data for storage
                model_predictions = json.dumps(analysis_results.get('model_predictions', {}))
                analysis_summary = json.dumps(analysis_results)
                
                cursor.execute('''
                    INSERT OR REPLACE INTO posture_sessions 
                    (id, player_id, session_date, video_file, model_predictions, analysis_summary)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    session_id,
                    player_id,
                    datetime.now().isoformat(),
                    video_file,
                    model_predictions,
                    analysis_summary
                ))
                
                conn.commit()
                self.logger.info(f"Stored session data for {session_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing session data: {e}")
            return False
    
    def store_coaching_insights(
        self, 
        session_id: str, 
        insights: List[Dict[str, Any]]
    ) -> bool:
        """
        Store coaching insights for a session.
        
        Args:
            session_id: Session identifier
            insights: List of coaching insights
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                for insight in insights:
                    insight_id = str(uuid.uuid4())
                    insight_type = insight.get('type', 'general')
                    insight_data = json.dumps(insight)
                    
                    cursor.execute('''
                        INSERT INTO coaching_insights 
                        (id, session_id, insight_type, insight_data)
                        VALUES (?, ?, ?, ?)
                    ''', (insight_id, session_id, insight_type, insight_data))
                
                conn.commit()
                self.logger.info(f"Stored {len(insights)} coaching insights for session {session_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing coaching insights: {e}")
            return False
    
    def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve session data by session ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Session data dictionary or None if not found
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM posture_sessions WHERE id = ?
                ''', (session_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row['id'],
                        'player_id': row['player_id'],
                        'session_date': row['session_date'],
                        'video_file': row['video_file'],
                        'model_predictions': json.loads(row['model_predictions']) if row['model_predictions'] else {},
                        'analysis_summary': json.loads(row['analysis_summary']) if row['analysis_summary'] else {},
                        'created_at': row['created_at']
                    }
                return None
                
        except Exception as e:
            self.logger.error(f"Error retrieving session data: {e}")
            return None
    
    def get_player_sessions(
        self, 
        player_id: str, 
        limit: int = 10,
        days_back: int = 30
    ) -> List[Dict[str, Any]]:
        """
        Get recent sessions for a player.
        
        Args:
            player_id: Player identifier
            limit: Maximum number of sessions to return
            days_back: Number of days to look back
            
        Returns:
            List of session data dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cutoff_date = (datetime.now() - timedelta(days=days_back)).isoformat()
                
                cursor.execute('''
                    SELECT * FROM posture_sessions 
                    WHERE player_id = ? AND session_date >= ?
                    ORDER BY session_date DESC
                    LIMIT ?
                ''', (player_id, cutoff_date, limit))
                
                sessions = []
                for row in cursor.fetchall():
                    sessions.append({
                        'id': row['id'],
                        'player_id': row['player_id'],
                        'session_date': row['session_date'],
                        'video_file': row['video_file'],
                        'model_predictions': json.loads(row['model_predictions']) if row['model_predictions'] else {},
                        'analysis_summary': json.loads(row['analysis_summary']) if row['analysis_summary'] else {},
                        'created_at': row['created_at']
                    })
                
                return sessions
                
        except Exception as e:
            self.logger.error(f"Error retrieving player sessions: {e}")
            return []
    
    def get_coaching_insights(self, session_id: str) -> List[Dict[str, Any]]:
        """
        Get coaching insights for a session.
        
        Args:
            session_id: Session identifier
            
        Returns:
            List of coaching insights
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM coaching_insights 
                    WHERE session_id = ?
                    ORDER BY created_at DESC
                ''', (session_id,))
                
                insights = []
                for row in cursor.fetchall():
                    insight_data = json.loads(row['insight_data']) if row['insight_data'] else {}
                    insight_data.update({
                        'id': row['id'],
                        'session_id': row['session_id'],
                        'insight_type': row['insight_type'],
                        'created_at': row['created_at']
                    })
                    insights.append(insight_data)
                
                return insights
                
        except Exception as e:
            self.logger.error(f"Error retrieving coaching insights: {e}")
            return []
    
    def store_generated_report(
        self, 
        player_id: str, 
        report_period: str, 
        report_content: Dict[str, Any]
    ) -> str:
        """
        Store a generated coaching report.
        
        Args:
            player_id: Player identifier
            report_period: Report period (e.g., "2024-01-week-1")
            report_content: Report content dictionary
            
        Returns:
            Report ID if successful, empty string otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                report_id = str(uuid.uuid4())
                report_json = json.dumps(report_content)
                
                cursor.execute('''
                    INSERT INTO generated_reports 
                    (id, player_id, report_period, report_content)
                    VALUES (?, ?, ?, ?)
                ''', (report_id, player_id, report_period, report_json))
                
                conn.commit()
                self.logger.info(f"Stored report {report_id} for player {player_id}")
                return report_id
                
        except Exception as e:
            self.logger.error(f"Error storing report: {e}")
            return ""
    
    def get_player_reports(
        self, 
        player_id: str, 
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Get recent reports for a player.
        
        Args:
            player_id: Player identifier
            limit: Maximum number of reports to return
            
        Returns:
            List of report dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM generated_reports 
                    WHERE player_id = ?
                    ORDER BY generated_at DESC
                    LIMIT ?
                ''', (player_id, limit))
                
                reports = []
                for row in cursor.fetchall():
                    reports.append({
                        'id': row['id'],
                        'player_id': row['player_id'],
                        'report_period': row['report_period'],
                        'report_content': json.loads(row['report_content']) if row['report_content'] else {},
                        'generated_at': row['generated_at']
                    })
                
                return reports
                
        except Exception as e:
            self.logger.error(f"Error retrieving player reports: {e}")
            return []
    
    def create_or_update_player(
        self, 
        player_id: str, 
        name: str, 
        skill_level: str = "intermediate"
    ) -> bool:
        """
        Create or update player information.
        
        Args:
            player_id: Player identifier
            name: Player name
            skill_level: Player skill level
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT OR REPLACE INTO players 
                    (id, name, skill_level)
                    VALUES (?, ?, ?)
                ''', (player_id, name, skill_level))
                
                conn.commit()
                self.logger.info(f"Updated player {player_id}: {name}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error updating player: {e}")
            return False
    
    def get_player_info(self, player_id: str) -> Optional[Dict[str, Any]]:
        """
        Get player information.
        
        Args:
            player_id: Player identifier
            
        Returns:
            Player information dictionary or None if not found
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT * FROM players WHERE id = ?
                ''', (player_id,))
                
                row = cursor.fetchone()
                if row:
                    return {
                        'id': row['id'],
                        'name': row['name'],
                        'skill_level': row['skill_level'],
                        'created_at': row['created_at']
                    }
                return None
                
        except Exception as e:
            self.logger.error(f"Error retrieving player info: {e}")
            return None
    
    def cleanup_old_data(self, days_to_keep: int = 90) -> Tuple[int, int, int]:
        """
        Clean up old data beyond the specified retention period.
        
        Args:
            days_to_keep: Number of days of data to retain
            
        Returns:
            Tuple of (sessions_deleted, insights_deleted, reports_deleted)
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cutoff_date = (datetime.now() - timedelta(days=days_to_keep)).isoformat()
                
                # Delete old coaching insights first (due to foreign key)
                cursor.execute('''
                    DELETE FROM coaching_insights 
                    WHERE session_id IN (
                        SELECT id FROM posture_sessions 
                        WHERE session_date < ?
                    )
                ''', (cutoff_date,))
                insights_deleted = cursor.rowcount
                
                # Delete old sessions
                cursor.execute('''
                    DELETE FROM posture_sessions 
                    WHERE session_date < ?
                ''', (cutoff_date,))
                sessions_deleted = cursor.rowcount
                
                # Delete old reports
                cursor.execute('''
                    DELETE FROM generated_reports 
                    WHERE generated_at < ?
                ''', (cutoff_date,))
                reports_deleted = cursor.rowcount
                
                conn.commit()
                
                self.logger.info(
                    f"Cleanup completed: {sessions_deleted} sessions, "
                    f"{insights_deleted} insights, {reports_deleted} reports deleted"
                )
                
                return sessions_deleted, insights_deleted, reports_deleted
                
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")
            return 0, 0, 0
    
    def get_database_stats(self) -> Dict[str, Any]:
        """
        Get database statistics.
        
        Returns:
            Dictionary containing database statistics
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                stats = {}
                
                # Count records in each table
                tables = ['posture_sessions', 'coaching_insights', 'generated_reports', 'players']
                for table in tables:
                    cursor.execute(f'SELECT COUNT(*) FROM {table}')
                    stats[f'{table}_count'] = cursor.fetchone()[0]
                
                # Get date range of sessions
                cursor.execute('''
                    SELECT MIN(session_date), MAX(session_date) 
                    FROM posture_sessions
                ''')
                date_range = cursor.fetchone()
                if date_range[0]:
                    stats['earliest_session'] = date_range[0]
                    stats['latest_session'] = date_range[1]
                
                # Get database file size
                import os
                if os.path.exists(self.db_path):
                    stats['database_size_mb'] = round(os.path.getsize(self.db_path) / (1024 * 1024), 2)
                
                stats['timestamp'] = datetime.now().isoformat()
                
                return stats
                
        except Exception as e:
            self.logger.error(f"Error getting database stats: {e}")
            return {'error': str(e)}
    
    def health_check(self) -> Dict[str, Any]:
        """
        Perform health check for the database service.
        
        Returns:
            Health check results
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Test basic connectivity
                cursor.execute('SELECT 1')
                cursor.fetchone()
                
                # Get basic stats
                stats = self.get_database_stats()
                
                return {
                    'status': 'healthy',
                    'service': 'CoachingDatabase',
                    'database_path': self.db_path,
                    'stats': stats,
                    'timestamp': datetime.now().isoformat()
                }
                
        except Exception as e:
            self.logger.error(f"Database health check failed: {e}")
            return {
                'status': 'unhealthy',
                'service': 'CoachingDatabase',
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }
    
    def get_recent_sessions(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent sessions from all players.
        
        Args:
            limit: Maximum number of sessions to return
            
        Returns:
            List of recent session dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, player_id, session_date, video_file
                    FROM posture_sessions 
                    ORDER BY session_date DESC 
                    LIMIT ?
                ''', (limit,))
                
                sessions = []
                for row in cursor.fetchall():
                    sessions.append({
                        'session_id': row[0],
                        'player_id': row[1],
                        'session_date': row[2],
                        'video_file': row[3]
                    })
                
                return sessions
                
        except Exception as e:
            self.logger.error(f"Error getting recent sessions: {e}")
            return []
    
    def get_recent_players(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get recent players who have sessions.
        
        Args:
            limit: Maximum number of players to return
            
        Returns:
            List of recent player dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT DISTINCT p.id, p.name, MAX(ps.session_date) as last_session
                    FROM players p
                    JOIN posture_sessions ps ON p.id = ps.player_id
                    GROUP BY p.id, p.name
                    ORDER BY last_session DESC
                    LIMIT ?
                ''', (limit,))
                
                players = []
                for row in cursor.fetchall():
                    players.append({
                        'player_id': row[0],
                        'name': row[1],
                        'last_session': row[2]
                    })
                
                return players
                
        except Exception as e:
            self.logger.error(f"Error getting recent players: {e}")
            return []
    
    # ============================================================================
    # REPORT STORAGE AND RETRIEVAL METHODS
    # ============================================================================
    
    def store_report(self, session_id: str, report_data: Dict[str, Any]) -> bool:
        """
        Store a comprehensive report in the database.
        
        Args:
            session_id: Session identifier
            report_data: Complete report data dictionary
            
        Returns:
            True if successful, False otherwise
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create reports table if it doesn't exist
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS reports (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        player_id TEXT NOT NULL,
                        report_type TEXT NOT NULL,
                        report_data TEXT NOT NULL,
                        generated_at TIMESTAMP NOT NULL,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                # Store the report
                cursor.execute('''
                    INSERT OR REPLACE INTO reports 
                    (id, session_id, player_id, report_type, report_data, generated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (
                    report_data.get('report_id', f'report_{session_id}'),
                    session_id,
                    report_data.get('player_id', 'anonymous'),
                    report_data.get('report_type', 'video_analysis'),
                    json.dumps(report_data),
                    report_data.get('generated_at', datetime.now().isoformat())
                ))
                
                conn.commit()
                self.logger.info(f"Stored report for session {session_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing report: {e}")
            return False
    
    def get_report(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve a report by session ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            Report data dictionary or None if not found
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT report_data FROM reports 
                    WHERE session_id = ?
                    ORDER BY created_at DESC
                    LIMIT 1
                ''', (session_id,))
                
                row = cursor.fetchone()
                if row:
                    return json.loads(row['report_data'])
                return None
                
        except Exception as e:
            self.logger.error(f"Error retrieving report: {e}")
            return None
    
    def get_player_reports(self, player_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get reports for a specific player.
        
        Args:
            player_id: Player identifier
            limit: Maximum number of reports to return
            
        Returns:
            List of report summaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT id, session_id, report_type, generated_at, report_data
                    FROM reports 
                    WHERE player_id = ?
                    ORDER BY generated_at DESC
                    LIMIT ?
                ''', (player_id, limit))
                
                reports = []
                for row in cursor.fetchall():
                    try:
                        report_data = json.loads(row['report_data'])
                        reports.append({
                            'report_id': row['id'],
                            'session_id': row['session_id'],
                            'report_type': row['report_type'],
                            'generated_at': row['generated_at'],
                            'summary': report_data.get('analysis_summary', {}),
                            'overall_score': report_data.get('performance_metrics', [{}])[0].get('value', 0) if report_data.get('performance_metrics') else 0
                        })
                    except (json.JSONDecodeError, KeyError, IndexError) as e:
                        self.logger.warning(f"Skipping corrupted report {row['id']}: {e}")
                        continue
                
                return reports
                
        except Exception as e:
            self.logger.error(f"Error retrieving player reports: {e}")
            return []

    # ============================================================================
    # OPPONENT ANALYSIS DATABASE METHODS
    # ============================================================================

    def store_opponent_analysis(self, session_id: str, player_id: str, opponent_name: str, analysis_results: Any, model_type: str = "backhand") -> bool:
        """
        Store opponent analysis results in the database.
        
        Args:
            session_id: Unique session identifier
            player_id: Player who requested the analysis
            opponent_name: Name of the opponent
            analysis_results: OpponentAnalysis object with results
            
        Returns:
            bool: True if stored successfully
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create opponent_analysis table if it doesn't exist
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS opponent_analysis (
                        id TEXT PRIMARY KEY,
                        session_id TEXT UNIQUE NOT NULL,
                        player_id TEXT NOT NULL,
                        opponent_name TEXT NOT NULL,
                        posture_accuracy REAL NOT NULL,
                        total_frames INTEGER NOT NULL,
                        playing_characteristics TEXT NOT NULL,
                        common_errors TEXT NOT NULL,
                        analysis_timestamp TEXT NOT NULL,
                        video_file TEXT,
                        model_type TEXT DEFAULT 'backhand',
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (player_id) REFERENCES players (id)
                    )
                ''')
                
                # Serialize complex data
                playing_characteristics_json = json.dumps(analysis_results.playing_characteristics)
                common_errors_json = json.dumps([
                    {
                        'pattern_type': error.pattern_type.value if hasattr(error.pattern_type, 'value') else str(error.pattern_type),
                        'frequency': error.frequency,
                        'severity': error.severity,
                        'affected_frames': error.affected_frames,
                        'description': error.description
                    }
                    for error in analysis_results.common_errors
                ])
                
                # Insert opponent analysis
                cursor.execute('''
                    INSERT OR REPLACE INTO opponent_analysis 
                    (id, session_id, player_id, opponent_name, posture_accuracy, total_frames,
                     playing_characteristics, common_errors, analysis_timestamp, video_file, model_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    str(uuid.uuid4()),
                    session_id,
                    player_id,
                    opponent_name,
                    analysis_results.posture_accuracy,
                    analysis_results.total_frames,
                    playing_characteristics_json,
                    common_errors_json,
                    analysis_results.analysis_timestamp.isoformat(),
                    analysis_results.video_file,
                    model_type
                ))
                
                conn.commit()
                self.logger.info(f"Stored opponent analysis for session {session_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing opponent analysis: {e}")
            return False

    def get_opponent_analysis(self, session_id: str) -> Optional[Any]:
        """
        Retrieve opponent analysis by session ID.
        
        Args:
            session_id: Session identifier
            
        Returns:
            OpponentAnalysis object or None if not found
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create table if it doesn't exist
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS opponent_analysis (
                        id TEXT PRIMARY KEY,
                        session_id TEXT NOT NULL,
                        player_id TEXT NOT NULL,
                        opponent_name TEXT NOT NULL,
                        analysis_results TEXT NOT NULL,
                        model_type TEXT DEFAULT 'backhand',
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                ''')
                
                cursor.execute('''
                    SELECT * FROM opponent_analysis WHERE session_id = ?
                ''', (session_id,))
                
                row = cursor.fetchone()
                if not row:
                    return None
                
                # Reconstruct OpponentAnalysis object
                try:
                    from coaching.opponent_analyzer import OpponentAnalysis
                    from posture_analysis_processor import ErrorPattern, ErrorType
                except ImportError as e:
                    self.logger.error(f"Import error in get_opponent_analysis: {e}")
                    return None
                
                # Parse JSON data
                playing_characteristics = json.loads(row['playing_characteristics'])
                common_errors_data = json.loads(row['common_errors'])
                
                # Reconstruct error patterns
                from posture_analysis_processor import ErrorType
                common_errors = [
                    ErrorPattern(
                        pattern_type=ErrorType(error['pattern_type']) if isinstance(error['pattern_type'], str) else error['pattern_type'],
                        frequency=error['frequency'],
                        severity=error['severity'],
                        affected_frames=error.get('affected_frames', []),
                        description=error['description']
                    )
                    for error in common_errors_data
                ]
                
                return OpponentAnalysis(
                    opponent_name=row['opponent_name'],
                    posture_accuracy=row['posture_accuracy'],
                    common_errors=common_errors,
                    playing_characteristics=playing_characteristics,
                    analysis_timestamp=datetime.fromisoformat(row['analysis_timestamp']),
                    video_file=row['video_file'],
                    total_frames=row['total_frames']
                )
                
        except Exception as e:
            self.logger.error(f"Error retrieving opponent analysis: {e}")
            return None

    def get_opponent_sessions(self, player_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get opponent analysis sessions for a player.
        
        Args:
            player_id: Player identifier
            limit: Maximum number of sessions to return
            
        Returns:
            List of opponent session dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT session_id, opponent_name, posture_accuracy, total_frames,
                           playing_characteristics, common_errors, analysis_timestamp, video_file
                    FROM opponent_analysis 
                    WHERE player_id = ?
                    ORDER BY analysis_timestamp DESC
                    LIMIT ?
                ''', (player_id, limit))
                
                sessions = []
                for row in cursor.fetchall():
                    sessions.append({
                        'session_id': row['session_id'],
                        'opponent_name': row['opponent_name'],
                        'posture_accuracy': row['posture_accuracy'],
                        'total_frames': row['total_frames'],
                        'playing_characteristics': json.loads(row['playing_characteristics']),
                        'common_errors': json.loads(row['common_errors']),
                        'analysis_timestamp': row['analysis_timestamp'],
                        'video_file': row['video_file']
                    })
                
                return sessions
                
        except Exception as e:
            self.logger.error(f"Error retrieving opponent sessions: {e}")
            return []

    def store_comparison_analysis(self, player_id: str, opponent_session_id: str, comparison_results: Dict[str, Any]) -> bool:
        """
        Store player-opponent comparison analysis results.
        
        Args:
            player_id: Player identifier
            opponent_session_id: Opponent session identifier
            comparison_results: Comparison analysis results
            
        Returns:
            bool: True if stored successfully
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                # Create comparison_analysis table if it doesn't exist
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS comparison_analysis (
                        id TEXT PRIMARY KEY,
                        player_id TEXT NOT NULL,
                        opponent_session_id TEXT NOT NULL,
                        comparison_results TEXT NOT NULL,
                        created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                        FOREIGN KEY (player_id) REFERENCES players (id),
                        FOREIGN KEY (opponent_session_id) REFERENCES opponent_analysis (session_id)
                    )
                ''')
                
                # Store comparison results
                cursor.execute('''
                    INSERT INTO comparison_analysis 
                    (id, player_id, opponent_session_id, comparison_results)
                    VALUES (?, ?, ?, ?)
                ''', (
                    str(uuid.uuid4()),
                    player_id,
                    opponent_session_id,
                    json.dumps(comparison_results)
                ))
                
                conn.commit()
                self.logger.info(f"Stored comparison analysis for player {player_id}")
                return True
                
        except Exception as e:
            self.logger.error(f"Error storing comparison analysis: {e}")
            return False

    def get_comparison_history(self, player_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Get comparison analysis history for a player.
        
        Args:
            player_id: Player identifier
            limit: Maximum number of comparisons to return
            
        Returns:
            List of comparison analysis dictionaries
        """
        try:
            with self.get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    SELECT ca.*, oa.opponent_name
                    FROM comparison_analysis ca
                    JOIN opponent_analysis oa ON ca.opponent_session_id = oa.session_id
                    WHERE ca.player_id = ?
                    ORDER BY ca.created_at DESC
                    LIMIT ?
                ''', (player_id, limit))
                
                comparisons = []
                for row in cursor.fetchall():
                    comparison_data = json.loads(row['comparison_results'])
                    comparison_data['comparison_id'] = row['id']
                    comparison_data['created_at'] = row['created_at']
                    comparisons.append(comparison_data)
                
                return comparisons
                
        except Exception as e:
            self.logger.error(f"Error retrieving comparison history: {e}")
            return []