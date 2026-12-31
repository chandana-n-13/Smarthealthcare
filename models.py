from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='Patient')  # Admin, Doctor, Patient
    phone = db.Column(db.String(20), nullable=True)
    is_approved = db.Column(db.Boolean, default=True)  # Admin approves Doctors
    profile_image = db.Column(db.String(255), default='default_profile.png')
    created_at = db.Column(db.DateTime, default=datetime.now)
    otp_code = db.Column(db.String(6), nullable=True)
    
    # Relationships
    admin_profile = db.relationship('Admin', backref='user', uselist=False, cascade='all, delete-orphan')
    doctor_profile = db.relationship('Doctor', backref='user', uselist=False, cascade='all, delete-orphan')
    patient_profile = db.relationship('Patient', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    login_histories = db.relationship('LoginHistory', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    activity_logs = db.relationship('ActivityLog', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<User {self.email} ({self.role})>'


class Admin(db.Model):
    __tablename__ = 'admin'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    permissions = db.Column(db.String(255), default='ALL')
    created_at = db.Column(db.DateTime, default=datetime.now)


class Department(db.Model):
    __tablename__ = 'departments'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    icon = db.Column(db.String(50), default='fa-stethoscope')
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    doctors = db.relationship('Doctor', backref='department', lazy=True)
    appointments = db.relationship('Appointment', backref='department', lazy=True)


class Doctor(db.Model):
    __tablename__ = 'doctors'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    qualification = db.Column(db.String(150), nullable=False)
    specialization = db.Column(db.String(150), nullable=False)
    experience_years = db.Column(db.Integer, default=0)
    consultation_fee = db.Column(db.Float, default=50.0)
    availability_schedule = db.Column(db.String(255), default='Mon-Fri: 09:00 AM - 05:00 PM')
    bio = db.Column(db.Text, nullable=True)
    rating = db.Column(db.Float, default=5.0)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected
    
    appointments = db.relationship('Appointment', backref='doctor', lazy=True)
    prescriptions = db.relationship('Prescription', backref='doctor', lazy=True)
    feedbacks = db.relationship('Feedback', backref='doctor', lazy=True)


class Patient(db.Model):
    __tablename__ = 'patients'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    dob = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10), nullable=True)
    blood_group = db.Column(db.String(10), nullable=True)
    emergency_contact = db.Column(db.String(20), nullable=True)
    address = db.Column(db.Text, nullable=True)
    allergies = db.Column(db.Text, nullable=True)
    medical_history = db.Column(db.Text, nullable=True)
    family_history = db.Column(db.Text, nullable=True)
    
    appointments = db.relationship('Appointment', backref='patient', lazy=True)
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy=True)
    prescriptions = db.relationship('Prescription', backref='patient', lazy=True)
    reports = db.relationship('Report', backref='patient', lazy=True)
    payments = db.relationship('Payment', backref='patient', lazy=True)
    feedbacks = db.relationship('Feedback', backref='patient', lazy=True)
    ai_predictions = db.relationship('AIPrediction', backref='patient', lazy=True)
    health_tips = db.relationship('PersonalizedHealthTip', backref='patient', lazy=True, cascade='all, delete-orphan')
    lab_analyses = db.relationship('LabReportAnalysis', backref='patient', lazy=True, cascade='all, delete-orphan')


class Appointment(db.Model):
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id'), nullable=True)
    appointment_date = db.Column(db.Date, nullable=False)
    time_slot = db.Column(db.String(20), nullable=False)
    reason = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Scheduled')  # Scheduled, Approved, Completed, Cancelled, Rejected
    qr_code_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    prescription = db.relationship('Prescription', backref='appointment', uselist=False)
    payment = db.relationship('Payment', backref='appointment', uselist=False)
    video_consultation = db.relationship('VideoConsultation', backref='appointment', uselist=False)


class MedicalRecord(db.Model):
    __tablename__ = 'medical_records'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    record_type = db.Column(db.String(50), nullable=False)  # Lab Report, X-Ray, MRI, Vaccination, General
    file_path = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    uploaded_at = db.Column(db.DateTime, default=datetime.now)


class Prescription(db.Model):
    __tablename__ = 'prescriptions'
    
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    treatment_advice = db.Column(db.Text, nullable=True)
    pdf_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)
    
    medicines = db.relationship('Medicine', backref='prescription', lazy=True, cascade='all, delete-orphan')


class Medicine(db.Model):
    __tablename__ = 'medicines'
    
    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey('prescriptions.id', ondelete='CASCADE'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    dosage = db.Column(db.String(50), nullable=False)    # e.g. 500mg, 1 tablet
    duration = db.Column(db.String(50), nullable=False)  # e.g. 5 days, 2 weeks
    frequency = db.Column(db.String(50), default='1-0-1') # e.g. 1-0-1 (morning-afternoon-night)
    instructions = db.Column(db.String(200), nullable=True) # e.g. After meals


class Report(db.Model):
    __tablename__ = 'reports'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    report_type = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    summary = db.Column(db.Text, nullable=True)
    file_path = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)


