#!/usr/bin/env python3
"""
Maintenance script for coaching data management.
Provides utilities for database cleanup, backup, and maintenance.
"""

import argparse
import sys
from datetime import datetime, timedelta
from coaching.database import CoachingDatabase
from database_setup import DatabaseSetup
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def cleanup_old_data(days_to_keep: int = 90):
    """Clean up old coaching data."""
    logger.info(f"Starting cleanup of data older than {days_to_keep} days")
    
    db = CoachingDatabase()
    sessions_deleted, insights_deleted, reports_deleted = db.cleanup_old_data(days_to_keep)
    
    logger.info(f"Cleanup completed:")
    logger.info(f"  - Sessions deleted: {sessions_deleted}")
    logger.info(f"  - Insights deleted: {insights_deleted}")
    logger.info(f"  - Reports deleted: {reports_deleted}")
    
    return sessions_deleted + insights_deleted + reports_deleted


def show_database_stats():
    """Display database statistics."""
    logger.info("Retrieving database statistics...")
    
    db = CoachingDatabase()
    stats = db.get_database_stats()
    
    if 'error' in stats:
        logger.error(f"Error retrieving stats: {stats['error']}")
        return False
    
    print("\n=== Coaching Database Statistics ===")
    print(f"Sessions: {stats.get('posture_sessions_count', 0)}")
    print(f"Coaching Insights: {stats.get('coaching_insights_count', 0)}")
    print(f"Generated Reports: {stats.get('generated_reports_count', 0)}")
    print(f"Players: {stats.get('players_count', 0)}")
    
    if 'earliest_session' in stats:
        print(f"Date Range: {stats['earliest_session']} to {stats['latest_session']}")
    
    if 'database_size_mb' in stats:
        print(f"Database Size: {stats['database_size_mb']} MB")
    
    print(f"Last Updated: {stats.get('timestamp', 'Unknown')}")
    print("=" * 40)
    
    return True


def initialize_database():
    """Initialize the database schema."""
    logger.info("Initializing database schema...")
    
    db_setup = DatabaseSetup()
    db_setup.create_database()
    
    if db_setup.verify_schema():
        logger.info("Database initialized successfully")
        return True
    else:
        logger.error("Database initialization failed")
        return False


def health_check():
    """Perform health check on all coaching services."""
    logger.info("Performing health check...")
    
    db = CoachingDatabase()
    health_status = db.health_check()
    
    if health_status['status'] == 'healthy':
        logger.info("✓ Database health check passed")
        print(f"Database: {health_status['status']}")
        if 'stats' in health_status:
            stats = health_status['stats']
            print(f"  - Total sessions: {stats.get('posture_sessions_count', 0)}")
            print(f"  - Total insights: {stats.get('coaching_insights_count', 0)}")
        return True
    else:
        logger.error(f"✗ Database health check failed: {health_status.get('error', 'Unknown error')}")
        return False


def main():
    """Main entry point for maintenance script."""
    parser = argparse.ArgumentParser(description='Coaching Data Maintenance Script')
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Cleanup command
    cleanup_parser = subparsers.add_parser('cleanup', help='Clean up old data')
    cleanup_parser.add_argument(
        '--days', 
        type=int, 
        default=90, 
        help='Number of days of data to keep (default: 90)'
    )
    
    # Stats command
    subparsers.add_parser('stats', help='Show database statistics')
    
    # Initialize command
    subparsers.add_parser('init', help='Initialize database schema')
    
    # Health check command
    subparsers.add_parser('health', help='Perform health check')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    try:
        if args.command == 'cleanup':
            total_deleted = cleanup_old_data(args.days)
            print(f"Cleanup completed. {total_deleted} records deleted.")
            return 0
            
        elif args.command == 'stats':
            if show_database_stats():
                return 0
            else:
                return 1
                
        elif args.command == 'init':
            if initialize_database():
                print("Database initialized successfully.")
                return 0
            else:
                print("Database initialization failed.")
                return 1
                
        elif args.command == 'health':
            if health_check():
                print("Health check passed.")
                return 0
            else:
                print("Health check failed.")
                return 1
                
    except Exception as e:
        logger.error(f"Command failed: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())