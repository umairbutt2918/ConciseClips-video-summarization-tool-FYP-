from flask import Flask, jsonify, request, Response, stream_with_context
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
import logging
import os
from datetime import datetime
from werkzeug.utils import secure_filename
import uuid
import threading
import time
import sys
import io
from typing import Optional, Dict, Any, List
import jwt
import json

from dotenv import load_dotenv

try:
    import psutil  # Optional; used for admin system metrics
except ImportError:
    psutil = None

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Load environment variables (prefers .env, falls back to admin.env if present)
load_dotenv()
load_dotenv("admin.env")


def log_activity(event: str, message: str):
    """Append activity entry to Activity.txt"""
    try:
        ts = datetime.utcnow().isoformat()
        line = f"{ts} | {event} | {message}\n"
        base_dir = os.path.dirname(os.path.abspath(__file__))
        log_path = os.path.join(base_dir, "Activity.txt")
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line)
    except Exception as e:
        logger.warning(f"Failed to write Activity.txt: {e}")

# Configure Unicode handling
import sys
if sys.platform == 'win32':
    # Set UTF-8 encoding for Windows
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except:
        # If reconfigure fails, just continue without changing encoding
        pass

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///conciseclips.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-change-this-in-production')
app.config['ADMIN_SECRET'] = os.environ.get('ADMIN_SECRET', 'admin-secret')

# Initialize database
db = SQLAlchemy(app)

# Enable CORS for frontend communication
CORS(app, origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:3001", "http://127.0.0.1:3001"], supports_credentials=True)


# --- Admin helpers ---

def _require_admin(request):
    """
    Simple admin guard using a shared secret header.
    In production, replace with proper JWT/role-based auth.
    """
    admin_secret = app.config.get('ADMIN_SECRET')
    provided = request.headers.get('X-Admin-Secret') or request.args.get('admin_secret')
    if not admin_secret or provided != admin_secret:
        logger.warning("Admin access denied: invalid or missing admin secret")
        return False
    return True


def _collect_system_metrics() -> Dict[str, Any]:
    """Return lightweight system metrics; falls back to safe defaults if psutil unavailable."""
    metrics = {
        "cpu_usage": None,
        "memory_usage": None,
        "storage_usage": None,
        "network_bandwidth": None,
    }
    try:
        if psutil:
            metrics["cpu_usage"] = round(psutil.cpu_percent(interval=0.1), 2)
            mem = psutil.virtual_memory()
            metrics["memory_usage"] = round(mem.percent, 2)
            disk = psutil.disk_usage('/')
            metrics["storage_usage"] = round(disk.percent, 2)
            net = psutil.net_io_counters()
            metrics["network_bandwidth"] = {
                "bytes_sent": net.bytes_sent,
                "bytes_recv": net.bytes_recv,
            }
        else:
            metrics.update({
                "cpu_usage": 0,
                "memory_usage": 0,
                "storage_usage": 0,
                "network_bandwidth": {"bytes_sent": 0, "bytes_recv": 0},
            })
    except Exception as e:
        logger.error(f"Failed to collect system metrics: {e}")
    return metrics


def _list_videos_with_status() -> List[Dict[str, Any]]:
    """List videos from output_files_db with simple status derived from files present."""
    videos = []
    db_dir = "output_files_db"
    def scan_base(base_dir, user_prefix=None):
        if not os.path.exists(base_dir):
            return
        for video_folder in os.listdir(base_dir):
            video_path = os.path.join(base_dir, video_folder)
            if not os.path.isdir(video_path):
                continue
            status = "completed"
            text_summary_dir = os.path.join(video_path, "text_summary")
            if not os.path.exists(text_summary_dir):
                status = "processing"
            summary_count = 0
            if os.path.exists(text_summary_dir):
                summary_count = len([f for f in os.listdir(text_summary_dir) if f.endswith("_summary.txt")])
            created_at = datetime.fromtimestamp(os.path.getctime(video_path)).isoformat()
            # Lookup user name if possible
            user_name = None
            try:
                if user_prefix:
                    user_obj = User.query.get(int(user_prefix))
                    if user_obj:
                        user_name = f"{user_obj.first_name} {user_obj.last_name}".strip()
            except Exception:
                pass

            videos.append({
                "id": video_folder if not user_prefix else f"{user_prefix}/{video_folder}",
                "title": video_folder,
                "user_id": user_prefix,
                "user_name": user_name,
                "status": status,
                "summary_count": summary_count,
                "created_at": created_at,
            })
    # support user-scoped directories: output_files_db/<user_id>/<video_name>
    if os.path.exists(db_dir):
        for entry in os.listdir(db_dir):
            entry_path = os.path.join(db_dir, entry)
            if os.path.isdir(entry_path):
                # treat as user folder containing videos
                scan_base(entry_path, user_prefix=entry)
            else:
                # legacy flat structure
                continue
    return videos


def get_current_user_from_token() -> Optional["User"]:
    """Return the authenticated user based on Bearer token, or None."""
    auth_header = request.headers.get('Authorization', '')
    parts = auth_header.split()
    if len(parts) != 2 or parts[0].lower() != 'bearer':
        return None
    token = parts[1]
    try:
        payload = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
        user_id = payload.get('user_id')
        if not user_id:
            return None
        return User.query.get(user_id)
    except Exception as e:
        logger.warning(f"Token decode failed: {e}")
        return None

# User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    bio = db.Column(db.Text, nullable=True)
    role = db.Column(db.String(50), default="user")  # roles: user|admin
    status = db.Column(db.String(20), default="active")  # active|inactive|suspended
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<User {self.email}>'
    
    def set_password(self, password):
        """Hash and set password"""
        from werkzeug.security import generate_password_hash
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check if provided password matches hash"""
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert user to dictionary for JSON response"""
        return {
            'id': self.id,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'bio': self.bio,
            'role': self.role,
            'status': self.status,
            'created_at': self.created_at.isoformat(),
            'is_active': self.is_active
        }

@app.route('/')
def home():
    """Basic health check endpoint"""
    return jsonify({
        "status": "success",
        "message": "ConciseClips API is running",
        "version": "1.0.0"
    })

@app.route('/health')
def health_check():
    """Health check endpoint for monitoring"""
    return jsonify({
        "status": "healthy",
        "service": "ConciseClips Backend",
        "timestamp": "2024-01-01T00:00:00Z"
    })

@app.route('/api/status')
def api_status():
    """API status endpoint"""
    return jsonify({
        "api_status": "active",
        "endpoints": [
            "/",
            "/health", 
            "/api/status",
            "/api/auth/register",
            "/api/auth/login",
            "/api/auth/logout",
            "/api/auth/profile"
        ],
        "ready": True
    })

# -------------------------
# Admin APIs (Phase A)
# -------------------------


@app.route('/api/admin/login', methods=['POST'])
def admin_login():
    """Minimal admin login using shared secret; returns a lightweight token echo."""
    data = request.get_json() or {}
    provided = data.get('secret') or request.headers.get('X-Admin-Secret')
    if provided != app.config.get('ADMIN_SECRET'):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"token": provided, "role": "admin"}), 200


