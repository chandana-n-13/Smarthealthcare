import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from models import db, Appointment, Doctor, Department, Patient, Payment, User
from forms import AppointmentForm
from utils.qr_generator import generate_appointment_qr
from utils.notifications import create_notification
from datetime import datetime

appointment_bp = Blueprint('appointment', __name__, url_prefix='/appointment')

@appointment_bp.route('/book', methods=['GET', 'POST'])
@login_required
def book():
    if current_user.role != 'Patient':
        flash('Only registered patients can book appointments.', 'warning')
        return redirect(url_for('main.index'))

    patient = current_user.patient_profile
    if not patient:
        flash('Please complete your patient profile before booking an appointment.', 'warning')
        return redirect(url_for('patient.profile'))

    form = AppointmentForm()

    # Populate Department dropdown choices
    departments = Department.query.all()
    form.department_id.choices = [(d.id, d.name) for d in departments]

    # Populate initial doctor choices from the first department (or selected dept via query param)
    # validate_choice=False on the form field allows AJAX-selected doctors to pass validation
    selected_dept = request.args.get('department_id', type=int) or (departments[0].id if departments else None)
    if selected_dept:
        doctors = Doctor.query.filter_by(status='Approved', department_id=selected_dept).all()
    else:
        doctors = Doctor.query.filter_by(status='Approved').all()
    form.doctor_id.choices = [(doc.id, f"Dr. {doc.user.name} ({doc.specialization})") for doc in doctors]

    if request.method == 'POST':
        if form.validate_on_submit():
            # Prevent booking past dates & past time slots for today
            from datetime import date, datetime, timedelta
            from models import Reminder
            if form.appointment_date.data < date.today():
                flash('Appointment date cannot be in the past. Please select today or a future date.', 'danger')
                return render_template('appointment/book.html', form=form, departments=departments, doctors=doctors, today_date=date.today().isoformat())

            if form.appointment_date.data == date.today():
                now_mins = datetime.now().hour * 60 + datetime.now().minute
                slot_str = (form.time_slot.data or '').strip()
                try:
                    start_part = slot_str.split('-')[0].strip()
                    dt = datetime.strptime(start_part, '%I:%M %p')
                    slot_mins = dt.hour * 60 + dt.minute
                    if slot_mins <= now_mins:
                        flash('The selected time slot has already passed for today. Please select an upcoming time slot or a future date.', 'danger')
                        return render_template('appointment/book.html', form=form, departments=departments, doctors=doctors, today_date=date.today().isoformat())
                except Exception:
                    pass

            doctor = Doctor.query.get(form.doctor_id.data)
            if not doctor:
                flash('Selected doctor not found. Please try again.', 'danger')
                return render_template('appointment/book.html', form=form, departments=departments, doctors=doctors, today_date=date.today().isoformat())

            appointment = Appointment(
                patient_id=patient.id,
                doctor_id=doctor.id,
                department_id=form.department_id.data,
                appointment_date=form.appointment_date.data,
                time_slot=form.time_slot.data,
                reason=form.reason.data,
                status='Scheduled'
            )
            db.session.add(appointment)
            db.session.flush()

            # Generate Appointment Pass QR Code
            qr_folder = os.path.join(current_app.config['UPLOAD_FOLDER'], 'qrcodes')
            qr_filename = generate_appointment_qr(
                appointment_id=appointment.id,
                patient_name=current_user.name,
                doctor_name=doctor.user.name,
                date_str=str(appointment.appointment_date),
                time_slot=appointment.time_slot,
                output_folder=qr_folder
            )
            appointment.qr_code_path = qr_filename

            # Create an appointment reminder for the patient
            try:
                # Extract time if possible
                t_str = appointment.time_slot.split('-')[0].strip() if appointment.time_slot else '09:00 AM'
                try:
                    t_parsed = datetime.strptime(t_str, '%I:%M %p').strftime('%H:%M')
                except Exception:
                    t_parsed = '09:00'

                appt_reminder = Reminder(
                    user_id=current_user.id,
                    title=f"Appointment with Dr. {doctor.user.name}",
                    message=f"Consultation scheduled on {appointment.appointment_date} at {appointment.time_slot}. Reason: {appointment.reason or 'General checkup'}",
                    reminder_type='Appointment',
                    reminder_date=appointment.appointment_date,
                    reminder_time=t_parsed,
                    repeat='None',
                    appointment_id=appointment.id,
                    status='Active'
                )
                db.session.add(appt_reminder)
            except Exception as re_err:
                print(f"Error creating reminder for appointment: {re_err}")

            db.session.commit()

            # Send Notification & Email Alert to Patient
            create_notification(
                user_id=current_user.id,
                title='Appointment Scheduled',
                message=f"Appointment booked with Dr. {doctor.user.name} for {appointment.appointment_date} at {appointment.time_slot}. Department: {doctor.department.name if doctor.department else 'General'}.",
                notif_type='Appointment',
                send_email=True,
                recipient_email=current_user.email
            )

            # Send Notification & Email Alert to Doctor
            if doctor.user:
                create_notification(
                    user_id=doctor.user.id,
                    title='New Appointment Scheduled',
                    message=f"Patient {current_user.name} has booked an appointment for {appointment.appointment_date} at {appointment.time_slot}. Reason: {appointment.reason or 'General'}.",
                    notif_type='Appointment',
                    send_email=True,
                    recipient_email=doctor.user.email
                )

            flash('Appointment confirmed successfully! Here is your official QR Code pass.', 'success')
            return redirect(url_for('appointment.ticket', appointment_id=appointment.id))
        else:
            for field, errors in form.errors.items():
                for error in errors:
                    flash(f"{getattr(form, field).label.text if hasattr(form, field) else field}: {error}", 'danger')

    from datetime import date
    return render_template('appointment/book.html', form=form, departments=departments, doctors=doctors, today_date=date.today().isoformat())

