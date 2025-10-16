import os
from flask import render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from app import app, db, socketio
from models import User, Project, Job, StudySession, Transaction, ChatMessage
from forms import SignupForm, LoginForm, ProjectUploadForm, JobForm, StudySessionForm
from ai_assistant import get_ai_response, analyze_resume, generate_study_summary, generate_interview_questions
from paystack_integration import paystack
from analytics import Analytics, generate_analytics_report
from collaboration_utils import upload_file, get_user_collaborations
from messaging_utils import send_message, get_user_conversations, get_conversation_messages, get_unread_message_count

# Upload configuration
UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'zip', 'tar', 'gz', 'py', 'js', 'html', 'css', 'docx'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('landing.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    form = SignupForm()
    if form.validate_on_submit():
        # Check if user already exists
        if User.query.filter_by(email=form.email.data).first():
            flash('Email already registered. Please use a different email.', 'error')
            return render_template('signup.html', form=form)
        
        if User.query.filter_by(username=form.username.data).first():
            flash('Username already taken. Please choose a different username.', 'error')
            return render_template('signup.html', form=form)
        
        # Create new user
        user = User(
            fullname=form.fullname.data,
            username=form.username.data,
            email=form.email.data,
            password_hash=generate_password_hash(form.password.data),
            role=form.role.data
        )
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    
    return render_template('signup.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        # Find user by email or username
        user = User.query.filter(
            (User.email == form.login.data) | (User.username == form.login.data)
        ).first()
        
        if user and check_password_hash(user.password_hash, form.password.data):
            login_user(user)
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email/username or password.', 'error')
    
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    # Get user's recent activities
    recent_projects = Project.query.filter_by(owner_id=current_user.id).limit(5).all()
    recent_jobs = Job.query.filter_by(user_id=current_user.id).limit(5).all()
    recent_study_sessions = StudySession.query.filter_by(user_id=current_user.id).limit(5).all()
    
    # Get some stats
    total_projects = Project.query.filter_by(owner_id=current_user.id).count()
    total_jobs = Job.query.filter_by(user_id=current_user.id).count()
    total_study_sessions = StudySession.query.filter_by(user_id=current_user.id).count()
    
    return render_template('dashboard_enhanced.html', 
                         recent_projects=recent_projects,
                         recent_jobs=recent_jobs,
                         recent_study_sessions=recent_study_sessions,
                         total_projects=total_projects,
                         total_jobs=total_jobs,
                         total_study_sessions=total_study_sessions)

@app.route('/assistant', methods=['GET', 'POST'])
@login_required
def assistant():
    if request.method == 'POST':
        message = request.form.get('message')
        if message:
            # Get AI response
            response = get_ai_response(message, "general", current_user.role)
            
            # Save chat message
            chat_message = ChatMessage(
                user_id=current_user.id,
                message=message,
                response=response,
                chat_type="general"
            )
            db.session.add(chat_message)
            db.session.commit()
            
            return jsonify({
                'success': True,
                'response': response
            })
    
    # Get chat history
    chat_history = ChatMessage.query.filter_by(user_id=current_user.id).order_by(ChatMessage.created_at.desc()).limit(20).all()
    
    return render_template('assistant.html', chat_history=chat_history)

@app.route('/marketplace')
def marketplace():
    # Get filter parameters
    category = request.args.get('category', 'all')
    price_filter = request.args.get('price', 'all')
    
    query = Project.query
    
    if category != 'all':
        query = query.filter(Project.tags.contains(category))
    
    if price_filter == 'free':
        query = query.filter(Project.is_free == True)
    elif price_filter == 'paid':
        query = query.filter(Project.is_free == False)
    
    projects = query.order_by(Project.created_at.desc()).all()
    
    return render_template('marketplace.html', projects=projects, category=category, price_filter=price_filter)

@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    if current_user.role != 'developer':
        flash('Only developers can upload projects.', 'error')
        return redirect(url_for('dashboard'))
    
    form = ProjectUploadForm()
    if form.validate_on_submit():
        filename = None
        if form.file.data:
            filename = secure_filename(form.file.data.filename)
            form.file.data.save(os.path.join(UPLOAD_FOLDER, filename))
        
        project = Project(
            title=form.title.data,
            description=form.description.data,
            tags=form.tags.data,
            price=form.price.data if not form.is_free.data else 0.0,
            is_free=form.is_free.data,
            file_url=filename,
            owner_id=current_user.id
        )
        
        db.session.add(project)
        db.session.commit()
        
        flash('Project uploaded successfully!', 'success')
        return redirect(url_for('marketplace'))
    
    return render_template('upload.html', form=form)

@app.route('/study', methods=['GET', 'POST'])
@login_required
def study():
    form = StudySessionForm()
    if form.validate_on_submit():
        filename = None
        if form.file.data:
            filename = secure_filename(form.file.data.filename)
            form.file.data.save(os.path.join(UPLOAD_FOLDER, filename))
        
        # Create study session
        study_session = StudySession(
            title=form.title.data,
            file_url=filename,
            user_id=current_user.id
        )
        
        # Generate AI summary if file is uploaded
        if filename:
            try:
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                summary = generate_study_summary(content, "document")
                study_session.ai_notes = str(summary)
            except Exception as e:
                flash(f'File uploaded but summary generation failed: {str(e)}', 'warning')
        
        db.session.add(study_session)
        db.session.commit()
        
        flash('Study session created successfully!', 'success')
        return redirect(url_for('study'))
    
    # Get user's study sessions
    study_sessions = StudySession.query.filter_by(user_id=current_user.id).order_by(StudySession.created_at.desc()).all()
    
    return render_template('study.html', form=form, study_sessions=study_sessions)

@app.route('/jobs', methods=['GET', 'POST'])
@login_required
def jobs():
    job_form = JobForm()
    
    if job_form.validate_on_submit():
        job = Job(
            company=job_form.company.data,
            title=job_form.title.data,
            status=job_form.status.data,
            deadline=job_form.deadline.data,
            notes=job_form.notes.data,
            user_id=current_user.id
        )
        
        db.session.add(job)
        db.session.commit()
        
        flash('Job application added successfully!', 'success')
        return redirect(url_for('jobs'))
    
    # Get user's job applications
    user_jobs = Job.query.filter_by(user_id=current_user.id).order_by(Job.created_at.desc()).all()
    
    return render_template('jobs.html', job_form=job_form, user_jobs=user_jobs)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/founders')
def founders():
    return render_template('founders.html')

@app.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    data = request.get_json()
    message = data.get('message', '')
    chat_type = data.get('type', 'general')
    
    if not message:
        return jsonify({'error': 'Message is required'}), 400
    
    # Get AI response based on chat type
    response = get_ai_response(message, chat_type, current_user.role)
    
    # Save chat message
    chat_message = ChatMessage(
        user_id=current_user.id,
        message=message,
        response=response,
        chat_type=chat_type
    )
    db.session.add(chat_message)
    db.session.commit()
    
    return jsonify({
        'success': True,
        'response': response
    })

@app.route('/api/resume-analysis', methods=['POST'])
@login_required
def api_resume_analysis():
    data = request.get_json()
    resume_text = data.get('resume_text', '')
    
    if not resume_text:
        return jsonify({'error': 'Resume text is required'}), 400
    
    analysis = analyze_resume(resume_text)
    
    return jsonify(analysis)

@app.route('/api/interview-prep', methods=['POST'])
@login_required
def api_interview_prep():
    data = request.get_json()
    job_title = data.get('job_title', '')
    company = data.get('company', '')
    
    if not job_title:
        return jsonify({'error': 'Job title is required'}), 400
    
    questions = generate_interview_questions(job_title, company)
    
    return jsonify(questions)

# Payment Routes
@app.route('/subscription')
@login_required
def subscription():
    return render_template('subscription.html', user=current_user)

@app.route('/initialize-payment', methods=['POST'])
@login_required
def initialize_payment():
    plan = request.form.get('plan')
    
    # Plan pricing in Naira
    plan_prices = {
        'pro': 15000,
        'premium': 30000
    }
    
    if plan not in plan_prices:
        flash('Invalid subscription plan', 'error')
        return redirect(url_for('subscription'))
    
    amount = plan_prices[plan]
    callback_url = url_for('payment_callback', _external=True)
    
    result = paystack.initialize_payment(
        email=current_user.email,
        amount=amount,
        plan_name=plan,
        user_id=current_user.id,
        callback_url=callback_url
    )
    
    if result.get('status'):
        return redirect(result['data']['authorization_url'])
    else:
        flash('Payment initialization failed', 'error')
        return redirect(url_for('subscription'))

@app.route('/payment/callback')
@login_required
def payment_callback():
    reference = request.args.get('reference')

    if not reference:
        flash('Invalid payment reference.', 'error')
        return redirect(url_for('subscription'))

    try:
        # Verify payment via Paystack helper
        result = paystack.verify_payment(reference)

        if result.get('status') and result['data'].get('status') == 'success':
            data = result['data']
            plan = data.get('metadata', {}).get('plan', 'premium')  # Default to 'premium' if metadata missing
            amount_paid = data.get('amount', 0) / 100  # Convert from kobo to Naira

            # Update user subscription
            current_user.subscription = plan
            db.session.commit()  # Commit user update first

            # Log transaction
            transaction = Transaction(
                amount=amount_paid,
                status='completed',
                plan=plan,
                reference=reference,
                user_id=current_user.id
            )
            db.session.add(transaction)
            db.session.commit()

            flash(f'Successfully subscribed to {plan.title()} plan!', 'success')

        else:
            flash('Payment verification failed. Please try again.', 'error')

    except Exception as e:
        db.session.rollback()  # Rollback in case of DB failure
        flash(f'Error verifying payment: {str(e)}', 'error')

    return redirect(url_for('dashboard'))


# Messaging Routes
@app.route('/messages')
@login_required
def messages():
    conversations = get_user_conversations(current_user.id)
    unread_count = get_unread_message_count(current_user.id)
    return render_template('messages.html', conversations=conversations, unread_count=unread_count)

@app.route('/conversation/<conversation_id>')
@login_required
def conversation_detail(conversation_id):
    messages = get_conversation_messages(conversation_id, current_user.id)
    return render_template('conversation.html', messages=messages, conversation_id=conversation_id)

@app.route('/send-message', methods=['POST'])
@login_required
def send_message_route():
    data = request.get_json()
    recipient_id = data.get('recipient_id')
    content = data.get('content')
    
    if not recipient_id or not content:
        return jsonify({'error': 'Recipient and content required'}), 400
    
    try:
        message = send_message(current_user.id, recipient_id, content)
        return jsonify({'success': True, 'message_id': message.id})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Collaboration Routes
@app.route('/collaborate')
@login_required
def collaborate():
    user_projects = Project.query.filter_by(owner_id=current_user.id).all()
    collaborations = get_user_collaborations(current_user.id)
    return render_template('collaborate.html', projects=user_projects, collaborations=collaborations)

@app.route('/upload-shared-file', methods=['POST'])
@login_required
def upload_shared_file():
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(request.referrer)
    
    file = request.files['file']
    description = request.form.get('description', '')
    is_public = request.form.get('is_public') == 'on'
    project_id = request.form.get('project_id')
    
    if project_id:
        project_id = int(project_id)
    
    shared_file, error = upload_file(file, description, is_public, project_id)
    
    if shared_file:
        flash('File uploaded successfully!', 'success')
    else:
        flash(error, 'error')
    
    return redirect(request.referrer)

@app.route('/invite-collaborator', methods=['POST'])
@login_required
def invite_collaborator_route():
    project_id = request.form.get('project_id')
    user_email = request.form.get('user_email')
    role = request.form.get('role', 'contributor')
    
    # Find user by email
    user = User.query.filter_by(email=user_email).first()
    if not user:
        flash('User not found', 'error')
        return redirect(request.referrer)
    
    flash('Collaboration invitation feature will be fully implemented with API keys', 'info')
    return redirect(request.referrer)

# Analytics Routes
@app.route('/analytics')
@login_required
def analytics_dashboard():
    if current_user.role != 'admin':
        user_analytics = generate_analytics_report(current_user.id, 'user', 30)
        return render_template('user_analytics.html', analytics=user_analytics)
    else:
        platform_analytics = generate_analytics_report(None, 'platform')
        engagement_metrics = generate_analytics_report(None, 'engagement')
        return render_template('admin_analytics.html', 
                             platform=platform_analytics, 
                             engagement=engagement_metrics)

@app.route('/api/analytics/<report_type>')
@login_required
def api_analytics(report_type):
    days = request.args.get('days', 30, type=int)
    
    if report_type == 'user':
        data = generate_analytics_report(current_user.id, 'user', days)
    elif report_type == 'platform' and current_user.role == 'admin':
        data = generate_analytics_report(None, 'platform')
    elif report_type == 'engagement' and current_user.role == 'admin':
        data = generate_analytics_report(None, 'engagement', days)
    elif report_type == 'revenue' and current_user.role == 'admin':
        data = generate_analytics_report(None, 'revenue')
    else:
        return jsonify({'error': 'Unauthorized or invalid report type'}), 403
    
    return jsonify(data)

@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_server_error(e):
    return render_template('500.html'), 500
