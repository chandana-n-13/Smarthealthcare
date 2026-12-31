from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, SubmitField, SelectField, TextAreaField, DateField, IntegerField, FloatField, HiddenField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError, Optional
from models import User

class LoginForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

    def validate_email(self, email):
        import re
        pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email.data.strip()):
            raise ValidationError('Invalid email format. Must contain a valid domain extension (e.g. user@domain.com).')

class RegisterForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField('Email Address', validators=[DataRequired()])
    role = SelectField('Register As', choices=[('Patient', 'Patient'), ('Doctor', 'Doctor')], validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password', message='Passwords must match')])
    
    # Doctor specific fields (optional in base form, mandatory if doctor selected)
    qualification = StringField('Qualification')
    specialization = StringField('Specialization')
    experience_years = IntegerField('Experience (Years)', validators=[Optional()])
    consultation_fee = FloatField('Consultation Fee (₹)', validators=[Optional()])
    
    submit = SubmitField('Create Account')

    def validate_email(self, email):
        import re
        email_str = email.data.lower().strip()
        # Strict email regex format check with domain extension (.com, .org, .in, etc.)
        pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z]{2,}$'
        if not re.match(pattern, email_str):
            raise ValidationError('Invalid email address. Must include a valid domain extension (e.g. name@domain.com).')
        
        # Block invalid placeholder/test domains
        invalid_domains = ['smartcare.com', 'example.com', 'test.com', 'dummy.com']
        domain = email_str.split('@')[-1]
        if domain in invalid_domains:
            raise ValidationError(f'"{domain}" is an invalid email domain. Please use a valid personal or work email address.')

        user = User.query.filter_by(email=email_str).first()
        if user:
            raise ValidationError('Email is already registered. Please login.')

    def validate_password(self, password):
        import re
        p = password.data
        if len(p) < 8:
            raise ValidationError('Password must be at least 8 characters long.')
        if not re.search(r'[A-Z]', p):
            raise ValidationError('Password must contain at least one uppercase letter (A-Z).')
        if not re.search(r'[a-z]', p):
            raise ValidationError('Password must contain at least one lowercase letter (a-z).')
        if not re.search(r'[0-9]', p):
            raise ValidationError('Password must contain at least one digit (0-9).')
        if not re.search(r'[@$!%*?&#^()_+\-=\[\]{};:\'",.<>/|\\]', p):
            raise ValidationError('Password must contain at least one special character (@, $, !, %, etc.).')

class ForgotPasswordForm(FlaskForm):
    email = StringField('Email Address', validators=[DataRequired(), Email()])
    submit = SubmitField('Send OTP')

class ResetPasswordForm(FlaskForm):
    otp = StringField('6-Digit OTP', validators=[DataRequired(), Length(min=6, max=6)])
    password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    submit = SubmitField('Reset Password')

class ChangePasswordForm(FlaskForm):
    current_password = PasswordField('Current Password', validators=[DataRequired()])
    new_password = PasswordField('New Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm New Password', validators=[DataRequired(), EqualTo('new_password')])
    submit = SubmitField('Update Password')

class PatientProfileForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired()])
    dob = DateField('Date of Birth', validators=[Optional()])
    gender = SelectField('Gender', choices=[('', 'Select Gender'), ('Male', 'Male'), ('Female', 'Female'), ('Other', 'Other')])
    blood_group = SelectField('Blood Group', choices=[('', 'Select Blood Group'), ('A+', 'A+'), ('A-', 'A-'), ('B+', 'B+'), ('B-', 'B-'), ('O+', 'O+'), ('O-', 'O-'), ('AB+', 'AB+'), ('AB-', 'AB-')])
    emergency_contact = StringField('Emergency Contact (Optional)', validators=[Optional()])
    address = TextAreaField('Address')
    allergies = TextAreaField('Known Allergies')
    medical_history = TextAreaField('Medical History')
    family_history = TextAreaField('Family Medical History')
    profile_image = FileField('Profile Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Save Profile')

class DoctorProfileForm(FlaskForm):
    name = StringField('Full Name', validators=[DataRequired()])
    qualification = StringField('Qualification', validators=[DataRequired()])
    specialization = StringField('Specialization', validators=[DataRequired()])
    department_id = SelectField('Department', coerce=int, validators=[DataRequired()])
    experience_years = IntegerField('Experience (Years)', validators=[DataRequired()])
    consultation_fee = FloatField('Consultation Fee (₹)', validators=[Optional()])
    availability_schedule = StringField('Availability Schedule', validators=[DataRequired()])
    bio = TextAreaField('Professional Bio')
    profile_image = FileField('Profile Image', validators=[FileAllowed(['jpg', 'png', 'jpeg'], 'Images only!')])
    submit = SubmitField('Update Profile')