@app.route('/api/admin/profile', methods=['GET'])
def admin_profile():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"role": "admin", "email": "admin@conciseclips.local"}), 200


@app.route('/api/admin/users', methods=['GET'])
def admin_users():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    role_filter = request.args.get('role')
    status_filter = request.args.get('status')
    search = request.args.get('search', '').lower()
    users = User.query.all()
    results = []
    for u in users:
        if role_filter and u.role != role_filter:
            continue
        if status_filter and u.status != status_filter:
            continue
        if search and search not in u.email.lower() and search not in u.first_name.lower() and search not in u.last_name.lower():
            continue
        results.append(u.to_dict())
    return jsonify({"users": results}), 200


@app.route('/api/admin/users/<int:user_id>', methods=['PUT', 'DELETE'])
def admin_update_user(user_id):
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    user = User.query.get(user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    if request.method == 'PUT':
        data = request.get_json() or {}
        role = data.get('role')
        status = data.get('status')
        if role:
            user.role = role
        if status:
            user.status = status
        db.session.commit()
        return jsonify({"message": "User updated", "user": user.to_dict()}), 200
    else:
        # Soft delete: mark inactive
        user.is_active = False
        user.status = "suspended"
        db.session.commit()
        return jsonify({"message": "User suspended"}), 200


@app.route('/api/admin/videos', methods=['GET'])
def admin_videos():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    videos = _list_videos_with_status()
    return jsonify({"videos": videos}), 200


@app.route('/api/admin/videos/<string:video_id>/moderate', methods=['PUT'])
def admin_moderate_video(video_id):
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    action = (request.get_json() or {}).get('action', 'review')
    return jsonify({"message": f"Video {video_id} marked as {action}"}), 200


@app.route('/api/admin/videos/<path:video_id>', methods=['DELETE'])
def admin_delete_video(video_id):
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    base_dir = "output_files_db"
    target_path = None
    # video_id may include user prefix: "<user>/<video>"
    if "/" in video_id:
        target_path = os.path.join(base_dir, video_id)
    else:
        # attempt to find video across user dirs
        for user_folder in os.listdir(base_dir) if os.path.exists(base_dir) else []:
            candidate = os.path.join(base_dir, user_folder, video_id)
            if os.path.exists(candidate):
                target_path = candidate
                break
    if not target_path or not os.path.exists(target_path):
        return jsonify({"error": "Video not found"}), 404
    try:
        shutil.rmtree(target_path)
        return jsonify({"message": f"Deleted video {video_id}"}), 200
    except Exception as e:
        logger.error(f"Failed to delete video {video_id}: {e}")
        return jsonify({"error": f"Delete failed: {str(e)}"}), 500


@app.route('/api/admin/quizzes/<path:quiz_filename>', methods=['DELETE'])
def admin_delete_quiz(quiz_filename):
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    user_id = request.args.get("user_id")
    if not user_id:
        return jsonify({"error": "user_id is required"}), 400
    quiz_path = os.path.join("quiz_db", str(user_id), quiz_filename)
    if not os.path.exists(quiz_path):
        return jsonify({"error": "Quiz not found"}), 404
    try:
        os.remove(quiz_path)
        return jsonify({"message": f"Deleted quiz {quiz_filename} for user {user_id}"}), 200
    except Exception as e:
        logger.error(f"Failed to delete quiz {quiz_filename}: {e}")
        return jsonify({"error": f"Delete failed: {str(e)}"}), 500


@app.route('/api/admin/system/metrics', methods=['GET'])
def admin_system_metrics():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    metrics = _collect_system_metrics()
    return jsonify({"metrics": metrics}), 200


@app.route('/api/admin/system/queue', methods=['GET'])
def admin_system_queue():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    pending = 0
    current_stage = processing_progress.get("stage_name", "")
    status = processing_progress.get("status", "")
    if status and "Processing" in status:
        pending = 1
    return jsonify({
        "queue": {"pending": pending, "current_stage": current_stage, "status": status}
    }), 200


@app.route('/api/admin/analytics/overview', methods=['GET'])
def admin_analytics_overview():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    user_count = User.query.count()
    videos = _list_videos_with_status()
    quiz_count = 0
    quiz_base = "quiz_db"
    if os.path.exists(quiz_base):
        for user_folder in os.listdir(quiz_base):
            user_path = os.path.join(quiz_base, user_folder)
            if not os.path.isdir(user_path):
                continue
            quiz_count += len([f for f in os.listdir(user_path) if f.endswith(".json")])
    avg_processing_time = processing_progress.get("duration", 0) if isinstance(processing_progress, dict) else 0
    return jsonify({
        "users": user_count,
        "videos": len(videos),
        "quizzes": quiz_count,
        "avg_processing_time": avg_processing_time
    }), 200


@app.route('/api/admin/quizzes', methods=['GET'])
def admin_quizzes():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    quizzes = []
    base_dir = "quiz_db"
    if os.path.exists(base_dir):
        for user_folder in os.listdir(base_dir):
            user_path = os.path.join(base_dir, user_folder)
            if not os.path.isdir(user_path):
                continue
            user_name = None
            try:
                user_obj = User.query.get(int(user_folder))
                if user_obj:
                    user_name = f"{user_obj.first_name} {user_obj.last_name}".strip()
            except Exception:
                pass
            for filename in os.listdir(user_path):
                if not filename.endswith(".json"):
                    continue
                quiz_path = os.path.join(user_path, filename)
                try:
                    with open(quiz_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    latest_attempt = data["attempts"][-1] if data.get("attempts") else None
                    quizzes.append({
                        "quiz_id": data.get("quiz_id"),
                        "quiz_filename": filename,
                        "video_name": data.get("video_name"),
                        "user_id": user_folder,
                            "user_name": user_name,
                        "created_at": data.get("created_at"),
                        "num_questions": data.get("num_questions"),
                        "status": data.get("status", "unsolved"),
                        "latest_score": latest_attempt.get("score") if latest_attempt else None,
                    })
                except Exception as e:
                    logger.warning(f"Failed to read quiz {quiz_path}: {e}")
                    continue
    quizzes.sort(key=lambda x: x.get("created_at", "") or "", reverse=True)
    return jsonify({"quizzes": quizzes}), 200


@app.route('/api/admin/analytics/activity', methods=['GET'])
def admin_analytics_activity():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    activity = []
    log_path = "Activity.txt"
    try:
        if os.path.exists(log_path):
            with open(log_path, "r", encoding="utf-8") as f:
                lines = f.readlines()[-50:]  # latest 50 entries
            for line in reversed(lines):
                parts = line.strip().split(" | ", 2)
                if len(parts) == 3:
                    ts, event, message = parts
                    activity.append({"time": ts, "level": event, "message": message})
    except Exception as e:
        logger.warning(f"Failed to read Activity.txt: {e}")
    return jsonify({"activity": activity}), 200


@app.route('/api/admin/analytics/popular', methods=['GET'])
def admin_analytics_popular():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    videos = _list_videos_with_status()
    popular = videos[:5]
    return jsonify({"popular": popular}), 200


@app.route('/api/admin/models', methods=['GET'])
def admin_models():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    models_info = [
        {"name": "Whisper", "version": "latest", "status": "ready"},
        {"name": "BART", "version": "facebook/bart-large-cnn", "status": "ready"},
        {"name": "Llama Quiz", "version": "local", "status": "ready"},
    ]
    return jsonify({"models": models_info}), 200


@app.route('/api/admin/models/refresh', methods=['POST'])
def admin_models_refresh():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"message": "Model refresh triggered (stub)"}), 200


