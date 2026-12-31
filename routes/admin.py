from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from utils.decorators import admin_required
from models import db, User, Doctor, Patient, Appointment, Payment, Department, ActivityLog, AIPrediction, Feedback, ContactMessage, Notification
from utils.notifications import create_notification
from sqlalchemy import func
from datetime import datetime, timedelta

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/dashboard')
@login_required
@admin_required
def dashboard():
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.filter_by(status='Approved').count()
    pending_doctors = Doctor.query.filter_by(status='Pending').count()
    total_appointments = Appointment.query.count()
    
    pending_doc_list = Doctor.query.filter_by(status='Pending').all()
    recent_appointments = Appointment.query.order_by(Appointment.created_at.desc()).limit(5).all()
    recent_activities = ActivityLog.query.order_by(ActivityLog.timestamp.desc()).limit(10).all()
    departments = Department.query.all()
    contact_messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()

    return render_template(
        'admin/dashboard.html',
        total_patients=total_patients,
        total_doctors=total_doctors,
        pending_doctors=pending_doctors,
        total_appointments=total_appointments,
        pending_doc_list=pending_doc_list,
        recent_appointments=recent_appointments,
        recent_activities=recent_activities,
        departments=departments,
        contact_messages=contact_messages
    )


@admin_bp.route('/analytics-data')
@login_required
@admin_required
def analytics_data():
    # 1. Monthly Revenue & Appointments Chart
    months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    monthly_appointments = [12, 19, 15, 25, 32, 28, 45, 38, 50, 42, 60, 55]
    monthly_revenue = [600, 950, 750, 1250, 1600, 1400, 2250, 1900, 2500, 2100, 3000, 2750]

    # 2. Disease Statistics (from AI Predictions)
    disease_counts = db.session.query(AIPrediction.prediction_type, func.count(AIPrediction.id)).group_by(AIPrediction.prediction_type).all()
    disease_labels = [d[0] for d in disease_counts] or ['Diabetes Risk', 'Cardiovascular Risk', 'Hypertension', 'Viral Infections']
    disease_data = [d[1] for d in disease_counts] or [45, 30, 25, 60]

    # 3. Department Distribution
    dept_counts = db.session.query(Department.name, func.count(Doctor.id)).join(Doctor, Department.id == Doctor.department_id, isouter=True).group_by(Department.name).all()
    dept_labels = [d[0] for d in dept_counts] or ['Cardiology', 'Neurology', 'Pediatrics', 'Orthopedics', 'General Medicine']
    dept_data = [d[1] for d in dept_counts] or [5, 4, 3, 4, 8]

    return jsonify({
        'months': months,
        'appointments': monthly_appointments,
        'revenue': monthly_revenue,
        'disease_labels': disease_labels,
        'disease_data': disease_data,
        'dept_labels': dept_labels,
        'dept_data': dept_data
    })

@admin_bp.route('/approve-doctor/<int:doctor_id>', methods=['POST'])
@login_required
@admin_required
def approve_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.status = 'Approved'
    doctor.user.is_approved = True
    db.session.commit()
    flash(f'Dr. {doctor.user.name} has been approved successfully.', 'success')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/reject-doctor/<int:doctor_id>', methods=['POST'])
@login_required
@admin_required
def reject_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    doctor.status = 'Rejected'
    doctor.user.is_approved = False
    db.session.commit()
    flash(f'Dr. {doctor.user.name} application rejected.', 'danger')
    return redirect(url_for('admin.dashboard'))