class AppointmentForm(FlaskForm):
    department_id = SelectField('Department', coerce=int, validators=[DataRequired()])
    # validate_choice=False allows AJAX-populated doctor options to pass WTForms server-side validation
    doctor_id = SelectField('Select Doctor', coerce=int, validators=[DataRequired()], validate_choice=False)
    appointment_date = DateField('Appointment Date', validators=[DataRequired()])
    time_slot = SelectField('Time Slot', choices=[], validators=[DataRequired()], validate_choice=False)
    reason = TextAreaField('Reason for Visit / Symptoms', validators=[DataRequired()])
    submit = SubmitField('Book Appointment & Generate QR Pass')

class MedicalRecordForm(FlaskForm):
    title = StringField('Record Title', validators=[DataRequired()])
    record_type = SelectField('Record Type', choices=[
        ('Lab Report', 'Lab Report'),
        ('X-Ray', 'X-Ray Report'),
        ('MRI', 'MRI Scan'),
        ('Vaccination', 'Vaccination Record'),
        ('General', 'General Medical File')
    ], validators=[DataRequired()])
    file = FileField('Upload Medical File', validators=[FileAllowed(['pdf', 'jpg', 'jpeg', 'png', 'doc', 'docx'], 'Allowed formats: PDF, JPG, PNG, DOC!')])
    notes = TextAreaField('Notes / Doctor Remarks')
    submit = SubmitField('Upload Record')

class PrescriptionForm(FlaskForm):
    diagnosis = TextAreaField('Diagnosis / Findings', validators=[DataRequired()])
    treatment_advice = TextAreaField('Treatment Advice & Lifestyle Guidance')
    submit = SubmitField('Save & Generate PDF Prescription')

class FeedbackForm(FlaskForm):
    rating = SelectField('Rating', choices=[(5, '5 Stars - Excellent'), (4, '4 Stars - Good'), (3, '3 Stars - Average'), (2, '2 Stars - Poor'), (1, '1 Star - Terrible')], coerce=int, validators=[DataRequired()])
    review = TextAreaField('Review / Experience')
    complaint = TextAreaField('Report Complaint / Issue (Optional)')
    submit = SubmitField('Submit Feedback')

class AIDiseasePredictionForm(FlaskForm):
    # Features for Diabetes / Heart / Risk models
    age = IntegerField('Age', validators=[DataRequired()])
    gender = SelectField('Gender', choices=[(1, 'Male'), (0, 'Female')], coerce=int)
    glucose = FloatField('Glucose Level (mg/dL)', validators=[DataRequired()])
    blood_pressure = FloatField('Blood Pressure (mmHg)', validators=[DataRequired()])
    bmi = FloatField('BMI (Body Mass Index)', validators=[DataRequired()])
    cholesterol = FloatField('Cholesterol Level (mg/dL)', validators=[DataRequired()])
    heart_rate = FloatField('Max Heart Rate (bpm)', validators=[DataRequired()])
    submit = SubmitField('Run AI Prediction')


class ReminderForm(FlaskForm):
    title = StringField('Reminder Title', validators=[DataRequired(), Length(min=2, max=150)])
    reminder_type = SelectField('Reminder Type', choices=[
        ('Medication', '💊 Medication Reminder'),
        ('Appointment', '📅 Appointment Alert'),
        ('Follow-up', '🔁 Follow-up Check'),
        ('Hydration', '💧 Hydration Reminder'),
        ('Exercise', '🏃 Exercise & Wellness'),
        ('Custom', '🔔 Custom Reminder'),
    ], validators=[DataRequired()])
    medicine_name = StringField('Medicine / Drug Name (optional)', validators=[Optional(), Length(max=100)])
    message = TextAreaField('Notes / Instructions (optional)', validators=[Optional()])
    reminder_date = DateField('Date', validators=[DataRequired()])
    reminder_time = StringField('Time (HH:MM)', validators=[DataRequired(), Length(min=4, max=5)])
    repeat = SelectField('Repeat', choices=[
        ('None', 'No Repeat (One Time)'),
        ('Daily', 'Every Day'),
        ('Weekly', 'Every Week'),
        ('Monthly', 'Every Month'),
    ], default='None')
    submit = SubmitField('Save Reminder')