@app.route('/api/admin/models/test', methods=['POST'])
def admin_models_test():
    if not _require_admin(request):
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"message": "Model health check triggered (stub)"}), 200


@app.route('/api/warmup', methods=['POST'])
def warmup_models():
    """
    Warm up quiz generation models by running a tiny dummy prompt.
    Hit this once after deploy to avoid first-call latency.
    """
    try:
        from quiz_gen import generate_quiz_with_openai, _llama_model

        # Minimal summary to warm the pipeline
        dummy_summary = "This is a short summary about a generic topic."

        # If llama model exists, ensure it is loaded
        if _llama_model is None:
            # Accessing will trigger lazy load inside quiz_gen
            generate_quiz_with_openai(dummy_summary, 1, True, False, progress_callback=None)
        else:
            generate_quiz_with_openai(dummy_summary, 1, True, False, progress_callback=None)

        return jsonify({"message": "Warmup completed"}), 200
    except Exception as e:
        logger.error(f"Warmup failed: {e}")
        return jsonify({"error": f"Warmup failed: {str(e)}"}), 500

# Import and register routes after app is fully initialized
from routes import register_auth_routes
register_auth_routes(app, db, User)

# File upload configuration
UPLOAD_FOLDER = 'input_videos'
ALLOWED_EXTENSIONS = {'mp4', 'mov', 'avi'}
MAX_FILE_SIZE = 2 * 1024 * 1024 * 1024  # 2GB

# Ensure upload directory exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Global progress storage for downloads
download_progress = {}

# Global progress storage for video processing
processing_progress = {
    'stage': 0,
    'total_stages': 8,
    'current_stage': 'Initializing...',
    'message': 'Starting video processing...',
    'completed': False,
    'error': None
}

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/api/upload', methods=['POST'])
def upload_file():
    """Handle video file uploads"""
    try:
        # Check if file is present
        if 'file' not in request.files:
            return jsonify({'error': 'No file provided'}), 400
        
        file = request.files['file']
        
        # Check if file is selected
        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400
        
        # Check file type
        if not allowed_file(file.filename):
            return jsonify({'error': 'Invalid file type. Only MP4, MOV, and AVI files are allowed'}), 400
        
        # Check file size
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > MAX_FILE_SIZE:
            return jsonify({'error': 'File too large. Maximum size is 2GB'}), 400
        
        # Generate unique filename to avoid conflicts
        original_filename = secure_filename(file.filename)
        name, ext = os.path.splitext(original_filename)
        unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
        
        # Save file
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        file.save(file_path)
        
        logger.info(f"File uploaded successfully: {unique_filename}")
        
        return jsonify({
            'message': 'File uploaded successfully',
            'filename': unique_filename,
            'size': file_size
        }), 200
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        return jsonify({'error': 'Upload failed'}), 500

@app.route('/api/youtube-download', methods=['POST'])
def download_youtube():
    """Handle YouTube video downloads"""
    try:
        data = request.get_json()
        youtube_url = data.get('url')
        
        if not youtube_url:
            return jsonify({'error': 'YouTube URL is required'}), 400
        
        # Validate YouTube URL
        if not ('youtube.com' in youtube_url or 'youtu.be' in youtube_url):
            return jsonify({'error': 'Invalid YouTube URL'}), 400
        
        # Generate a unique download ID
        download_id = str(uuid.uuid4())
        download_progress[download_id] = {
            'progress': 0,
            'status': 'Starting download...',
            'completed': False,
            'error': None
        }
        
        # Start download in a separate thread
        def download_thread():
            try:
                from video_download import download_youtube_video, create_progress_callback
                
                # Create progress callback
                progress_callback = create_progress_callback(download_progress[download_id])
                
                # Download the video
                result = download_youtube_video(youtube_url, progress_callback)
                
                if result:
                    download_progress[download_id]['status'] = 'Download completed!'
                    download_progress[download_id]['completed'] = True
                    logger.info(f"YouTube video downloaded successfully: {youtube_url}")
                else:
                    download_progress[download_id]['error'] = 'Download failed'
                    
            except Exception as e:
                download_progress[download_id]['error'] = str(e)
                logger.error(f"YouTube download error: {str(e)}")
        
        # Start the download thread
        thread = threading.Thread(target=download_thread)
        thread.start()
        
        return jsonify({
            'message': 'Download started',
            'download_id': download_id
        }), 200
            
    except Exception as e:
        logger.error(f"YouTube download error: {str(e)}")
        return jsonify({'error': 'Download failed'}), 500