class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id'), nullable=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False)  # UPI, QR Code, Credit Card, Debit Card, Net Banking
    transaction_id = db.Column(db.String(100), unique=True, nullable=False)
    status = db.Column(db.String(20), default='Completed')  # Pending, Completed, Failed, Refunded
    receipt_pdf = db.Column(db.String(255), nullable=True)
    payment_date = db.Column(db.DateTime, default=datetime.now)


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(50), default='System')  # Appointment, Prescription, Payment, General
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)


class VideoConsultation(db.Model):
    __tablename__ = 'video_consultations'
    
    id = db.Column(db.Integer, primary_key=True)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete='CASCADE'), nullable=False)
    room_name = db.Column(db.String(100), unique=True, nullable=False)
    join_url = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default='Scheduled') # Scheduled, Active, Ended
    consultation_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)


class Feedback(db.Model):
    __tablename__ = 'feedback'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    rating = db.Column(db.Integer, nullable=False)  # 1 to 5 stars
    review = db.Column(db.Text, nullable=True)
    complaint = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)


class AIPrediction(db.Model):
    __tablename__ = 'ai_predictions'
    
    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    prediction_type = db.Column(db.String(50), nullable=False) # Diabetes, Heart Disease, Blood Pressure, Risk Score
    input_data = db.Column(db.Text, nullable=False)             # JSON string of input parameters
    result = db.Column(db.String(100), nullable=False)          # High Risk, Normal, Moderate Risk, etc.
    confidence_score = db.Column(db.Float, default=0.0)
    recommendation = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)


class LoginHistory(db.Model):
    __tablename__ = 'login_history'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    user_agent = db.Column(db.String(255), nullable=True)
    login_time = db.Column(db.DateTime, default=datetime.now)


class ActivityLog(db.Model):
    __tablename__ = 'activity_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=True)
    action = db.Column(db.String(100), nullable=False)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(45), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.now)


class Reminder(db.Model):
    """Smart Reminders Module — medication, appointment, and custom health reminders."""
    __tablename__ = 'reminders'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=True)
    reminder_type = db.Column(db.String(50), default='Custom')  # Medication, Appointment, Follow-up, Custom
    reminder_date = db.Column(db.Date, nullable=False)
    reminder_time = db.Column(db.String(10), nullable=False)    # HH:MM format
    repeat = db.Column(db.String(20), default='None')           # None, Daily, Weekly, Monthly
    status = db.Column(db.String(20), default='Active')         # Active, Completed, Dismissed
    # Optional links
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete='SET NULL'), nullable=True)
    medicine_name = db.Column(db.String(100), nullable=True)    # e.g. Metformin 500mg
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('reminders', lazy='dynamic', cascade='all, delete-orphan'))


class PersonalizedHealthTip(db.Model):
    """AI Personalized Health Tips & Wellness Plan Model"""
    __tablename__ = 'personalized_health_tips'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    goal_category = db.Column(db.String(50), nullable=False, default='General Wellness')  # Heart Health, Diabetes Care, Weight Loss, Stress Management, Immunity, General Wellness
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    actionable_steps = db.Column(db.Text, nullable=True)  # JSON list string of daily checklist steps
    difficulty = db.Column(db.String(20), default='Easy') # Easy, Moderate, Advanced
    is_bookmarked = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)


class LabReportAnalysis(db.Model):
    """AI Lab Report Analyzer - stores structured diagnostic analysis results."""
    __tablename__ = 'lab_report_analyses'

    id = db.Column(db.Integer, primary_key=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    record_id = db.Column(db.Integer, db.ForeignKey('medical_records.id', ondelete='SET NULL'), nullable=True)
    panel_type = db.Column(db.String(50), nullable=False)  # CBC, Lipid Profile, Diabetes, KFT, LFT
    input_data = db.Column(db.Text, nullable=False)          # JSON of entered lab values
    summary_status = db.Column(db.String(50), default='Normal')  # Normal, Mild Abnormality, Attention Required
    abnormal_count = db.Column(db.Integer, default=0)
    analysis_json = db.Column(db.Text, nullable=True)        # JSON of full biomarker analysis
    created_at = db.Column(db.DateTime, default=datetime.now)


class ContactMessage(db.Model):
    """Stores user inquiries from the Support / Contact page."""
    __tablename__ = 'contact_messages'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    admin_reply = db.Column(db.Text, nullable=True)
    replied_at = db.Column(db.DateTime, nullable=True)
    replied_by = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    status = db.Column(db.String(20), default='Pending')  # Pending, Replied
    created_at = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', foreign_keys=[user_id], backref=db.backref('support_messages', lazy='dynamic'))
    replier = db.relationship('User', foreign_keys=[replied_by])



class ChatMessage(db.Model):
    """Stores chat messages between user and AI chatbot."""
    __tablename__ = 'chat_messages'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # 'user' or 'assistant'
    content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.now)

    user = db.relationship('User', backref=db.backref('chat_messages', lazy='dynamic', cascade='all, delete-orphan'))
