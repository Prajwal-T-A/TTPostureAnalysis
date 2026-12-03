"""
Database setup for AI-powered coaching enhancement.
Creates the database schema extensions for coaching data.
"""

import sqlite3
import os
from datetime import datetime
from typing import Optional

class DatabaseSetup:
    """Handles database initialization and schema creation for coaching features."""
    
    def __init__(self, db_path: str = "coaching_data.db"):
        """Initialize database setup with specified path."""
        self.db_path = db_path
        
    def create_database(self) -> None:
        """Create database and all required tables for coaching features."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Create posture_sessions table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS posture_sessions (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    session_date TIMESTAMP NOT NULL,
                    video_file TEXT,
                    model_predictions TEXT,
                    analysis_summary TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create coaching_insights table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS coaching_insights (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    insight_type TEXT NOT NULL,
                    insight_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (session_id) REFERENCES posture_sessions (id)
                )
            ''')
            
            # Create generated_reports table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS generated_reports (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    report_period TEXT NOT NULL,
                    report_content TEXT,
                    generated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create players table for basic player information
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS players (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    skill_level TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Create conversations table for chat management
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversations (
                    id TEXT PRIMARY KEY,
                    player_id TEXT NOT NULL,
                    session_id TEXT,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    last_activity TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    status TEXT DEFAULT 'active'
                )
            ''')
            
            # Create conversation_messages table
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS conversation_messages (
                    id TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (conversation_id) REFERENCES conversations (id)
                )
            ''')
            
            # Create indexes for better query performance
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_player ON posture_sessions(player_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_date ON posture_sessions(session_date)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_insights_session ON coaching_insights(session_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_insights_type ON coaching_insights(insight_type)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_reports_player ON generated_reports(player_id)')
            
            conn.commit()
            print(f"Database created successfully at {self.db_path}")
            
        except sqlite3.Error as e:
            print(f"Error creating database: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def verify_schema(self) -> bool:
        """Verify that all required tables exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        required_tables = [
            'posture_sessions',
            'coaching_insights', 
            'generated_reports',
            'players',
            'conversations',
            'conversation_messages'
        ]
        
        try:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            existing_tables = [row[0] for row in cursor.fetchall()]
            
            missing_tables = [table for table in required_tables if table not in existing_tables]
            
            if missing_tables:
                print(f"Missing tables: {missing_tables}")
                return False
            
            print("All required tables exist")
            return True
            
        except sqlite3.Error as e:
            print(f"Error verifying schema: {e}")
            return False
        finally:
            conn.close()
    
    def get_connection(self) -> sqlite3.Connection:
        """Get a database connection."""
        return sqlite3.connect(self.db_path)

def main():
    """Initialize the database schema."""
    db_setup = DatabaseSetup()
    
    # Create the database and tables
    db_setup.create_database()
    
    # Verify the schema was created correctly
    if db_setup.verify_schema():
        print("Database setup completed successfully!")
    else:
        print("Database setup failed!")

if __name__ == "__main__":
    main()