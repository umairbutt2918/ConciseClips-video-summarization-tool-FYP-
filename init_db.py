#!/usr/bin/env python3
"""
Database initialization script for ConciseClips
Run this script to create the database tables
"""

from app import app, db, User
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def init_database():
    """Initialize the database with all tables"""
    try:
        with app.app_context():
            # Create all tables
            db.create_all()
            logger.info("✅ Database tables created successfully")
            
            # Check if any users exist
            user_count = User.query.count()
            logger.info(f"📊 Current user count: {user_count}")
            
            if user_count == 0:
                logger.info("ℹ️  No users found. You can now register a new user.")
            else:
                logger.info("ℹ️  Users found in database.")
                
    except Exception as e:
        logger.error(f"❌ Error initializing database: {str(e)}")
        raise

if __name__ == "__main__":
    logger.info("🚀 Initializing ConciseClips database...")
    init_database()
    logger.info("✅ Database initialization complete!")
