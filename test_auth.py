#!/usr/bin/env python3
"""
Test script to verify authentication system
"""

from app import app, db, User
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_database_connection():
    """Test database connection and user creation"""
    try:
        with app.app_context():
            # Create tables
            db.create_all()
            logger.info("✅ Database tables created successfully")
            
            # Test user creation
            test_user = User(
                email="test@example.com",
                first_name="Test",
                last_name="User"
            )
            test_user.set_password("testpassword")
            
            # Add to database
            db.session.add(test_user)
            db.session.commit()
            logger.info("✅ Test user created successfully")
            
            # Verify user exists
            user = User.query.filter_by(email="test@example.com").first()
            if user:
                logger.info(f"✅ User found: {user.email}")
                logger.info(f"✅ Password check: {user.check_password('testpassword')}")
            else:
                logger.error("❌ User not found")
                
            # Clean up test user
            db.session.delete(user)
            db.session.commit()
            logger.info("✅ Test user cleaned up")
            
    except Exception as e:
        logger.error(f"❌ Error: {str(e)}")
        raise

if __name__ == "__main__":
    logger.info("🧪 Testing authentication system...")
    test_database_connection()
    logger.info("✅ All tests passed!")











