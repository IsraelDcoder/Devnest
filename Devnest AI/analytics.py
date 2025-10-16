from datetime import datetime, timedelta
from sqlalchemy import func, desc, and_, or_
from app import db
from models import User, Project, Job, StudySession, Transaction, ChatMessage
# from collaboration import SharedFile, ProjectActivity, Collaboration
# from messaging import Message, Conversation
import json

class Analytics:
    @staticmethod
    def get_user_analytics(user_id, days=30):
        """Get comprehensive analytics for a specific user"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        user = User.query.get(user_id)
        if not user:
            return None
        
        # Basic user stats
        user_stats = {
            'profile': {
                'id': user.id,
                'fullname': user.fullname,
                'username': user.username,
                'role': user.role,
                'subscription': user.subscription,
                'member_since': user.created_at.isoformat(),
                'days_active': (end_date - user.created_at).days
            }
        }
        
        # Project analytics
        project_stats = Analytics._get_user_project_stats(user_id, start_date, end_date)
        user_stats['projects'] = project_stats
        
        # Study analytics
        study_stats = Analytics._get_user_study_stats(user_id, start_date, end_date)
        user_stats['study'] = study_stats
        
        # Job tracking analytics
        job_stats = Analytics._get_user_job_stats(user_id, start_date, end_date)
        user_stats['jobs'] = job_stats
        
        # Messaging analytics
        messaging_stats = Analytics._get_user_messaging_stats(user_id, start_date, end_date)
        user_stats['messaging'] = messaging_stats
        
        # AI usage analytics
        ai_stats = Analytics._get_user_ai_stats(user_id, start_date, end_date)
        user_stats['ai_usage'] = ai_stats
        
        # Activity timeline
        activity_timeline = Analytics._get_user_activity_timeline(user_id, start_date, end_date)
        user_stats['activity_timeline'] = activity_timeline
        
        return user_stats
    
    @staticmethod
    def _get_user_project_stats(user_id, start_date, end_date):
        """Get project-related statistics for a user"""
        # Projects created
        total_projects = Project.query.filter_by(owner_id=user_id).count()
        recent_projects = Project.query.filter(
            Project.owner_id == user_id,
            Project.created_at >= start_date
        ).count()
        
        # Project earnings (if they exist in Transaction model)
        project_earnings = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.user_id == user_id,
            Transaction.status == 'completed',
            Transaction.created_at >= start_date
        ).scalar() or 0
        
        # Most popular project
        most_popular = db.session.query(Project).filter(
            Project.owner_id == user_id
        ).order_by(desc(Project.created_at)).first()
        
        # Collaboration stats
        collaborations_invited = Collaboration.query.filter_by(
            invited_by=user_id
        ).filter(
            Collaboration.invited_at >= start_date
        ).count()
        
        collaborations_accepted = Collaboration.query.filter_by(
            user_id=user_id,
            status='accepted'
        ).filter(
            Collaboration.responded_at >= start_date
        ).count()
        
        return {
            'total_projects': total_projects,
            'recent_projects': recent_projects,
            'project_earnings': float(project_earnings),
            'most_popular_project': most_popular.title if most_popular else None,
            'collaborations_invited': collaborations_invited,
            'collaborations_accepted': collaborations_accepted
        }
    
    @staticmethod
    def _get_user_study_stats(user_id, start_date, end_date):
        """Get study-related statistics for a user"""
        # Study sessions
        total_sessions = StudySession.query.filter_by(user_id=user_id).count()
        recent_sessions = StudySession.query.filter(
            StudySession.user_id == user_id,
            StudySession.created_at >= start_date
        ).count()
        
        # Total XP earned
        total_xp = db.session.query(func.sum(StudySession.xp_earned)).filter(
            StudySession.user_id == user_id
        ).scalar() or 0
        
        recent_xp = db.session.query(func.sum(StudySession.xp_earned)).filter(
            StudySession.user_id == user_id,
            StudySession.created_at >= start_date
        ).scalar() or 0
        
        # Average progress
        avg_progress = db.session.query(func.avg(StudySession.progress)).filter(
            StudySession.user_id == user_id
        ).scalar() or 0
        
        # Study streak (consecutive days with sessions)
        study_streak = Analytics._calculate_study_streak(user_id)
        
        return {
            'total_sessions': total_sessions,
            'recent_sessions': recent_sessions,
            'total_xp': int(total_xp),
            'recent_xp': int(recent_xp),
            'average_progress': round(float(avg_progress), 2),
            'study_streak': study_streak
        }
    
    @staticmethod
    def _get_user_job_stats(user_id, start_date, end_date):
        """Get job tracking statistics for a user"""
        # Job applications
        total_applications = Job.query.filter_by(user_id=user_id).count()
        recent_applications = Job.query.filter(
            Job.user_id == user_id,
            Job.created_at >= start_date
        ).count()
        
        # Applications by status
        status_counts = db.session.query(
            Job.status,
            func.count(Job.id)
        ).filter(
            Job.user_id == user_id
        ).group_by(Job.status).all()
        
        status_breakdown = {status: count for status, count in status_counts}
        
        # Success rate (offers / applications)
        offers = status_breakdown.get('offer', 0)
        success_rate = (offers / total_applications * 100) if total_applications > 0 else 0
        
        # Upcoming deadlines
        upcoming_deadlines = Job.query.filter(
            Job.user_id == user_id,
            Job.deadline >= datetime.utcnow(),
            Job.deadline <= datetime.utcnow() + timedelta(days=30)
        ).count()
        
        return {
            'total_applications': total_applications,
            'recent_applications': recent_applications,
            'status_breakdown': status_breakdown,
            'success_rate': round(success_rate, 2),
            'upcoming_deadlines': upcoming_deadlines
        }
    
    @staticmethod
    def _get_user_messaging_stats(user_id, start_date, end_date):
        """Get messaging statistics for a user"""
        # Messages sent and received
        messages_sent = Message.query.filter(
            Message.sender_id == user_id,
            Message.created_at >= start_date
        ).count()
        
        messages_received = Message.query.filter(
            Message.recipient_id == user_id,
            Message.created_at >= start_date
        ).count()
        
        # Active conversations
        active_conversations = Conversation.query.filter(
            or_(Conversation.user1_id == user_id, Conversation.user2_id == user_id),
            Conversation.last_activity >= start_date
        ).count()
        
        # Response rate
        total_received = Message.query.filter_by(recipient_id=user_id).count()
        conversations_with_response = db.session.query(Message.conversation_id).filter(
            Message.sender_id == user_id
        ).distinct().count()
        
        response_rate = (conversations_with_response / total_received * 100) if total_received > 0 else 0
        
        return {
            'messages_sent': messages_sent,
            'messages_received': messages_received,
            'active_conversations': active_conversations,
            'response_rate': round(response_rate, 2)
        }
    
    @staticmethod
    def _get_user_ai_stats(user_id, start_date, end_date):
        """Get AI usage statistics for a user"""
        # AI chat messages
        ai_interactions = ChatMessage.query.filter(
            ChatMessage.user_id == user_id,
            ChatMessage.created_at >= start_date
        ).count()
        
        # AI interactions by type
        interaction_types = db.session.query(
            ChatMessage.chat_type,
            func.count(ChatMessage.id)
        ).filter(
            ChatMessage.user_id == user_id,
            ChatMessage.created_at >= start_date
        ).group_by(ChatMessage.chat_type).all()
        
        type_breakdown = {chat_type: count for chat_type, count in interaction_types}
        
        # AI study sessions with notes
        ai_study_sessions = StudySession.query.filter(
            StudySession.user_id == user_id,
            StudySession.ai_notes.isnot(None),
            StudySession.created_at >= start_date
        ).count()
        
        return {
            'total_interactions': ai_interactions,
            'interaction_types': type_breakdown,
            'ai_study_sessions': ai_study_sessions
        }
    
    @staticmethod
    def _get_user_activity_timeline(user_id, start_date, end_date, limit=50):
        """Get user activity timeline"""
        activities = []
        
        # Project activities
        project_activities = ProjectActivity.query.filter(
            ProjectActivity.user_id == user_id,
            ProjectActivity.created_at >= start_date
        ).order_by(desc(ProjectActivity.created_at)).limit(limit//4).all()
        
        for activity in project_activities:
            activities.append({
                'type': 'project_activity',
                'description': activity.description,
                'timestamp': activity.created_at.isoformat(),
                'metadata': json.loads(activity.activity_metadata) if activity.activity_metadata else {}
            })
        
        # Study sessions
        study_sessions = StudySession.query.filter(
            StudySession.user_id == user_id,
            StudySession.created_at >= start_date
        ).order_by(desc(StudySession.created_at)).limit(limit//4).all()
        
        for session in study_sessions:
            activities.append({
                'type': 'study_session',
                'description': f'Started study session: {session.title}',
                'timestamp': session.created_at.isoformat(),
                'metadata': {'xp_earned': session.xp_earned, 'progress': session.progress}
            })
        
        # Job applications
        job_applications = Job.query.filter(
            Job.user_id == user_id,
            Job.created_at >= start_date
        ).order_by(desc(Job.created_at)).limit(limit//4).all()
        
        for job in job_applications:
            activities.append({
                'type': 'job_application',
                'description': f'Applied to {job.title} at {job.company}',
                'timestamp': job.created_at.isoformat(),
                'metadata': {'status': job.status, 'company': job.company}
            })
        
        # Messages sent
        recent_messages = Message.query.filter(
            Message.sender_id == user_id,
            Message.created_at >= start_date
        ).order_by(desc(Message.created_at)).limit(limit//4).all()
        
        for message in recent_messages:
            activities.append({
                'type': 'message_sent',
                'description': f'Sent message to {message.recipient.fullname}',
                'timestamp': message.created_at.isoformat(),
                'metadata': {'recipient': message.recipient.username}
            })
        
        # Sort by timestamp and return most recent
        activities.sort(key=lambda x: x['timestamp'], reverse=True)
        return activities[:limit]
    
    @staticmethod
    def _calculate_study_streak(user_id):
        """Calculate consecutive days with study sessions"""
        today = datetime.utcnow().date()
        streak = 0
        current_date = today
        
        while True:
            sessions_on_date = StudySession.query.filter(
                StudySession.user_id == user_id,
                func.date(StudySession.created_at) == current_date
            ).count()
            
            if sessions_on_date > 0:
                streak += 1
                current_date -= timedelta(days=1)
            else:
                break
        
        return streak
    
    @staticmethod
    def get_platform_analytics():
        """Get overall platform analytics"""
        # User stats
        total_users = User.query.count()
        users_last_30_days = User.query.filter(
            User.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()
        
        users_by_role = db.session.query(
            User.role,
            func.count(User.id)
        ).group_by(User.role).all()
        
        users_by_subscription = db.session.query(
            User.subscription,
            func.count(User.id)
        ).group_by(User.subscription).all()
        
        # Project stats
        total_projects = Project.query.count()
        projects_last_30_days = Project.query.filter(
            Project.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()
        
        free_vs_paid_projects = db.session.query(
            Project.is_free,
            func.count(Project.id)
        ).group_by(Project.is_free).all()
        
        # Study stats
        total_study_sessions = StudySession.query.count()
        total_xp_earned = db.session.query(func.sum(StudySession.xp_earned)).scalar() or 0
        
        # Messaging stats
        total_messages = Message.query.count()
        active_conversations = Conversation.query.filter(
            Conversation.last_activity >= datetime.utcnow() - timedelta(days=7)
        ).count()
        
        # AI usage stats
        total_ai_interactions = ChatMessage.query.count()
        ai_interactions_last_30_days = ChatMessage.query.filter(
            ChatMessage.created_at >= datetime.utcnow() - timedelta(days=30)
        ).count()
        
        return {
            'users': {
                'total': total_users,
                'new_last_30_days': users_last_30_days,
                'by_role': dict(users_by_role),
                'by_subscription': dict(users_by_subscription)
            },
            'projects': {
                'total': total_projects,
                'new_last_30_days': projects_last_30_days,
                'free_vs_paid': dict(free_vs_paid_projects)
            },
            'study': {
                'total_sessions': total_study_sessions,
                'total_xp_earned': int(total_xp_earned)
            },
            'messaging': {
                'total_messages': total_messages,
                'active_conversations_last_7_days': active_conversations
            },
            'ai_usage': {
                'total_interactions': total_ai_interactions,
                'interactions_last_30_days': ai_interactions_last_30_days
            }
        }
    
    @staticmethod
    def get_engagement_metrics(days=30):
        """Get user engagement metrics"""
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)
        
        # Daily active users
        daily_active_users = db.session.query(
            func.date(ChatMessage.created_at).label('date'),
            func.count(func.distinct(ChatMessage.user_id)).label('active_users')
        ).filter(
            ChatMessage.created_at >= start_date
        ).group_by(
            func.date(ChatMessage.created_at)
        ).order_by('date').all()
        
        # User retention
        new_users = User.query.filter(User.created_at >= start_date).count()
        returning_users = db.session.query(func.distinct(ChatMessage.user_id)).filter(
            ChatMessage.created_at >= start_date,
            ChatMessage.user_id.in_(
                db.session.query(User.id).filter(User.created_at < start_date)
            )
        ).count()
        
        # Feature usage
        feature_usage = {
            'ai_assistant': ChatMessage.query.filter(
                ChatMessage.created_at >= start_date
            ).count(),
            'study_sessions': StudySession.query.filter(
                StudySession.created_at >= start_date
            ).count(),
            'job_applications': Job.query.filter(
                Job.created_at >= start_date
            ).count(),
            'projects_uploaded': Project.query.filter(
                Project.created_at >= start_date
            ).count(),
            'messages_sent': Message.query.filter(
                Message.created_at >= start_date
            ).count()
        }
        
        return {
            'daily_active_users': [
                {'date': str(date), 'users': users} 
                for date, users in daily_active_users
            ],
            'user_retention': {
                'new_users': new_users,
                'returning_users': returning_users
            },
            'feature_usage': feature_usage
        }
    
    @staticmethod
    def get_revenue_analytics():
        """Get revenue and monetization analytics"""
        # Subscription revenue
        subscription_revenue = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.status == 'completed',
            Transaction.plan.in_(['pro', 'premium'])
        ).scalar() or 0
        
        # Project sales revenue
        project_revenue = db.session.query(
            func.sum(Transaction.amount)
        ).filter(
            Transaction.status == 'completed',
            Transaction.plan == 'project_purchase'
        ).scalar() or 0
        
        # Revenue by month
        monthly_revenue = db.session.query(
            func.extract('year', Transaction.created_at).label('year'),
            func.extract('month', Transaction.created_at).label('month'),
            func.sum(Transaction.amount).label('revenue')
        ).filter(
            Transaction.status == 'completed',
            Transaction.created_at >= datetime.utcnow() - timedelta(days=365)
        ).group_by(
            func.extract('year', Transaction.created_at),
            func.extract('month', Transaction.created_at)
        ).order_by('year', 'month').all()
        
        # Subscription breakdown
        subscription_breakdown = db.session.query(
            Transaction.plan,
            func.count(Transaction.id).label('count'),
            func.sum(Transaction.amount).label('revenue')
        ).filter(
            Transaction.status == 'completed',
            Transaction.plan.in_(['pro', 'premium'])
        ).group_by(Transaction.plan).all()
        
        return {
            'total_subscription_revenue': float(subscription_revenue),
            'total_project_revenue': float(project_revenue),
            'monthly_revenue': [
                {
                    'year': int(year),
                    'month': int(month),
                    'revenue': float(revenue)
                }
                for year, month, revenue in monthly_revenue
            ],
            'subscription_breakdown': [
                {
                    'plan': plan,
                    'subscribers': count,
                    'revenue': float(revenue)
                }
                for plan, count, revenue in subscription_breakdown
            ]
        }

def generate_analytics_report(user_id=None, report_type='user', days=30):
    """Generate a comprehensive analytics report"""
    if report_type == 'user' and user_id:
        return Analytics.get_user_analytics(user_id, days)
    elif report_type == 'platform':
        return Analytics.get_platform_analytics()
    elif report_type == 'engagement':
        return Analytics.get_engagement_metrics(days)
    elif report_type == 'revenue':
        return Analytics.get_revenue_analytics()
    else:
        return None