@appointment_bp.route('/get-doctors/<int:dept_id>')
def get_doctors_by_dept(dept_id):
    doctors = Doctor.query.filter_by(status='Approved', department_id=dept_id).all()
    doctors_data = [{'id': doc.id, 'name': doc.user.name, 'specialization': doc.specialization} for doc in doctors]
    return jsonify(doctors_data)

@appointment_bp.route('/get-slots/<int:doctor_id>')
def get_slots_by_doctor(doctor_id):
    import re
    from datetime import date as dt_date, datetime, time, timedelta

    doctor = Doctor.query.get_or_404(doctor_id)
    selected_date_str = request.args.get('date', '')

    if not selected_date_str:
        return jsonify({'slots': [], 'message': 'No date provided'})

    try:
        selected_date = datetime.strptime(selected_date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'slots': [], 'message': 'Invalid date format'})

    is_weekend = selected_date.weekday() in (5, 6) # 5 = Saturday, 6 = Sunday

    if is_weekend:
        # Weekend On-Call Duty: 3 dedicated limited time slots
        candidate_slots = [
            {'slot': '10:00 AM - 10:30 AM', 'start_mins': 600},
            {'slot': '11:30 AM - 12:00 PM', 'start_mins': 690},
            {'slot': '02:30 PM - 03:00 PM', 'start_mins': 870}
        ]
    else:
        # Weekdays: 6 realistic, well-spaced consultation slots EXCLUDING Lunch Break (1:00 PM - 2:00 PM)
        # Morning Session: 09:30 AM, 10:30 AM, 11:30 AM
        # Afternoon Session: 02:30 PM, 03:30 PM, 04:30 PM
        candidate_slots = [
            {'slot': '09:30 AM - 10:00 AM', 'start_mins': 570},
            {'slot': '10:30 AM - 11:00 AM', 'start_mins': 630},
            {'slot': '11:30 AM - 12:00 PM', 'start_mins': 690},
            {'slot': '02:30 PM - 03:00 PM', 'start_mins': 870},
            {'slot': '03:30 PM - 04:00 PM', 'start_mins': 930},
            {'slot': '04:30 PM - 05:00 PM', 'start_mins': 990}
        ]

    # Filter past time slots if selected_date is Today
    today = dt_date.today()
    if selected_date == today:
        now = datetime.now()
        now_mins = now.hour * 60 + now.minute
        candidate_slots = [s for s in candidate_slots if s['start_mins'] > now_mins]

    # Filter out already booked slots for this doctor on this date
    booked_appts = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == selected_date,
        Appointment.status.in_(['Scheduled', 'Approved'])
    ).all()
    booked_slot_strings = set(a.time_slot for a in booked_appts if a.time_slot)

    available_slots = [s['slot'] for s in candidate_slots if s['slot'] not in booked_slot_strings]

    return jsonify({
        'slots': available_slots,
        'doctor_name': doctor.user.name,
        'schedule': doctor.availability_schedule,
        'is_weekend': is_weekend,
        'weekend_note': '⚡ Weekend On-Call Duty (Limited emergency consultation slots)' if is_weekend else None
    })

@appointment_bp.route('/list')
@login_required
def list_appointments():
    if current_user.role == 'Patient':
        patient = current_user.patient_profile
        appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).all()
    elif current_user.role == 'Doctor':
        doctor = current_user.doctor_profile
        appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(Appointment.appointment_date.desc()).all()
    else:
        appointments = Appointment.query.order_by(Appointment.appointment_date.desc()).all()

    return render_template('appointment/list.html', appointments=appointments)

@appointment_bp.route('/ticket/<int:appointment_id>')
@login_required
def ticket(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    return render_template('appointment/ticket.html', appointment=appointment)

@appointment_bp.route('/cancel/<int:appointment_id>', methods=['POST'])
@login_required
def cancel(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.prescription:
        flash('Cannot cancel this appointment because a digital prescription has already been issued.', 'warning')
        return redirect(url_for('appointment.list_appointments'))
    if appointment.status == 'Completed':
        flash('Cannot cancel an appointment that has already been completed.', 'warning')
        return redirect(url_for('appointment.list_appointments'))
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('appointment.list_appointments'))