@admin_bp.route('/add-department', methods=['GET', 'POST'])
@login_required
@admin_required
def add_department():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        icon = request.form.get('icon', 'fa-stethoscope').strip() or 'fa-stethoscope'
        
        if not name:
            flash('Department name is required.', 'danger')
            return redirect(url_for('admin.add_department') if request.referrer and 'add-department' in request.referrer else url_for('admin.dashboard'))
        
        existing = Department.query.filter(func.lower(Department.name) == func.lower(name)).first()
        if existing:
            flash(f'Department "{name}" already exists.', 'warning')
            return redirect(url_for('admin.add_department') if request.referrer and 'add-department' in request.referrer else url_for('admin.dashboard'))
        
        try:
            dept = Department(name=name, description=description, icon=icon)
            db.session.add(dept)
            db.session.commit()
            
            log = ActivityLog(
                user_id=current_user.id,
                action='Admin Created Department',
                details=f"Admin created medical department '{name}'",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
            
            flash(f'Department "{name}" created successfully.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error creating department: {str(e)}', 'danger')
            
        return redirect(url_for('admin.dashboard'))

    departments = Department.query.all()
    return render_template('admin/add_department.html', departments=departments)


@admin_bp.route('/add-doctor', methods=['GET', 'POST'])
@login_required
@admin_required
def add_doctor():
    departments = Department.query.all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        department_id = request.form.get('department_id')
        specialization = request.form.get('specialization', '').strip()
        qualification = request.form.get('qualification', '').strip() or 'MBBS, MD'
        experience_years = request.form.get('experience_years', '1')
        consultation_fee = request.form.get('consultation_fee', '50.0')
        availability_schedule = request.form.get('availability_schedule', '').strip() or 'Mon-Fri: 09:00 AM - 05:00 PM'
        bio = request.form.get('bio', '').strip()
        
        if not name or not email or not password or not specialization:
            flash('Please fill in all required fields (Doctor Name, Email, Password, and Specialization).', 'danger')
            return redirect(url_for('admin.add_doctor') if request.referrer and 'add-doctor' in request.referrer else url_for('admin.dashboard'))
            
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash(f'An account with email "{email}" already exists.', 'danger')
            return redirect(url_for('admin.add_doctor') if request.referrer and 'add-doctor' in request.referrer else url_for('admin.dashboard'))
            
        try:
            exp_val = int(experience_years)
        except (ValueError, TypeError):
            exp_val = 1
            
        try:
            fee_val = float(consultation_fee)
        except (ValueError, TypeError):
            fee_val = 50.0

        dept = None
        if department_id:
            try:
                dept = Department.query.get(int(department_id))
            except (ValueError, TypeError):
                dept = None

        try:
            user = User(
                name=name,
                email=email,
                role='Doctor',
                is_approved=True
            )
            user.set_password(password)
            db.session.add(user)
            db.session.flush()
            
            doctor = Doctor(
                user_id=user.id,
                department_id=dept.id if dept else None,
                qualification=qualification,
                specialization=specialization,
                experience_years=exp_val,
                consultation_fee=fee_val,
                availability_schedule=availability_schedule,
                bio=bio,
                rating=5.0,
                status='Approved'
            )
            db.session.add(doctor)
            
            log = ActivityLog(
                user_id=current_user.id,
                action='Admin Created Doctor',
                details=f"Admin added doctor Dr. {name} ({specialization})",
                ip_address=request.remote_addr
            )
            db.session.add(log)
            db.session.commit()
            
            flash(f'Dr. {name} has been added and registered successfully as an approved doctor.', 'success')
            return redirect(url_for('main.doctors'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error registering doctor: {str(e)}', 'danger')
            return redirect(url_for('admin.dashboard'))

    return render_template('admin/add_doctor.html', departments=departments)




@admin_bp.route('/support-inbox')
@login_required
@admin_required
def support_inbox():
    messages = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return render_template('admin/support_inbox.html', messages=messages)


@admin_bp.route('/support-inbox/reply/<int:msg_id>', methods=['POST'])
@login_required
@admin_required
def reply_contact_message(msg_id):
    msg = ContactMessage.query.get_or_404(msg_id)
    reply_text = request.form.get('reply', '').strip()
    if reply_text:
        msg.admin_reply = reply_text
        msg.replied_at = datetime.now()
        msg.replied_by = current_user.id
        msg.status = 'Replied'

        # Link user if not already linked
        target_user = None
        if msg.user_id:
            target_user = User.query.get(msg.user_id)
        elif msg.email:
            target_user = User.query.filter_by(email=msg.email).first()
            if target_user:
                msg.user_id = target_user.id

        if target_user:
            create_notification(
                user_id=target_user.id,
                title="Support Message Reply",
                message=f"Admin responded to your support enquiry: \"{reply_text[:80]}...\"",
                notif_type="System",
                send_email=True,
                recipient_email=target_user.email
            )

        db.session.commit()
        flash(f'Reply sent successfully to {msg.name} ({msg.email}).', 'success')
    else:
        flash('Reply content cannot be empty.', 'warning')
    return redirect(url_for('admin.support_inbox'))


@admin_bp.route('/support-inbox/delete/<int:msg_id>', methods=['POST'])
@login_required
@admin_required
def delete_contact_message(msg_id):
    msg = ContactMessage.query.get_or_404(msg_id)
    db.session.delete(msg)
    db.session.commit()
    flash('Support message deleted.', 'success')
    return redirect(url_for('admin.support_inbox'))


