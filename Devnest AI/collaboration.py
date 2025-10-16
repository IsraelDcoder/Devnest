from datetime import datetime
from flask import current_app
from flask_login import current_user
from app import db, socketio
from models import User, SharedFile, FilePermission, Collaboration, ProjectActivity, Comment, NotificationSettings
import os
import json
from werkzeug.utils import secure_filename
    id = db.Column(db.Integer, primary_key=True)
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    file_type = db.Column(db.String(100), nullable=False)
    mime_type = db.Column(db.String(100))
    description = db.Column(db.Text)
    is_public = db.Column(db.Boolean, default=False)
    download_count = db.Column(db.Integer, default=0)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    owner = db.relationship('User', backref='shared_files')
    project = db.relationship('Project', backref='shared_files')
    
    def to_dict(self):
        return {
            'id': self.id,
            'original_name': self.original_name,
            'file_size': self.file_size,
            'file_type': self.file_type,
            'mime_type': self.mime_type,
            'description': self.description,
            'is_public': self.is_public,
            'download_count': self.download_count,
            'owner': {
                'id': self.owner.id,
                'fullname': self.owner.fullname,
                'username': self.owner.username
            },
            'project_id': self.project_id,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class FilePermission(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    file_id = db.Column(db.Integer, db.ForeignKey('shared_file.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    permission_type = db.Column(db.String(20), nullable=False)  # read, write, admin
    granted_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    granted_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    file = db.relationship('SharedFile', backref='permissions')
    user = db.relationship('User', foreign_keys=[user_id])
    granter = db.relationship('User', foreign_keys=[granted_by])

class Collaboration(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # viewer, contributor, admin
    invited_by = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    status = db.Column(db.String(20), default='pending')  # pending, accepted, declined
    invited_at = db.Column(db.DateTime, default=datetime.utcnow)
    responded_at = db.Column(db.DateTime)
    
    project = db.relationship('Project', backref='collaborations')
    user = db.relationship('User', foreign_keys=[user_id])
    inviter = db.relationship('User', foreign_keys=[invited_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'project': {
                'id': self.project.id,
                'title': self.project.title,
                'description': self.project.description
            },
            'user': {
                'id': self.user.id,
                'fullname': self.user.fullname,
                'username': self.user.username,
                'role': self.user.role
            },
            'collaboration_role': self.role,
            'status': self.status,
            'invited_by': {
                'id': self.inviter.id,
                'fullname': self.inviter.fullname,
                'username': self.inviter.username
            },
            'invited_at': self.invited_at.isoformat(),
            'responded_at': self.responded_at.isoformat() if self.responded_at else None
        }

class ProjectActivity(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    activity_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    metadata = db.Column(db.Text)  # JSON string for additional data
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    project = db.relationship('Project', backref='activities')
    user = db.relationship('User', backref='project_activities')
    
    def to_dict(self):
        return {
            'id': self.id,
            'activity_type': self.activity_type,
            'description': self.description,
            'metadata': json.loads(self.activity_metadata) if self.activity_metadata else {},
            'user': {
                'id': self.user.id,
                'fullname': self.user.fullname,
                'username': self.user.username
            },
            'created_at': self.created_at.isoformat()
        }

class Comment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    content = db.Column(db.Text, nullable=False)
    author_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('project.id'))
    file_id = db.Column(db.Integer, db.ForeignKey('shared_file.id'))
    parent_id = db.Column(db.Integer, db.ForeignKey('comment.id'))  # For replies
    is_resolved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    author = db.relationship('User', backref='comments')
    project = db.relationship('Project', backref='comments')
    file = db.relationship('SharedFile', backref='comments')
    parent = db.relationship('Comment', remote_side=[id], backref='replies')
    
    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'author': {
                'id': self.author.id,
                'fullname': self.author.fullname,
                'username': self.author.username
            },
            'project_id': self.project_id,
            'file_id': self.file_id,
            'parent_id': self.parent_id,
            'is_resolved': self.is_resolved,
            'replies_count': len(self.replies),
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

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
        
        # Log activity
        if project_id:
            log_project_activity(
                project_id=project_id,
                user_id=current_user.id,
                activity_type='file_upload',
                description=f'Uploaded file: {original_name}',
                metadata={'file_id': shared_file.id, 'file_name': original_name}
            )
        
        return shared_file, None
        
    except Exception as e:
        current_app.logger.error(f'File upload error: {str(e)}')
        return None, 'File upload failed'

def share_file_with_user(file_id, user_id, permission_type='read'):
    """Share a file with another user"""
    if not current_user.is_authenticated:
        return False, 'Authentication required'
    
    shared_file = SharedFile.query.get(file_id)
    if not shared_file:
        return False, 'File not found'
    
    if shared_file.owner_id != current_user.id:
        return False, 'Permission denied'
    
    # Check if permission already exists
    existing_permission = FilePermission.query.filter_by(
        file_id=file_id,
        user_id=user_id,
        is_active=True
    ).first()
    
    if existing_permission:
        existing_permission.permission_type = permission_type
    else:
        permission = FilePermission(
            file_id=file_id,
            user_id=user_id,
            permission_type=permission_type,
            granted_by=current_user.id
        )
        db.session.add(permission)
    
    db.session.commit()
    
    # Emit real-time notification
    socketio.emit('file_shared', {
        'file': shared_file.to_dict(),
        'permission': permission_type,
        'shared_by': current_user.fullname
    }, room=f"user_{user_id}")
    
    return True, 'File shared successfully'

def invite_collaborator(project_id, user_id, role='contributor'):
    """Invite a user to collaborate on a project"""
    if not current_user.is_authenticated:
        return False, 'Authentication required'
    
    from models import Project
    project = Project.query.get(project_id)
    if not project or project.owner_id != current_user.id:
        return False, 'Permission denied'
    
    # Check if invitation already exists
    existing_collab = Collaboration.query.filter_by(
        project_id=project_id,
        user_id=user_id
    ).first()
    
    if existing_collab:
        if existing_collab.status == 'pending':
            return False, 'Invitation already sent'
        elif existing_collab.status == 'accepted':
            return False, 'User is already a collaborator'
    
    collaboration = Collaboration(
        project_id=project_id,
        user_id=user_id,
        role=role,
        invited_by=current_user.id
    )
    
    db.session.add(collaboration)
    db.session.commit()
    
    # Log activity
    log_project_activity(
        project_id=project_id,
        user_id=current_user.id,
        activity_type='invite_collaborator',
        description=f'Invited {collaboration.user.fullname} as {role}',
        metadata={'invited_user_id': user_id, 'role': role}
    )
    
    # Emit real-time notification
    socketio.emit('collaboration_invite', {
        'collaboration': collaboration.to_dict()
    }, room=f"user_{user_id}")
    
    return True, 'Invitation sent successfully'

def respond_to_collaboration(collaboration_id, response):
    """Accept or decline a collaboration invitation"""
    if not current_user.is_authenticated:
        return False, 'Authentication required'
    
    collaboration = Collaboration.query.get(collaboration_id)
    if not collaboration or collaboration.user_id != current_user.id:
        return False, 'Invitation not found'
    
    if collaboration.status != 'pending':
        return False, 'Invitation already responded to'
    
    collaboration.status = response
    collaboration.responded_at = datetime.utcnow()
    db.session.commit()
    
    # Log activity
    log_project_activity(
        project_id=collaboration.project_id,
        user_id=current_user.id,
        activity_type=f'collaboration_{response}',
        description=f'{current_user.fullname} {response} collaboration invitation',
        metadata={'collaboration_id': collaboration_id}
    )
    
    # Notify project owner
    socketio.emit('collaboration_response', {
        'collaboration': collaboration.to_dict(),
        'response': response
    }, room=f"user_{collaboration.invited_by}")
    
    return True, f'Invitation {response} successfully'

def log_project_activity(project_id, user_id, activity_type, description, metadata=None):
    """Log an activity for a project"""
    activity = ProjectActivity(
        project_id=project_id,
        user_id=user_id,
        activity_type=activity_type,
        description=description,
        activity_metadata=json.dumps(metadata) if metadata else None
    )
    
    db.session.add(activity)
    db.session.commit()
    
    # Emit real-time activity update
    socketio.emit('project_activity', activity.to_dict(), room=f"project_{project_id}")

def add_comment(content, project_id=None, file_id=None, parent_id=None):
    """Add a comment to a project or file"""
    if not current_user.is_authenticated:
        return None, 'Authentication required'
    
    comment = Comment(
        content=content,
        author_id=current_user.id,
        project_id=project_id,
        file_id=file_id,
        parent_id=parent_id
    )
    
    db.session.add(comment)
    db.session.commit()
    
    # Log activity if it's a project comment
    if project_id:
        log_project_activity(
            project_id=project_id,
            user_id=current_user.id,
            activity_type='comment_added',
            description=f'Added a comment',
            metadata={'comment_id': comment.id}
        )
    
    # Emit real-time notification
    room = f"project_{project_id}" if project_id else f"file_{file_id}"
    socketio.emit('new_comment', comment.to_dict(), room=room)
    
    return comment, None

def get_project_collaborators(project_id):
    """Get all collaborators for a project"""
    collaborations = Collaboration.query.filter_by(
        project_id=project_id,
        status='accepted'
    ).all()
    
    return [collab.to_dict() for collab in collaborations]

def get_user_collaborations(user_id, status='accepted'):
    """Get all collaborations for a user"""
    collaborations = Collaboration.query.filter_by(
        user_id=user_id,
        status=status
    ).all()
    
    return [collab.to_dict() for collab in collaborations]

def get_project_activities(project_id, limit=50):
    """Get recent activities for a project"""
    activities = ProjectActivity.query.filter_by(
        project_id=project_id
    ).order_by(
        ProjectActivity.created_at.desc()
    ).limit(limit).all()
    
    return [activity.to_dict() for activity in activities]

def check_file_permission(file_id, user_id, required_permission='read'):
    """Check if user has permission to access a file"""
    shared_file = SharedFile.query.get(file_id)
    if not shared_file:
        return False
    
    # Owner has all permissions
    if shared_file.owner_id == user_id:
        return True
    
    # Check if file is public for read access
    if shared_file.is_public and required_permission == 'read':
        return True
    
    # Check explicit permissions
    permission = FilePermission.query.filter_by(
        file_id=file_id,
        user_id=user_id,
        is_active=True
    ).first()
    
    if not permission:
        return False
    
    permission_hierarchy = {'read': 1, 'write': 2, 'admin': 3}
    user_level = permission_hierarchy.get(permission.permission_type, 0)
    required_level = permission_hierarchy.get(required_permission, 0)
    
    return user_level >= required_level

def check_project_permission(project_id, user_id, required_role='viewer'):
    """Check if user has permission to access a project"""
    from models import Project
    project = Project.query.get(project_id)
    if not project:
        return False
    
    # Owner has all permissions
    if project.owner_id == user_id:
        return True
    
    # Check collaboration
    collaboration = Collaboration.query.filter_by(
        project_id=project_id,
        user_id=user_id,
        status='accepted'
    ).first()
    
    if not collaboration:
        return False
    
    role_hierarchy = {'viewer': 1, 'contributor': 2, 'admin': 3}
    user_level = role_hierarchy.get(collaboration.role, 0)
    required_level = role_hierarchy.get(required_role, 0)
    
    return user_level >= required_level