@app.route('/api/youtube-progress/<download_id>')
def get_download_progress(download_id):
    """Get download progress for a specific download"""
    if download_id not in download_progress:
        return jsonify({'error': 'Download not found'}), 404
    
    progress_data = download_progress[download_id]
    
    # Clean up completed downloads after 5 minutes
    if progress_data.get('completed') and 'cleanup_time' not in progress_data:
        progress_data['cleanup_time'] = time.time()
    elif 'cleanup_time' in progress_data and time.time() - progress_data['cleanup_time'] > 300:
        del download_progress[download_id]
    
    return jsonify(progress_data), 200

@app.route('/api/process-video', methods=['POST'])
def process_video():
    """Handle video processing with summarization"""
    try:
        data = request.get_json()
        summary_length = data.get('summary_length', 50)  # Default to 50%
        include_timestamps = data.get('include_timestamps', True)
        use_cnn_keyframes = data.get('use_cnn_keyframes', False)
        current_user = get_current_user_from_token()
        user_id = current_user.id if current_user else None
        
        # Convert percentage to decimal (50 -> 0.5)
        summary_length_decimal = summary_length / 100
        
        # Reset progress
        global processing_progress
        processing_progress = {
            'stage': 0,
            'total_stages': 8,
            'current_stage': 'Initializing...',
            'message': 'Starting video processing...',
            'completed': False,
            'error': None
        }
        
        logger.info(
            f"Starting video processing with summary_length: {summary_length_decimal}, "
            f"timestamps: {include_timestamps}, use_cnn_keyframes: {use_cnn_keyframes}"
        )
        
        # Start processing in a separate thread
        def processing_thread():
            try:
                print("Starting video processing...")
                print(
                    f"Summary length: {summary_length_decimal}, "
                    f"Timestamps: {include_timestamps}, Use CNN keyframes: {use_cnn_keyframes}"
                )
                log_activity("SUMMARY_START", f"user={user_id}, summary_length={summary_length_decimal}, timestamps={include_timestamps}, cnn_keyframes={use_cnn_keyframes}")
                
                # Import main.py functions directly
                from main import main
                
                # Update progress function to work with Flask app
                def update_progress(stage, stage_name, message):
                    global processing_progress
                    processing_progress['stage'] = stage
                    processing_progress['current_stage'] = stage_name
                    processing_progress['message'] = message
                    processing_progress['completed'] = stage == 8
                    print(f"Progress: {stage}/8 - {stage_name}: {message}")
                
                # Set working directory to ensure proper file paths
                import os
                original_cwd = os.getcwd()
                app_dir = os.path.dirname(os.path.abspath(__file__))
                os.chdir(app_dir)
                print(f"DEBUG: Changed working directory to: {app_dir}")
                
                # Set environment variables for video processing
                os.environ['PYTHONPATH'] = app_dir
                os.environ['FFMPEG_BINARY'] = 'ffmpeg'  # Ensure FFMPEG is available
                print(f"DEBUG: Set PYTHONPATH to: {app_dir}")
                
                try:
                    # Debug: Show current environment
                    print(f"DEBUG: Current working directory: {os.getcwd()}")
                    print(f"DEBUG: Python path: {os.environ.get('PYTHONPATH', 'Not set')}")
                    print(f"DEBUG: FFMPEG binary: {os.environ.get('FFMPEG_BINARY', 'Not set')}")
                    
                    # Check if required directories exist
                    print(f"DEBUG: input_videos exists: {os.path.exists('input_videos')}")
                    print(f"DEBUG: output_files exists: {os.path.exists('output_files')}")
                    if os.path.exists('output_files'):
                        print(f"DEBUG: output_files contents: {os.listdir('output_files')}")
                    
                    # Run the main processing function directly
                    print("Executing video processing...")
                    result = main(
                        summary_length=summary_length_decimal,
                        include_timestamps=include_timestamps,
                        use_cnn_keyframes=use_cnn_keyframes,
                        progress_callback=update_progress,
                        user_id=user_id
                    )
                finally:
                    # Restore original working directory
                    os.chdir(original_cwd)
                    print(f"DEBUG: Restored working directory to: {original_cwd}")
                
                if result and len(result) >= 9:  # Check if we got the expected tuple
                    models, audio_files, transcription_files, summary_files, extracted_frames, caption_files, audio_timestamp_summaries, audio_summaries, video_summaries = result
                    
                    processing_progress['stage'] = 8
                    processing_progress['current_stage'] = 'Processing Complete'
                    processing_progress['message'] = 'All processing stages completed successfully'
                    processing_progress['completed'] = True
                    logger.info("Video processing completed successfully")
                    log_activity("SUMMARY_COMPLETE", f"user={user_id}, video={video_name}")
                    print(f"Progress: {processing_progress['stage']}/{processing_progress['total_stages']} - {processing_progress['current_stage']}")
                    
                    # Log what was created
                    print(f"Results: {len(audio_files)} audio files, {len(transcription_files)} transcriptions, {len(summary_files)} summaries")
                    print(f"Frames: {len(extracted_frames)} extracted, {len(caption_files)} captions")
                    print(f"Audio summaries: {len(audio_summaries)}, Video summaries: {len(video_summaries)}")
                else:
                    processing_progress['error'] = 'Processing failed - invalid result'
                    processing_progress['current_stage'] = 'Processing Failed'
                    processing_progress['message'] = 'Video processing failed - invalid result'
                    logger.error("Video processing failed - invalid result")
                    print("Error: Processing failed - invalid result")
                    log_activity("SUMMARY_FAIL", f"user={user_id}, video={video_name}")
                    
            except Exception as e:
                processing_progress['error'] = str(e)
                processing_progress['current_stage'] = 'Processing Failed'
                processing_progress['message'] = f'Error: {str(e)}'
                logger.error(f"Video processing error: {str(e)}")
                print(f"Error: {str(e)}")
        
        # Start the processing thread
        thread = threading.Thread(target=processing_thread)
        thread.start()
        
        return jsonify({
            'message': 'Video processing started',
            'summary_length': summary_length,
            'include_timestamps': include_timestamps,
            'use_cnn_keyframes': use_cnn_keyframes
        }), 200
            
    except Exception as e:
        logger.error(f"Video processing error: {str(e)}")
        return jsonify({'error': 'Video processing failed'}), 500

