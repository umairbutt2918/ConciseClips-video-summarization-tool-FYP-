"""
Authentication routes for ConciseClips
This file contains all the authentication endpoints
"""

from flask import request, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import jwt
from functools import wraps
import logging
import os
from datetime import datetime

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def _log_activity(event: str, message: str):
    try:
        ts = datetime.utcnow().isoformat()
        line = f"{ts} | {event} | {message}\n"
        base_dir = os.path.dirname(os.path.abspath(__file__))
        log_path = os.path.join(base_dir, "Activity.txt")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception as e:
        logger.warning(f"Failed to write Activity.txt: {e}")

def register_auth_routes(app, db, User):
    """Register all authentication routes with the Flask app"""
    
    # JWT token functions
    def generate_token(user_id):
        """Generate JWT token for user"""
        payload = {
            'user_id': user_id,
            'exp': datetime.utcnow() + timedelta(days=7)  # Token expires in 7 days
        }
        return jwt.encode(payload, app.config['SECRET_KEY'], algorithm='HS256')

    def verify_token(token):
        """Verify JWT token and return user_id"""
        try:
            payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            return payload['user_id']
        except jwt.ExpiredSignatureError:
            return None
        except jwt.InvalidTokenError:
            return None

    # Authentication decorator
    def token_required(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            # Handle OPTIONS requests for CORS preflight
            if request.method == 'OPTIONS':
                return handle_options()
            
            token = None
            
            # Check for token in Authorization header
            if 'Authorization' in request.headers:
                auth_header = request.headers['Authorization']
                try:
                    token = auth_header.split(" ")[1]  # Bearer <token>
                except IndexError:
                    return jsonify({'message': 'Invalid token format'}), 401
            
            if not token:
                return jsonify({'message': 'Token is missing'}), 401
            
            try:
                user_id = verify_token(token)
                if user_id is None:
                    return jsonify({'message': 'Token is invalid'}), 401
                
                current_user = User.query.get(user_id)
                if not current_user or not current_user.is_active:
                    return jsonify({'message': 'User not found or inactive'}), 401
                    
            except Exception as e:
                return jsonify({'message': 'Token is invalid'}), 401
            
            return f(current_user, *args, **kwargs)
        
        return decorated

    # Handle OPTIONS requests for CORS
    def handle_options():
        return '', 200

    # Routes
    @app.route('/api/auth/register', methods=['POST', 'OPTIONS'])
    def register():
        """User registration endpoint"""
        if request.method == 'OPTIONS':
            return handle_options()
        
        try:
            data = request.get_json()
            
            # Validate required fields
            required_fields = ['email', 'password', 'first_name', 'last_name']
            for field in required_fields:
                if not data.get(field):
                    return jsonify({'error': f'{field} is required'}), 400
            
            # Check if user already exists
            if User.query.filter_by(email=data['email']).first():
                return jsonify({'error': 'User with this email already exists'}), 409
            
            # Validate password strength
            if len(data['password']) < 6:
                return jsonify({'error': 'Password must be at least 6 characters long'}), 400
            
            # Validate email format
            if '@' not in data['email'] or '.' not in data['email']:
                return jsonify({'error': 'Invalid email format'}), 400
            
            # Create new user
            user = User(
                email=data['email'],
                first_name=data['first_name'],
                last_name=data['last_name'],
                bio=data.get('bio', '')
            )
            user.set_password(data['password'])
            
            db.session.add(user)
            db.session.commit()
            
            # Generate token
            token = generate_token(user.id)
            
            logger.info(f"New user registered: {user.email}")
            _log_activity("USER_REGISTER", f"{user.email}")
            
            return jsonify({
                'message': 'User created successfully',
                'user': user.to_dict(),
                'token': token
            }), 201
            
        except Exception as e:
            logger.error(f"Registration error: {str(e)}")
            db.session.rollback()
            return jsonify({'error': 'Registration failed'}), 500

    @app.route('/api/auth/login', methods=['POST', 'OPTIONS'])
    def login():
        """User login endpoint"""
        if request.method == 'OPTIONS':
            return handle_options()
        
        try:
            data = request.get_json()
            
            # Validate required fields
            if not data.get('email') or not data.get('password'):
                return jsonify({'error': 'Email and password are required'}), 400
            
            # Find user by email
            user = User.query.filter_by(email=data['email']).first()
            
            if not user or not user.check_password(data['password']):
                return jsonify({'error': 'Invalid email or password'}), 401
            
            if not user.is_active:
                return jsonify({'error': 'Account is deactivated'}), 401
            
            # Generate token
            token = generate_token(user.id)
            
            logger.info(f"User logged in: {user.email}")
            _log_activity("USER_LOGIN", f"{user.email}")
            
            return jsonify({
                'message': 'Login successful',
                'user': user.to_dict(),
                'token': token
            }), 200
            
        except Exception as e:
            logger.error(f"Login error: {str(e)}")
            return jsonify({'error': 'Login failed'}), 500

    @app.route('/api/auth/logout', methods=['POST', 'OPTIONS'])
    @token_required
    def logout(current_user):
        """User logout endpoint"""
        # In a real application, you might want to blacklist the token
        # For now, we'll just return a success message
        logger.info(f"User logged out: {current_user.email}")
        _log_activity("USER_LOGOUT", f"{current_user.email}")
        return jsonify({'message': 'Logout successful'}), 200

    @app.route('/api/auth/profile', methods=['GET', 'OPTIONS'])
    @token_required
    def get_profile(current_user):
        """Get user profile"""
        return jsonify({
            'user': current_user.to_dict()
        }), 200

    @app.route('/api/auth/profile', methods=['PUT', 'OPTIONS'])
    @token_required
    def update_profile(current_user):
        """Update user profile"""
        try:
            data = request.get_json()
            
            # Update allowed fields
            if 'first_name' in data:
                current_user.first_name = data['first_name']
            if 'last_name' in data:
                current_user.last_name = data['last_name']
            if 'bio' in data:
                current_user.bio = data['bio']
            
            current_user.updated_at = datetime.utcnow()
            db.session.commit()
            
            logger.info(f"Profile updated for user: {current_user.email}")
            
            return jsonify({
                'message': 'Profile updated successfully',
                'user': current_user.to_dict()
            }), 200
            
        except Exception as e:
            logger.error(f"Profile update error: {str(e)}")
            db.session.rollback()
            return jsonify({'error': 'Profile update failed'}), 500

    @app.route('/api/auth/verify', methods=['POST', 'OPTIONS'])
    def verify_token_endpoint():
        """Verify if token is valid"""
        if request.method == 'OPTIONS':
            return handle_options()
        
        # Check for token in Authorization header
        token = None
        if 'Authorization' in request.headers:
            auth_header = request.headers['Authorization']
            try:
                token = auth_header.split(" ")[1]  # Bearer <token>
            except IndexError:
                return jsonify({'message': 'Invalid token format'}), 401
        
        if not token:
            return jsonify({'message': 'Token is missing'}), 401
        
        try:
            user_id = verify_token(token)
            if user_id is None:
                return jsonify({'message': 'Token is invalid'}), 401
            
            current_user = User.query.get(user_id)
            if not current_user or not current_user.is_active:
                return jsonify({'message': 'User not found or inactive'}), 401
                
        except Exception as e:
            return jsonify({'message': 'Token is invalid'}), 401
        
        return jsonify({
            'valid': True,
            'user': current_user.to_dict()
        }), 200