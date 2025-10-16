from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, TextAreaField, FloatField, SelectField, DateField, BooleanField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange

class SignupForm(FlaskForm):
    fullname = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    username = StringField('Username', validators=[DataRequired(), Length(min=4, max=64)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', 
                                   validators=[DataRequired(), EqualTo('password')])
    role = SelectField('I am a:', choices=[
        ('student', 'Student'),
        ('developer', 'Developer'),
        ('job_seeker', 'Job Seeker')
    ], validators=[DataRequired()])

class LoginForm(FlaskForm):
    login = StringField('Email or Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class ProjectUploadForm(FlaskForm):
    title = StringField('Project Title', validators=[DataRequired(), Length(min=5, max=200)])
    description = TextAreaField('Description', validators=[DataRequired(), Length(min=20, max=1000)])
    tags = StringField('Tags (comma-separated)', validators=[DataRequired()])
    price = FloatField('Price (₦)', validators=[NumberRange(min=0, max=1000000)])
    is_free = BooleanField('Make this project free')
    file = FileField('Project File', validators=[FileAllowed(['zip', 'tar', 'gz', 'py', 'js', 'html', 'css'])])

class JobForm(FlaskForm):
    company = StringField('Company Name', validators=[DataRequired(), Length(min=2, max=200)])
    title = StringField('Job Title', validators=[DataRequired(), Length(min=5, max=200)])
    status = SelectField('Status', choices=[
        ('applied', 'Applied'),
        ('interview', 'Interview Scheduled'),
        ('rejected', 'Rejected'),
        ('offer', 'Offer Received')
    ])
    deadline = DateField('Application Deadline')
    notes = TextAreaField('Notes')

class StudySessionForm(FlaskForm):
    title = StringField('Study Session Title', validators=[DataRequired(), Length(min=5, max=200)])
    file = FileField('Upload Study Material', validators=[FileAllowed(['pdf', 'txt', 'docx'])])
    youtube_url = StringField('YouTube URL (optional)')
