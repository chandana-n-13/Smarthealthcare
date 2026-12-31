import random
import os
from flask import Blueprint, render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from models import db, User, Doctor, Patient, LoginHistory, ActivityLog, Department
from forms import LoginForm, RegisterForm, ForgotPasswordForm, ResetPasswordForm, ChangePasswordForm
from utils.notifications import create_notification
from werkzeug.utils import secure_filename

auth_bp = Blueprint('auth', __name__)
@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
        
    form = RegisterForm()
    departments = Department.query.all()
    
    if form.validate_on_submit():
        role = form.role.data
        is_approved = True if role == 'Patient' else False  # Doctors require Admin approval
        
        user = User(
            name=form.name.data,
            email=form.email.data.lower().strip(),
            role=role,
            is_approved=is_approved
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()  # Get user.id
        
        if role == 'Patient':
            patient = Patient(user_id=user.id)
            db.session.add(patient)
            flash('Registration successful! Please login to continue.', 'success')
        elif role == 'Doctor':
            doctor = Doctor(
                user_id=user.id,
                qualification=form.qualification.data or 'MBBS',
                specialization=form.specialization.data or 'General Medicine',
                experience_years=form.experience_years.data or 1,
                consultation_fee=form.consultation_fee.data or 50.0,
                status='Pending'
            )
            db.session.add(doctor)
            flash('Doctor account registered! Your account is pending Admin approval.', 'info')
            
        db.session.commit()
        
        # Log activity
        log = ActivityLog(user_id=user.id, action='User Registration', details=f"Registered as {role}", ip_address=request.remote_addr)
        db.session.add(log)
        db.session.commit()
        
        return redirect(url_for('auth.login'))
        
    return render_template('auth/register.html', form=form, departments=departments)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_dashboard(current_user.role)
        
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        
        if user and user.check_password(form.password.data):
            if not user.is_approved:
                flash('Your account is pending admin approval. Please wait for confirmation.', 'warning')
                return render_template('auth/login.html', form=form)
                
            login_user(user)
            
            # Record Login History & Activity
            history = LoginHistory(user_id=user.id, ip_address=request.remote_addr, user_agent=request.user_agent.string)
            log = ActivityLog(user_id=user.id, action='User Login', details=f"Logged in from {request.remote_addr}", ip_address=request.remote_addr)
            db.session.add_all([history, log])
            db.session.commit()
            
            flash(f'Welcome back, {user.name}!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect_dashboard(user.role)
        else:
            flash('Invalid email or password. Please try again.', 'danger')
            
    return render_template('auth/login.html', form=form)


@auth_bp.route('/logout')
@login_required
def logout():
    log = ActivityLog(user_id=current_user.id, action='User Logout', ip_address=request.remote_addr)
    db.session.add(log)
    db.session.commit()
    
    logout_user()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('main.index'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    form = ForgotPasswordForm()
    if form.validate_on_submit():
        user = User.query.filter_by(email=form.email.data.lower()).first()
        if user:
            otp = str(random.randint(100000, 999999))
            user.otp_code = otp
            db.session.commit()
            
            # Send Notification & simulated OTP
            create_notification(
                user_id=user.id,
                title='Password Reset OTP',
                message=f'Your 6-digit OTP code is: {otp}',
                notif_type='Security',
                send_email=True,
                recipient_email=user.email
            )
            session['reset_email'] = user.email
            flash(f'OTP code sent to {user.email}. (Demo OTP: {otp})', 'info')
            return redirect(url_for('auth.reset_password'))
        else:
            flash('No account found with that email address.', 'danger')
            
    return render_template('auth/forgot_password.html', form=form)


@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    form = ResetPasswordForm()
    email = session.get('reset_email')
    
    if not email:
        flash('Please request a password reset first.', 'warning')
        return redirect(url_for('auth.forgot_password'))
        
    if form.validate_on_submit():
        user = User.query.filter_by(email=email).first()
        if user and user.otp_code == form.otp.data:
            user.set_password(form.password.data)
            user.otp_code = None
            db.session.commit()
            session.pop('reset_email', None)
            flash('Password reset successful! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid OTP code. Please check and try again.', 'danger')
            
    return render_template('auth/reset_password.html', form=form)


@auth_bp.route('/change-password', methods=['GET', 'POST'])
@login_required
def change_password():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if current_user.check_password(form.current_password.data):
            current_user.set_password(form.new_password.data)
            db.session.commit()
            flash('Your password has been updated successfully.', 'success')
            return redirect_dashboard(current_user.role)
        else:
            flash('Incorrect current password.', 'danger')
    return render_template('auth/change_password.html', form=form)


def redirect_dashboard(role):
    if role == 'Admin':
        return redirect(url_for('admin.dashboard'))
    elif role == 'Doctor':
        return redirect(url_for('doctor.dashboard'))
    else:
        return redirect(url_for('patient.dashboard'))