@app.route('/api/processing-progress')
def get_processing_progress():
    """Get video processing progress"""
    global processing_progress
    return jsonify(processing_progress), 200

@app.route('/api/summary-files')
def get_summary_files():
    """Get list of generated summary files from current processing output"""
    try:
        import os
        from pathlib import Path
        
        summary_files = {
            'transcription_summaries': [],
            'timestamp_summaries': [],
            'audio_summaries': [],
            'video_summaries': []
        }

        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401

        user_dir = os.path.join("output_files_db", str(current_user.id))
        if not os.path.exists(user_dir):
            return jsonify(summary_files), 200

        # Helper to keep only the latest file per logical base name
        import re

        def latest_by_logical_base(directory, predicate):
            """Return dict logical_base -> file info for newest file matching predicate."""
            results = {}
            if not os.path.exists(directory):
                return results

            for file in os.listdir(directory):
                if not predicate(file):
                    continue
                file_path = os.path.join(directory, file)
                if not os.path.isfile(file_path):
                    continue

                base_name, _ = os.path.splitext(file)
                m = re.match(r'^(.*)_[0-9a-fA-F]{8}$', base_name)
                logical_base = m.group(1) if m else base_name

                mtime = os.path.getmtime(file_path)
                existing = results.get(logical_base)
                if not existing or mtime > existing['mtime']:
                    results[logical_base] = {
                        'filename': file,
                        'path': file_path,
                        'size': os.path.getsize(file_path),
                        'mtime': mtime
                    }
            return results
        text_summary_dir = os.path.join(user_dir, "text_summary")
        text_latest = latest_by_logical_base(
            text_summary_dir,
            lambda f: f.endswith('_summary.txt')
        )
        ts_latest = latest_by_logical_base(
            text_summary_dir,
            lambda f: f.endswith('_audio_timestamps_summary.txt')
        )

        for info in text_latest.values():
            summary_files['transcription_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })

        for info in ts_latest.values():
            summary_files['timestamp_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })

        # Audio summaries
        audio_summary_dir = os.path.join(user_dir, "audio_summary")
        audio_latest = latest_by_logical_base(
            audio_summary_dir,
            lambda f: f.endswith('.wav')
        )
        for info in audio_latest.values():
            summary_files['audio_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })

        # Video summaries
        video_summary_dir = os.path.join(user_dir, "video_summary")
        video_latest = latest_by_logical_base(
            video_summary_dir,
            lambda f: f.endswith('.mp4')
        )
        for info in video_latest.values():
            summary_files['video_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })
        
        return jsonify(summary_files), 200
        
    except Exception as e:
        logger.error(f"Error fetching summary files: {str(e)}")
        return jsonify({'error': 'Failed to fetch summary files'}), 500

@app.route('/api/summary-files/<video_name>', methods=['GET'])
def get_video_summary_files(video_name):
    """Get list of summary files for a specific video from output_files_db"""
    try:
        import os
        
        summary_files = {
            'transcription_summaries': [],
            'timestamp_summaries': [],
            'audio_summaries': [],
            'video_summaries': []
        }

        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401

        # Helper: keep only newest file per logical base (handles hashed suffixes)
        import re

        def latest_by_logical_base(directory, predicate):
            results = {}
            if not os.path.exists(directory):
                return results
            for file in os.listdir(directory):
                if not predicate(file):
                    continue
                file_path = os.path.join(directory, file)
                if not os.path.isfile(file_path):
                    continue
                base_name, _ = os.path.splitext(file)
                m = re.match(r'^(.*)_[0-9a-fA-F]{8}$', base_name)
                logical_base = m.group(1) if m else base_name
                mtime = os.path.getmtime(file_path)
                existing = results.get(logical_base)
                if not existing or mtime > existing['mtime']:
                    results[logical_base] = {
                        'filename': file,
                        'path': file_path,
                        'size': os.path.getsize(file_path),
                        'mtime': mtime
                    }
            return results
        
        # Check in output_files_db/{user_id}/{video_name}/
        db_dir = os.path.join("output_files_db", str(current_user.id))
        video_path = os.path.join(db_dir, video_name)
        
        if not os.path.exists(video_path):
            return jsonify(summary_files), 200
        
        # Text summaries and timestamp summaries
        text_summary_dir = os.path.join(video_path, "text_summary")
        text_latest = latest_by_logical_base(
            text_summary_dir,
            lambda f: f.endswith('_summary.txt')
        )
        ts_latest = latest_by_logical_base(
            text_summary_dir,
            lambda f: f.endswith('_audio_timestamps_summary.txt')
        )
        for info in text_latest.values():
            summary_files['transcription_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })
        for info in ts_latest.values():
            summary_files['timestamp_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })
        
        # Audio summaries
        audio_summary_dir = os.path.join(video_path, "audio_summary")
        audio_latest = latest_by_logical_base(
            audio_summary_dir,
            lambda f: f.endswith('.wav')
        )
        for info in audio_latest.values():
            summary_files['audio_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })
        
        # Video summaries
        video_summary_dir = os.path.join(video_path, "video")
        video_latest = latest_by_logical_base(
            video_summary_dir,
            lambda f: f.endswith('.mp4')
        )
        for info in video_latest.values():
            summary_files['video_summaries'].append({
                'filename': info['filename'],
                'path': info['path'],
                'size': info['size'],
                'size_mb': round(info['size'] / (1024 * 1024), 2),
                'mtime': info['mtime']
            })
        
        return jsonify(summary_files), 200
        
    except Exception as e:
        logger.error(f"Error fetching video summary files: {str(e)}")
        return jsonify({'error': 'Failed to fetch video summary files'}), 500

@app.route('/api/download-summary/<path:file_path>')
def download_summary_file(file_path):
    """Download a summary file"""
    try:
        import os
        from flask import send_file
        
        # Security check - ensure file is within output_files or output_files_db directory
        if not (file_path.startswith('output_files/') or file_path.startswith('output_files_db/')):
            return jsonify({'error': 'Invalid file path'}), 400
        
        if not os.path.exists(file_path):
            return jsonify({'error': 'File not found'}), 404
        
        return send_file(file_path, as_attachment=True)
        
    except Exception as e:
        logger.error(f"Error downloading file {file_path}: {str(e)}")
        return jsonify({'error': 'Failed to download file'}), 500

@app.route('/api/videos', methods=['GET'])
def get_videos():
    """Get list of all videos from output_files_db"""
    try:
        import os
        from datetime import datetime
        
        videos = []
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401
        db_dir = os.path.join("output_files_db", str(current_user.id))
        
        if os.path.exists(db_dir):
            for video_folder in os.listdir(db_dir):
                video_path = os.path.join(db_dir, video_folder)
                if os.path.isdir(video_path):
                    # Check for summary files
                    text_summary_dir = os.path.join(video_path, "text_summary")
                    has_summary = False
                    summary_file = None
                    created_time = None
                    
                    if os.path.exists(text_summary_dir):
                        for file in os.listdir(text_summary_dir):
                            if file.endswith('_summary.txt') and not file.endswith('_audio_timestamps_summary.txt'):
                                has_summary = True
                                summary_file = os.path.join(text_summary_dir, file)
                                # Use the summary file's modification time for accurate sorting
                                if os.path.exists(summary_file):
                                    created_time = datetime.fromtimestamp(os.path.getmtime(summary_file))
                                break
                    
                    # Fallback to folder creation time if no summary file found
                    if created_time is None:
                        created_time = datetime.fromtimestamp(os.path.getctime(video_path))
                    
                    videos.append({
                        'name': video_folder,
                        'created_at': created_time.isoformat(),
                        'has_summary': has_summary,
                        'summary_file': summary_file
                    })
        
        # Sort by creation time (newest first)
        videos.sort(key=lambda x: x['created_at'], reverse=True)
        
        return jsonify({'videos': videos}), 200
        
    except Exception as e:
        logger.error(f"Error fetching videos: {str(e)}")
        return jsonify({'error': 'Failed to fetch videos'}), 500

@app.route('/api/summary-content/<video_name>', methods=['GET'])
def get_summary_content(video_name):
    """Get summary text content for a video"""
    try:
        import os
        
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401

        # Check if timestamps were included (query parameter)
        include_timestamps = request.args.get('include_timestamps', 'false').lower() == 'true'
        
        # Try to find summary file in user-scoped output_files_db/<user_id>/<video_name>
        db_dir = os.path.join("output_files_db", str(current_user.id))
        video_path = os.path.join(db_dir, video_name)
        
        summary_text = None
        summary_file_path = None
        
        if os.path.exists(video_path):
            text_summary_dir = os.path.join(video_path, "text_summary")
            if os.path.exists(text_summary_dir):
                # If timestamps requested, look for timestamp summary first
                if include_timestamps:
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_audio_timestamps_summary.txt'):
                            summary_file_path = os.path.join(text_summary_dir, file)
                            break
                
                # If not found or timestamps not requested, get regular summary
                if not summary_file_path:
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_summary.txt') and not file.endswith('_audio_timestamps_summary.txt'):
                            summary_file_path = os.path.join(text_summary_dir, file)
                            break
        
        # Fallback to current output_files
        if not summary_file_path:
            text_summary_dir = "output_files/text_summary"
            if os.path.exists(text_summary_dir):
                if include_timestamps:
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_audio_timestamps_summary.txt'):
                            summary_file_path = os.path.join(text_summary_dir, file)
                            break
                
                if not summary_file_path:
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_summary.txt') and not file.endswith('_audio_timestamps_summary.txt'):
                            summary_file_path = os.path.join(text_summary_dir, file)
                            break
        
        if summary_file_path and os.path.exists(summary_file_path):
            with open(summary_file_path, 'r', encoding='utf-8') as f:
                summary_text = f.read()
            
            # Remove metadata if present
            if '\n\ntotal_words:' in summary_text:
                summary_text = summary_text.split('\n\ntotal_words:')[0].strip()
            
            return jsonify({
                'video_name': video_name,
                'summary_text': summary_text,
                'has_timestamps': include_timestamps
            }), 200
        else:
            return jsonify({'error': 'Summary file not found'}), 404
        
    except Exception as e:
        logger.error(f"Error fetching summary content: {str(e)}")
        return jsonify({'error': 'Failed to fetch summary content'}), 500

@app.route('/api/video-summary/<video_name>', methods=['GET'])
def get_video_summary_path(video_name):
    """Get video summary file path for a video"""
    try:
        import os
        
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401

        # Try to find video summary in output_files_db
        db_dir = os.path.join("output_files_db", str(current_user.id))
        video_path = os.path.join(db_dir, video_name)
        
        video_summary_path = None
        
        if os.path.exists(video_path):
            video_summary_dir = os.path.join(video_path, "video")
            if os.path.exists(video_summary_dir):
                for file in os.listdir(video_summary_dir):
                    if file.endswith('_video_summary.mp4'):
                        video_summary_path = os.path.join(video_summary_dir, file)
                        break
        
        # Fallback to current output_files
        if not video_summary_path:
            video_summary_dir = "output_files/video"
            if os.path.exists(video_summary_dir):
                for file in os.listdir(video_summary_dir):
                    if file.endswith('_video_summary.mp4'):
                        video_summary_path = os.path.join(video_summary_dir, file)
                        break
        
        if video_summary_path and os.path.exists(video_summary_path):
            return jsonify({
                'video_name': video_name,
                'video_summary_path': video_summary_path
            }), 200
        else:
            return jsonify({'error': 'Video summary not found'}), 404
        
    except Exception as e:
        logger.error(f"Error fetching video summary: {str(e)}")
        return jsonify({'error': 'Failed to fetch video summary'}), 500

@app.route('/api/quiz/generate', methods=['POST'])
def generate_quiz():
    """Generate quiz from summary text with progress updates via SSE"""
    def generate():
        try:
            import json
            import uuid
            from datetime import datetime
            
            data = request.get_json()
            video_name = data.get('video_name')
            num_questions = int(data.get('num_questions', 5))
            include_mcq = data.get('include_mcq', True)
            include_true_false = data.get('include_true_false', True)
            current_user = get_current_user_from_token()
            if not current_user:
                yield f"data: {json.dumps({'error': 'Unauthorized'})}\n\n"
                return
            
            if not video_name:
                yield f"data: {json.dumps({'error': 'Video name is required'})}\n\n"
                return
            
            # Get summary text by reading file directly
            summary_text = None
            summary_file_path = None
            
            # Try to find summary file in user-scoped output_files_db/<user_id>/<video_name>
            db_dir = os.path.join("output_files_db", str(current_user.id))
            video_path = os.path.join(db_dir, video_name)
            
            if os.path.exists(video_path):
                text_summary_dir = os.path.join(video_path, "text_summary")
                if os.path.exists(text_summary_dir):
                    for file in os.listdir(text_summary_dir):
                        if file.endswith('_summary.txt') and not file.endswith('_audio_timestamps_summary.txt'):
                            summary_file_path = os.path.join(text_summary_dir, file)
                            break
            
            # Fallback disabled for user scoping: do not read shared output_files
            
            if summary_file_path and os.path.exists(summary_file_path):
                with open(summary_file_path, 'r', encoding='utf-8') as f:
                    summary_text = f.read()
                
                # Remove metadata if present
                if '\n\ntotal_words:' in summary_text:
                    summary_text = summary_text.split('\n\ntotal_words:')[0].strip()
            else:
                yield f"data: {json.dumps({'error': 'Summary not found for this video'})}\n\n"
                log_activity("QUIZ_FAIL", f"user={current_user.id}, video={video_name}, reason=summary_missing")
                return
            
            if not summary_text:
                yield f"data: {json.dumps({'error': 'Summary text is empty'})}\n\n"
                log_activity("QUIZ_FAIL", f"user={current_user.id}, video={video_name}, reason=summary_empty")
                return
            
            # Create a list to collect progress updates and a lock for thread safety
            import queue
            progress_queue = queue.Queue()
            
            def collect_progress(percent, message):
                progress_queue.put((percent, message))
            
            # Start quiz generation in a thread so we can stream progress
            import threading
            quiz_result = {'questions': None, 'error': None}
            
            def generate_quiz_thread():
                try:
                    from quiz_gen import generate_quiz_with_openai
                    quiz_result['questions'] = generate_quiz_with_openai(
                        summary_text,
                        num_questions,
                        include_mcq,
                        include_true_false,
                        progress_callback=collect_progress
                    )
                except Exception as e:
                    quiz_result['error'] = str(e)
            
            # Start the generation thread
            gen_thread = threading.Thread(target=generate_quiz_thread)
            gen_thread.start()
            
            # Stream progress updates while generation is running
            last_progress = 0
            while gen_thread.is_alive():
                try:
                    # Get progress update with timeout
                    percent, message = progress_queue.get(timeout=0.5)
                    if percent >= last_progress:
                        yield f"data: {json.dumps({'progress': percent, 'message': message})}\n\n"
                        last_progress = percent
                except queue.Empty:
                    # No progress update, continue waiting
                    continue
            
            # Wait for thread to complete
            gen_thread.join()
            
            # Flush any remaining progress updates
            while not progress_queue.empty():
                try:
                    percent, message = progress_queue.get_nowait()
                    if percent > last_progress:
                        yield f"data: {json.dumps({'progress': percent, 'message': message})}\n\n"
                        last_progress = percent
                except queue.Empty:
                    break
            
            # Check for errors
            if quiz_result['error']:
                yield f"data: {json.dumps({'error': quiz_result['error']})}\n\n"
                log_activity("QUIZ_FAIL", f"user={current_user.id}, video={video_name}, reason={quiz_result['error']}")
                return
            
            questions = quiz_result['questions']
            
            # Create quiz ID
            quiz_id = str(uuid.uuid4())
            
            # Store quiz in quiz_db/<user_id>/ folder
            quiz_db_dir = os.path.join("quiz_db", str(current_user.id))
            if not os.path.exists(quiz_db_dir):
                os.makedirs(quiz_db_dir)
            
            # Find next quiz number for this video
            quiz_num = 1
            while os.path.exists(os.path.join(quiz_db_dir, f"{video_name}_quiz{quiz_num}.json")):
                quiz_num += 1
            
            quiz_filename = f"{video_name}_quiz{quiz_num}.json"
            quiz_path = os.path.join(quiz_db_dir, quiz_filename)
            
            # Create quiz data structure
            quiz_data = {
                "quiz_id": quiz_id,
                "video_name": video_name,
                "created_at": datetime.now().isoformat(),
                "num_questions": num_questions,
                "question_types": {
                    "mcq": include_mcq,
                    "true_false": include_true_false
                },
                "questions": questions,  # Includes correct answers
                "status": "unsolved",
                "attempts": []
            }
            
            # Save quiz to file
            with open(quiz_path, 'w', encoding='utf-8') as f:
                json.dump(quiz_data, f, indent=2)
            log_activity("QUIZ_COMPLETE", f"user={current_user.id}, video={video_name}, quiz={quiz_filename}")
            
            # Return questions without answers for frontend
            questions_for_frontend = []
            for q in questions:
                q_dict = {
                    "id": q["id"],
                    "type": q["type"],
                    "question": q["question"]
                }
                if q["type"] == "mcq":
                    q_dict["options"] = q["options"]
                questions_for_frontend.append(q_dict)
            
            yield f"data: {json.dumps({'quiz_id': quiz_id, 'quiz_filename': quiz_filename, 'questions': questions_for_frontend, 'complete': True})}\n\n"
            
        except Exception as e:
            logger.error(f"Quiz generation error: {str(e)}")
            yield f"data: {json.dumps({'error': f'Quiz generation failed: {str(e)}'})}\n\n"
    
    return Response(stream_with_context(generate()), mimetype='text/event-stream')

@app.route('/api/quiz/submit', methods=['POST'])
def submit_quiz():
    """Submit quiz answers and get graded results"""
    try:
        import json
        import uuid
        from datetime import datetime
        
        data = request.get_json()
        quiz_filename = data.get('quiz_filename')
        user_answers = data.get('answers', {})
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401
        
        if not quiz_filename:
            return jsonify({'error': 'Quiz filename is required'}), 400
        
        # Load quiz from file
        quiz_path = os.path.join("quiz_db", str(current_user.id), quiz_filename)
        if not os.path.exists(quiz_path):
            return jsonify({'error': 'Quiz not found'}), 404
        
        with open(quiz_path, 'r', encoding='utf-8') as f:
            quiz_data = json.load(f)
        
        questions = quiz_data.get("questions", [])
        correct_answers = {q["id"]: q["correct_answer"] for q in questions}
        
        # Grade the quiz
        correct_count = 0
        total_questions = len(questions)
        
        for question_id, user_answer in user_answers.items():
            correct_answer = correct_answers.get(question_id)
            if correct_answer:
                # Normalize answers for comparison
                user_ans = str(user_answer).strip().upper()
                correct_ans = str(correct_answer).strip().upper()
                
                if user_ans == correct_ans:
                    correct_count += 1
        
        # Calculate score
        score = (correct_count / total_questions) * 100 if total_questions > 0 else 0
        
        # Create attempt record
        attempt_id = str(uuid.uuid4())
        attempt = {
            "attempt_id": attempt_id,
            "user_answers": user_answers,
            "score": round(score, 2),
            "correct_count": correct_count,
            "total_questions": total_questions,
            "submitted_at": datetime.now().isoformat()
        }
        
        # Add attempt to quiz data
        quiz_data["attempts"].append(attempt)
        quiz_data["status"] = "solved"
        
        # Save updated quiz
        with open(quiz_path, 'w', encoding='utf-8') as f:
            json.dump(quiz_data, f, indent=2)
        
        # Return results with correct answers for review
        results = []
        for q in questions:
            q_id = q["id"]
            user_ans = user_answers.get(q_id, "Not answered")
            correct_ans = q["correct_answer"]
            is_correct = str(user_ans).strip().upper() == str(correct_ans).strip().upper()
            
            result_item = {
                "question_id": q_id,
                "question": q["question"],
                "type": q["type"],
                "user_answer": user_ans,
                "correct_answer": correct_ans,
                "is_correct": is_correct
            }
            
            if q["type"] == "mcq":
                result_item["options"] = q["options"]
            
            results.append(result_item)
        
        log_activity("QUIZ_SUBMIT", f"user={current_user.id}, quiz={quiz_filename}, score={round(score,2)}")
        
        return jsonify({
            'attempt_id': attempt_id,
            'score': round(score, 2),
            'correct_count': correct_count,
            'total_questions': total_questions,
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Quiz submission error: {str(e)}")
        return jsonify({'error': f'Quiz submission failed: {str(e)}'}), 500

@app.route('/api/quiz/history', methods=['GET'])
def get_quiz_history():
    """Get all quizzes from quiz_db folder"""
    try:
        import json
        import os
        
        quizzes = []
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401

        quiz_db_dir = os.path.join("quiz_db", str(current_user.id))
        
        if os.path.exists(quiz_db_dir):
            for filename in os.listdir(quiz_db_dir):
                if filename.endswith('.json'):
                    quiz_path = os.path.join(quiz_db_dir, filename)
                    try:
                        with open(quiz_path, 'r', encoding='utf-8') as f:
                            quiz_data = json.load(f)
                        
                        # Get latest attempt if any
                        latest_attempt = None
                        if quiz_data.get("attempts"):
                            latest_attempt = quiz_data["attempts"][-1]
                        
                        quiz_info = {
                            "quiz_id": quiz_data.get("quiz_id"),
                            "quiz_filename": filename,
                            "video_name": quiz_data.get("video_name"),
                            "created_at": quiz_data.get("created_at"),
                            "num_questions": quiz_data.get("num_questions"),
                            "status": quiz_data.get("status", "unsolved"),
                            "latest_score": latest_attempt.get("score") if latest_attempt else None,
                            "latest_attempt_id": latest_attempt.get("attempt_id") if latest_attempt else None
                        }
                        
                        quizzes.append(quiz_info)
                    except Exception as e:
                        logger.error(f"Error reading quiz file {filename}: {str(e)}")
                        continue
        
        # Sort by creation time (newest first)
        quizzes.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return jsonify({'quizzes': quizzes}), 200
        
    except Exception as e:
        logger.error(f"Error fetching quiz history: {str(e)}")
        return jsonify({'error': 'Failed to fetch quiz history'}), 500

@app.route('/api/quiz/<quiz_filename>', methods=['GET'])
def get_quiz(quiz_filename):
    """Get specific quiz details"""
    try:
        import json
        
        current_user = get_current_user_from_token()
        if not current_user:
            return jsonify({'error': 'Unauthorized'}), 401
        
        quiz_path = os.path.join("quiz_db", str(current_user.id), quiz_filename)
        if not os.path.exists(quiz_path):
            return jsonify({'error': 'Quiz not found'}), 404
        
        with open(quiz_path, 'r', encoding='utf-8') as f:
            quiz_data = json.load(f)
        
        # Return questions without answers for frontend
        questions = quiz_data.get("questions", [])
        questions_for_frontend = []
        for q in questions:
            q_dict = {
                "id": q["id"],
                "type": q["type"],
                "question": q["question"]
            }
            if q["type"] == "mcq":
                q_dict["options"] = q["options"]
            questions_for_frontend.append(q_dict)
        
        # Get latest attempt if any
        latest_attempt = None
        if quiz_data.get("attempts"):
            latest_attempt = quiz_data["attempts"][-1]
        
        return jsonify({
            'quiz_id': quiz_data.get("quiz_id"),
            'video_name': quiz_data.get("video_name"),
            'created_at': quiz_data.get("created_at"),
            'num_questions': quiz_data.get("num_questions"),
            'question_types': quiz_data.get("question_types"),
            'questions': questions_for_frontend,
            'status': quiz_data.get("status", "unsolved"),
            'latest_attempt': latest_attempt
        }), 200
        
    except Exception as e:
        logger.error(f"Error fetching quiz: {str(e)}")
        return jsonify({'error': 'Failed to fetch quiz'}), 500

def init_database():
    """Initialize database tables"""
    with app.app_context():
        db.create_all()
        logger.info("Database initialized successfully")

if __name__ == '__main__':
    # Set environment variables for Unicode handling
    os.environ['PYTHONIOENCODING'] = 'utf-8'
    
    logger.info("Starting ConciseClips API server...")
    init_database()
    
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=True
    )