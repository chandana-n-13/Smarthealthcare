import os
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_from_directory, current_app, jsonify
from flask_login import login_required, current_user
from utils.decorators import doctor_required
from models import db, Doctor, Appointment, Prescription, Medicine, Patient, MedicalRecord, User, Department
from forms import DoctorProfileForm, PrescriptionForm
from utils.pdf_generator import generate_prescription_pdf
from datetime import date

doctor_bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@doctor_bp.route('/dashboard')
@login_required
@doctor_required
def dashboard():
    doctor = current_user.doctor_profile
    if not doctor:
        flash('Doctor profile not found.', 'danger')
        return redirect(url_for('main.index'))
        
    today = date.today()
    today_appointments = Appointment.query.filter_by(doctor_id=doctor.id, appointment_date=today).all()
    all_appointments = Appointment.query.filter_by(doctor_id=doctor.id).order_by(Appointment.appointment_date.desc()).all()
    total_prescriptions = Prescription.query.filter_by(doctor_id=doctor.id).count()

    return render_template(
        'doctor/dashboard.html',
        doctor=doctor,
        today_appointments=today_appointments,
        all_appointments=all_appointments,
        total_prescriptions=total_prescriptions
    )

@doctor_bp.route('/schedule', methods=['GET', 'POST'])
@login_required
@doctor_required
def schedule():
    doctor = current_user.doctor_profile
    form = DoctorProfileForm(obj=doctor)
    form.department_id.choices = [(d.id, d.name) for d in Department.query.all()]

    if request.method == 'GET':
        form.name.data = current_user.name

    if form.validate_on_submit():
        doctor.qualification = form.qualification.data
        doctor.specialization = form.specialization.data
        doctor.department_id = form.department_id.data
        doctor.experience_years = form.experience_years.data
        if form.consultation_fee.data is not None:
            doctor.consultation_fee = form.consultation_fee.data
        doctor.availability_schedule = form.availability_schedule.data
        doctor.bio = form.bio.data
        if form.name.data:
            current_user.name = form.name.data.strip()
        db.session.commit()
        flash('Profile and schedule updated successfully.', 'success')
        return redirect(url_for('doctor.dashboard'))

    return render_template('doctor/schedule.html', form=form, doctor=doctor)

@doctor_bp.route('/appointment/<int:appointment_id>/status/<string:new_status>', methods=['POST'])
@login_required
@doctor_required
def update_appointment_status(appointment_id, new_status):
    doctor = current_user.doctor_profile
    appointment = Appointment.query.get_or_404(appointment_id)
    if appointment.doctor_id != doctor.id:
        flash('Unauthorized access to this appointment.', 'danger')
        return redirect(url_for('doctor.dashboard'))

    valid_statuses = {'Approved', 'Completed', 'Cancelled'}
    if new_status not in valid_statuses:
        flash('Invalid appointment status requested.', 'danger')
        return redirect(url_for('doctor.dashboard'))

    if appointment.status == 'Cancelled':
        flash('This appointment is cancelled and cannot be changed.', 'warning')
        return redirect(url_for('doctor.dashboard'))

    # ── Approve: require prescription first ──────────────────
    if new_status == 'Approved':
        if not appointment.prescription:
            flash(
                f'Cannot approve Appointment #SC-{appointment.id} — '
                'please write a prescription first before approving.',
                'warning'
            )
            return redirect(url_for('doctor.dashboard'))

    # ── Cancel: store reason ──────────────────────────────────
    cancel_note = ''
    if new_status == 'Cancelled':
        if appointment.prescription:
            flash('Cannot cancel this appointment because a digital prescription has already been issued.', 'warning')
            return redirect(url_for('doctor.dashboard'))
        if appointment.status == 'Completed':
            flash('Cannot cancel an appointment that is already completed.', 'warning')
            return redirect(url_for('doctor.dashboard'))
        cancel_reason = request.form.get('cancel_reason', '').strip()
        if cancel_reason:
            cancel_note = f' Reason: {cancel_reason}'
            appointment.reason = (appointment.reason or '') + f' [Cancelled — {cancel_reason}]'

    appointment.status = new_status
    db.session.commit()

    # Notify patient of status change
    from utils.notifications import create_notification
    status_msg = (
        f"Your appointment with Dr. {current_user.name} on "
        f"{appointment.appointment_date} at {appointment.time_slot} "
        f"is now marked as {new_status}.{cancel_note}"
    )
    create_notification(
        user_id=appointment.patient.user.id,
        title=f"Appointment {new_status}",
        message=status_msg,
        notif_type='Appointment',
        send_email=True,
        recipient_email=appointment.patient.user.email
    )

    flash(f"Appointment #SC-{appointment.id} successfully updated to '{new_status}'.", 'success')
    return redirect(url_for('doctor.dashboard'))

