from datetime import datetime
from flask_socketio import emit, join_room, leave_room, rooms
from flask_login import current_user
from app import db, socketio
from models import User
import json

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    recipient_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    conversation_id = db.Column(db.String(100), nullable=False, index=True)
    content = db.Column(db.Text, nullable=False)
    message_type = db.Column(db.String(20), default='text')  # text, file, image, system
    file_url = db.Column(db.String(500))
    file_name = db.Column(db.String(255))
    file_size = db.Column(db.Integer)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    sender = db.relationship('User', foreign_keys=[sender_id], backref='sent_messages')
    recipient = db.relationship('User', foreign_keys=[recipient_id], backref='received_messages')
    
    def to_dict(self):
        return {
            'id': self.id,
            'sender_id': self.sender_id,
            'sender_name': self.sender.fullname,
            'sender_username': self.sender.username,
            'recipient_id': self.recipient_id,
            'conversation_id': self.conversation_id,
            'content': self.content,
            'message_type': self.message_type,
            'file_url': self.file_url,
            'file_name': self.file_name,
            'file_size': self.file_size,
            'is_read': self.is_read,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class Conversation(db.Model):
    id = db.Column(db.String(100), primary_key=True)
    user1_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    user2_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    last_message_id = db.Column(db.Integer, db.ForeignKey('message.id'))
    last_activity = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user1 = db.relationship('User', foreign_keys=[user1_id])
    user2 = db.relationship('User', foreign_keys=[user2_id])
    last_message = db.relationship('Message', foreign_keys=[last_message_id])
    
    def get_other_user(self, current_user_id):
        return self.user2 if self.user1_id == current_user_id else self.user1
    
    def to_dict(self, current_user_id):
        other_user = self.get_other_user(current_user_id)
        unread_count = Message.query.filter_by(
            conversation_id=self.id,
            recipient_id=current_user_id,
            is_read=False
        ).count()
        
        return {
            'id': self.id,
            'other_user': {
                'id': other_user.id,
                'fullname': other_user.fullname,
                'username': other_user.username,
                'role': other_user.role
            },
            'last_message': self.last_message.to_dict() if self.last_message else None,
            'unread_count': unread_count,
            'last_activity': self.last_activity.isoformat(),
            'created_at': self.created_at.isoformat()
        }

class NotificationSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    email_notifications = db.Column(db.Boolean, default=True)
    push_notifications = db.Column(db.Boolean, default=True)
    message_notifications = db.Column(db.Boolean, default=True)
    project_notifications = db.Column(db.Boolean, default=True)
    marketing_notifications = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    user = db.relationship('User', backref='notification_settings')

def generate_conversation_id(user1_id, user2_id):
    """Generate a consistent conversation ID for two users"""
    user_ids = sorted([user1_id, user2_id])
    return f"conv_{user_ids[0]}_{user_ids[1]}"

def get_or_create_conversation(user1_id, user2_id):
    """Get existing conversation or create a new one"""
    conversation_id = generate_conversation_id(user1_id, user2_id)
    conversation = Conversation.query.get(conversation_id)
    
    if not conversation:
        conversation = Conversation(
            id=conversation_id,
            user1_id=min(user1_id, user2_id),
            user2_id=max(user1_id, user2_id)
        )
        db.session.add(conversation)
        db.session.commit()
    
    return conversation

def send_message(sender_id, recipient_id, content, message_type='text', file_data=None):
    """Send a message between users"""
    conversation = get_or_create_conversation(sender_id, recipient_id)
    
    message = Message(
        sender_id=sender_id,
        recipient_id=recipient_id,
        conversation_id=conversation.id,
        content=content,
        message_type=message_type
    )
    
    if file_data:
        message.file_url = file_data.get('url')
        message.file_name = file_data.get('name')
        message.file_size = file_data.get('size')
    
    db.session.add(message)
    
    # Update conversation
    conversation.last_message_id = message.id
    conversation.last_activity = datetime.utcnow()
    
    db.session.commit()
    
    # Emit real-time notification
    emit_message_notification(message)
    
    return message

def emit_message_notification(message):
    """Emit real-time message notification"""
    message_data = message.to_dict()
    
    # Emit to recipient
    socketio.emit('new_message', message_data, room=f"user_{message.recipient_id}")
    
    # Emit to sender for confirmation
    socketio.emit('message_sent', message_data, room=f"user_{message.sender_id}")

def mark_messages_as_read(conversation_id, user_id):
    """Mark all messages in a conversation as read for a user"""
    messages = Message.query.filter_by(
        conversation_id=conversation_id,
        recipient_id=user_id,
        is_read=False
    ).all()
    
    for message in messages:
        message.is_read = True
    
    db.session.commit()
    
    # Emit read receipt
    socketio.emit('messages_read', {
        'conversation_id': conversation_id,
        'user_id': user_id
    }, room=f"conversation_{conversation_id}")

# Socket.IO event handlers
@socketio.on('connect')
def handle_connect():
    if current_user.is_authenticated:
        join_room(f"user_{current_user.id}")
        emit('status', {'message': 'Connected to messaging system'})

@socketio.on('disconnect')
def handle_disconnect():
    if current_user.is_authenticated:
        leave_room(f"user_{current_user.id}")

@socketio.on('join_conversation')
def handle_join_conversation(data):
    if current_user.is_authenticated:
        conversation_id = data.get('conversation_id')
        join_room(f"conversation_{conversation_id}")
        
        # Mark messages as read when user joins conversation
        mark_messages_as_read(conversation_id, current_user.id)

@socketio.on('leave_conversation')
def handle_leave_conversation(data):
    if current_user.is_authenticated:
        conversation_id = data.get('conversation_id')
        leave_room(f"conversation_{conversation_id}")

@socketio.on('send_message')
def handle_send_message(data):
    if not current_user.is_authenticated:
        emit('error', {'message': 'Authentication required'})
        return
    
    recipient_id = data.get('recipient_id')
    content = data.get('content', '').strip()
    message_type = data.get('type', 'text')
    
    if not recipient_id or not content:
        emit('error', {'message': 'Recipient and content are required'})
        return
    
    # Check if recipient exists
    recipient = User.query.get(recipient_id)
    if not recipient:
        emit('error', {'message': 'Recipient not found'})
        return
    
    try:
        message = send_message(
            sender_id=current_user.id,
            recipient_id=recipient_id,
            content=content,
            message_type=message_type,
            file_data=data.get('file_data')
        )
        
        emit('message_success', {'message_id': message.id})
        
    except Exception as e:
        emit('error', {'message': 'Failed to send message'})

@socketio.on('typing_start')
def handle_typing_start(data):
    if current_user.is_authenticated:
        conversation_id = data.get('conversation_id')
        emit('user_typing', {
            'user_id': current_user.id,
            'username': current_user.username,
            'typing': True
        }, room=f"conversation_{conversation_id}", include_self=False)

@socketio.on('typing_stop')
def handle_typing_stop(data):
    if current_user.is_authenticated:
        conversation_id = data.get('conversation_id')
        emit('user_typing', {
            'user_id': current_user.id,
            'username': current_user.username,
            'typing': False
        }, room=f"conversation_{conversation_id}", include_self=False)

def get_user_conversations(user_id, limit=50):
    """Get all conversations for a user"""
    conversations = db.session.query(Conversation).filter(
        (Conversation.user1_id == user_id) | (Conversation.user2_id == user_id)
    ).filter(
        Conversation.is_active == True
    ).order_by(
        Conversation.last_activity.desc()
    ).limit(limit).all()
    
    return [conv.to_dict(user_id) for conv in conversations]

def get_conversation_messages(conversation_id, user_id, page=1, per_page=50):
    """Get messages from a conversation"""
    # Verify user is part of conversation
    conversation = Conversation.query.get(conversation_id)
    if not conversation or (conversation.user1_id != user_id and conversation.user2_id != user_id):
        return []
    
    messages = Message.query.filter_by(
        conversation_id=conversation_id
    ).order_by(
        Message.created_at.desc()
    ).paginate(
        page=page, per_page=per_page, error_out=False
    )
    
    return [msg.to_dict() for msg in messages.items]

def search_conversations(user_id, query, limit=20):
    """Search conversations by user name or recent messages"""
    # Search by user names
    user_conversations = db.session.query(Conversation).filter(
        (Conversation.user1_id == user_id) | (Conversation.user2_id == user_id)
    ).join(
        User, (User.id == Conversation.user1_id) | (User.id == Conversation.user2_id)
    ).filter(
        User.fullname.ilike(f'%{query}%') | User.username.ilike(f'%{query}%')
    ).filter(
        User.id != user_id
    ).limit(limit).all()
    
    return [conv.to_dict(user_id) for conv in user_conversations]

def get_unread_message_count(user_id):
    """Get total unread message count for a user"""
    return Message.query.filter_by(
        recipient_id=user_id,
        is_read=False
    ).count()

def delete_conversation(conversation_id, user_id):
    """Soft delete a conversation for a user"""
    conversation = Conversation.query.get(conversation_id)
    if conversation and (conversation.user1_id == user_id or conversation.user2_id == user_id):
        # Mark all messages as deleted for this user
        Message.query.filter_by(
            conversation_id=conversation_id
        ).filter(
            (Message.sender_id == user_id) | (Message.recipient_id == user_id)
        ).update({'is_read': True})  # Using is_read as a soft delete flag
        
        db.session.commit()
        return True
    return False