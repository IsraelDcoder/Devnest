from datetime import datetime
from flask import current_app
from flask_login import current_user
from app import db, socketio
from models import User, SharedFile, FilePermission, Collaboration, ProjectActivity, Comment, NotificationSettings
import os
import json
from werkzeug.utils import secure_filename

def allowed_file(filename):
    """Check if file type is allowed"""
    ALLOWED_EXTENSIONS = {
        'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'zip', 'tar', 'gz', 
        'py', 'js', 'html', 'css', 'json', 'xml', 'csv', 'docx', 'xlsx',
        'pptx', 'md', 'svg', 'mp4', 'mov', 'avi', 'mp3', 'wav'
    }
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_file_type(filename):
    """Determine file type from extension"""
    ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
    
    type_mapping = {
        'pdf': 'document',
        'doc': 'document', 'docx': 'document',
        'txt': 'document', 'md': 'document',
        'png': 'image', 'jpg': 'image', 'jpeg': 'image', 'gif': 'image', 'svg': 'image',
        'mp4': 'video', 'mov': 'video', 'avi': 'video',
        'mp3': 'audio', 'wav': 'audio',
        'zip': 'archive', 'tar': 'archive', 'gz': 'archive',
        'py': 'code', 'js': 'code', 'html': 'code', 'css': 'code', 'json': 'code',
        'csv': 'spreadsheet', 'xlsx': 'spreadsheet'
    }
    
    return type_mapping.get(ext, 'other')

def upload_file(file, description='', is_public=False, project_id=None):
    """Upload and store a file"""
    if not file or file.filename == '':
        return None, 'No file selected'
    
    if not allowed_file(file.filename):
        return None, 'File type not allowed'
    
    # Generate secure filename
    original_name = file.filename
    stored_name = secure_filename(original_name)
    
    # Add timestamp to avoid conflicts
    timestamp = str(int(datetime.now().timestamp()))
    name, ext = os.path.splitext(stored_name)
    stored_name = f"{name}_{timestamp}{ext}"
    
    # Create upload directory if it doesn't exist
    upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'shared')
    os.makedirs(upload_dir, exist_ok=True)
    
    file_path = os.path.join(upload_dir, stored_name)
    
    try:
        file.save(file_path)
        file_size = os.path.getsize(file_path)
        
        # Create database record
        shared_file = SharedFile(
            original_name=original_name,
            stored_name=stored_name,
            file_path=file_path,
            file_size=file_size,
            file_type=get_file_type(original_name),
            mime_type=file.content_type,
            description=description,
            is_public=is_public,
            owner_id=current_user.id,
            project_id=project_id
        )
        
        db.session.add(shared_file)
        db.session.commit()
        
        return shared_file, None
        
    except Exception as e:
        current_app.logger.error(f'File upload error: {str(e)}')
        return None, 'File upload failed'

def get_user_collaborations(user_id, status='accepted'):
    """Get all collaborations for a user"""
    try:
        collaborations = Collaboration.query.filter_by(
            user_id=user_id,
            status=status
        ).all()
        
        return [{'id': c.id, 'project_id': c.project_id, 'role': c.role} for c in collaborations]
    except Exception as e:
        current_app.logger.error(f'Error getting collaborations: {str(e)}')
        return []