@doctor_bp.route('/patient/<int:patient_id>/summary')
@login_required
@doctor_required
def patient_summary(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.created_at.desc()).limit(5).all()
    records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.uploaded_at.desc()).limit(5).all()
    
    return jsonify({
        'name': patient.user.name,
        'email': patient.user.email,
        'gender': patient.gender or 'Not Specified',
        'blood_group': patient.blood_group or 'Not Specified',
        'dob': str(patient.dob) if patient.dob else 'Not Specified',
        'emergency_contact': patient.emergency_contact or 'N/A',
        'allergies': patient.allergies or 'None reported',
        'medical_history': patient.medical_history or 'No chronic history recorded',
        'family_history': patient.family_history or 'No family history recorded',
        'prescriptions_count': len(prescriptions),
        'records_count': len(records),
        'recent_prescriptions': [{
            'id': p.id,
            'diagnosis': p.diagnosis,
            'date': p.created_at.strftime('%d %b %Y')
        } for p in prescriptions]
    })

@doctor_bp.route('/write-prescription/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
@doctor_required
def write_prescription(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    doctor = current_user.doctor_profile
    if appointment.doctor_id != doctor.id:
        flash('Unauthorized access to this appointment prescription.', 'danger')
        return redirect(url_for('doctor.dashboard'))

    if appointment.status == 'Cancelled':
        flash('Cannot prescribe or edit medication for a cancelled appointment.', 'warning')
        return redirect(url_for('doctor.dashboard'))

    patient = appointment.patient
    existing_prescription = Prescription.query.filter_by(appointment_id=appointment.id).first()
    form = PrescriptionForm()

    if request.method == 'GET' and existing_prescription:
        form.diagnosis.data = existing_prescription.diagnosis
        form.treatment_advice.data = existing_prescription.treatment_advice

    if form.validate_on_submit():
        if existing_prescription:
            # Update existing prescription details
            existing_prescription.diagnosis = form.diagnosis.data
            existing_prescription.treatment_advice = form.treatment_advice.data
            prescription = existing_prescription
            # Clear old medicines to replace with updated list
            Medicine.query.filter_by(prescription_id=prescription.id).delete()
        else:
            # Create new prescription
            prescription = Prescription(
                appointment_id=appointment.id,
                patient_id=patient.id,
                doctor_id=doctor.id,
                diagnosis=form.diagnosis.data,
                treatment_advice=form.treatment_advice.data
            )
            db.session.add(prescription)
            db.session.flush()

        # Dynamic Medicines submitted via form
        med_names = request.form.getlist('med_name[]')
        med_dosages = request.form.getlist('med_dosage[]')
        med_durations = request.form.getlist('med_duration[]')
        med_frequencies = request.form.getlist('med_frequency[]')
        med_instructions = request.form.getlist('med_instructions[]')

        medicines_list = []
        for i in range(len(med_names)):
            if med_names[i].strip():
                med = Medicine(
                    prescription_id=prescription.id,
                    name=med_names[i].strip(),
                    dosage=med_dosages[i].strip() if i < len(med_dosages) and med_dosages[i].strip() else '1 tablet',
                    duration=med_durations[i].strip() if i < len(med_durations) and med_durations[i].strip() else '5 days',
                    frequency=med_frequencies[i].strip() if i < len(med_frequencies) and med_frequencies[i].strip() else '1-0-1',
                    instructions=med_instructions[i].strip() if i < len(med_instructions) and med_instructions[i].strip() else 'After meals'
                )
                db.session.add(med)
                medicines_list.append(med)

        # Generate / Re-generate PDF Prescription
        reports_folder = current_app.config['REPORTS_FOLDER']
        pdf_filename = generate_prescription_pdf(
            prescription=prescription,
            doctor_user=current_user,
            doctor_profile=doctor,
            patient_user=patient.user,
            medicines=medicines_list,
            output_folder=reports_folder
        )
        prescription.pdf_path = pdf_filename
        appointment.status = 'Completed'
        db.session.commit()

        if existing_prescription:
            flash('Prescription updated and PDF regenerated successfully!', 'success')
        else:
            flash('Prescription created and PDF generated successfully!', 'success')
        return redirect(url_for('doctor.dashboard'))

    return render_template(
        'doctor/write_prescription.html',
        form=form,
        appointment=appointment,
        patient=patient,
        prescription=existing_prescription,
        existing_medicines=existing_prescription.medicines if existing_prescription else []
    )
