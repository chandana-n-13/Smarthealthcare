import os
import json
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_from_directory, current_app
from flask_login import login_required, current_user
from utils.decorators import patient_required
from models import db, Patient, Appointment, MedicalRecord, Prescription, Report, User, LabReportAnalysis
from forms import PatientProfileForm, MedicalRecordForm
from utils.ai_engine import AIEngine
from werkzeug.utils import secure_filename

patient_bp = Blueprint('patient', __name__, url_prefix='/patient')
ai_engine = AIEngine()

@patient_bp.route('/dashboard')
@login_required
@patient_required
def dashboard():
    patient = current_user.patient_profile
    if not patient:
        flash('Patient profile record missing.', 'danger')
        return redirect(url_for('main.index'))
        
    upcoming_appointments = Appointment.query.filter_by(patient_id=patient.id).order_by(Appointment.appointment_date.desc()).limit(5).all()
    recent_records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.uploaded_at.desc()).limit(4).all()
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.created_at.desc()).limit(4).all()

    return render_template(
        'patient/dashboard.html',
        patient=patient,
        upcoming_appointments=upcoming_appointments,
        recent_records=recent_records,
        prescriptions=prescriptions
    )

@patient_bp.route('/profile', methods=['GET', 'POST'])
@login_required
@patient_required
def profile():
    patient = current_user.patient_profile
    form = PatientProfileForm(obj=patient)

    if request.method == 'GET':
        form.name.data = current_user.name

    if form.validate_on_submit():
        current_user.name = form.name.data
        patient.dob = form.dob.data
        patient.gender = form.gender.data
        patient.blood_group = form.blood_group.data
        patient.emergency_contact = form.emergency_contact.data
        patient.address = form.address.data
        patient.allergies = form.allergies.data
        patient.medical_history = form.medical_history.data
        patient.family_history = form.family_history.data

        if form.profile_image.data:
            file = form.profile_image.data
            filename = secure_filename(f"user_{current_user.id}_{file.filename}")
            filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
            os.makedirs(current_app.config['UPLOAD_FOLDER'], exist_ok=True)
            file.save(filepath)
            current_user.profile_image = filename

        db.session.commit()
        flash('Profile and medical details updated successfully.', 'success')
        return redirect(url_for('patient.dashboard'))

    return render_template('patient/profile.html', form=form, patient=patient)

@patient_bp.route('/ehr', methods=['GET', 'POST'])
@login_required
@patient_required
def ehr():
    patient = current_user.patient_profile
    form = MedicalRecordForm()

    if form.validate_on_submit():
        filename = None
        ai_summary_note = ""
        document_analysis = None

        if form.file.data:
            file = form.file.data
            filename = secure_filename(f"rec_{patient.id}_{file.filename}")
            upload_dir = current_app.config['UPLOAD_FOLDER']
            os.makedirs(upload_dir, exist_ok=True)
            saved_path = os.path.join(upload_dir, filename)
            file.save(saved_path)

            # If PDF, run AI Engine analysis
            if file.filename.lower().endswith('.pdf'):
                try:
                    file.seek(0)
                    document_analysis = ai_engine.analyze_pdf_medical_document(file, patient=patient)
                    ai_summary_note = f"[AI PDF Analysis ({document_analysis.get('summary_status', 'Analyzed')})]: {document_analysis.get('risk_level', 'Analyzed')}"
                except Exception as ex:
                    print(f"Error during EHR PDF AI analysis: {ex}")

        notes_combined = (form.notes.data or '').strip()
        if ai_summary_note:
            notes_combined = f"{notes_combined}\n{ai_summary_note}".strip()

        record = MedicalRecord(
            patient_id=patient.id,
            title=form.title.data,
            record_type=form.record_type.data,
            file_path=filename,
            notes=notes_combined or 'Uploaded to EHR.'
        )
        db.session.add(record)
        db.session.commit()

        if document_analysis and document_analysis.get('is_lab_panel'):
            lab_rec = LabReportAnalysis(
                patient_id=patient.id,
                record_id=record.id,
                panel_type=document_analysis.get('panel_type', 'CBC'),
                input_data=json.dumps(document_analysis.get('lab_values', {})),
                summary_status=document_analysis.get('summary_status', 'Analyzed'),
                abnormal_count=document_analysis.get('abnormal_count', 0),
                analysis_json=json.dumps(document_analysis)
            )
            db.session.add(lab_rec)
            db.session.commit()

        if document_analysis:
            flash(f'Medical record "{form.title.data}" uploaded & analyzed by AI successfully!', 'success')
        else:
            flash('Medical record uploaded successfully to your Electronic Health Record (EHR).', 'success')
        return redirect(url_for('patient.ehr'))

    records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.uploaded_at.desc()).all()
    prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.created_at.desc()).all()
    return render_template('patient/ehr.html', form=form, records=records, prescriptions=prescriptions)


@patient_bp.route('/ehr/analyze/<int:record_id>', methods=['GET'])
@login_required
@patient_required
def analyze_existing_record(record_id):
    patient = current_user.patient_profile
    record = MedicalRecord.query.get_or_404(record_id)
    if record.patient_id != patient.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('patient.ehr'))

    if not record.file_path or not record.file_path.lower().endswith('.pdf'):
        flash('AI document analysis requires a PDF file attachment.', 'warning')
        return redirect(url_for('patient.ehr'))

    uploads_dir = current_app.config['UPLOAD_FOLDER']
    full_path = os.path.join(uploads_dir, record.file_path)

    if not os.path.exists(full_path):
        flash('File not found on server.', 'danger')
        return redirect(url_for('patient.ehr'))

    try:
        with open(full_path, 'rb') as f:
            analysis = ai_engine.analyze_pdf_medical_document(f, patient=patient)
    except Exception as e:
        flash(f'Failed to analyze PDF file: {str(e)}', 'danger')
        return redirect(url_for('patient.ehr'))

    panel = analysis.get('panel_type', 'Lipid Profile') if analysis.get('is_lab_panel') else 'Lipid Profile'
    from routes.ai_route import LAB_PANELS, PANEL_UNITS
    fields = LAB_PANELS.get(panel, [])

    saved_analyses = LabReportAnalysis.query.filter_by(patient_id=patient.id).order_by(LabReportAnalysis.created_at.desc()).limit(10).all()
    for a in saved_analyses:
        try:
            a.analysis_data = json.loads(a.analysis_json or '{}')
        except Exception:
            a.analysis_data = {}

    return render_template('ai/lab_analyzer.html',
        patient=patient, panel=panel, fields=fields,
        panel_units=PANEL_UNITS, lab_panels=LAB_PANELS,
        saved_analyses=saved_analyses, analysis_result=analysis,
        uploaded_filename=record.title)


@patient_bp.route('/prescriptions')
@login_required
@patient_required
def prescriptions():
    patient = current_user.patient_profile
    if not patient:
        flash('Patient profile record missing.', 'danger')
        return redirect(url_for('main.index'))
    
    patient_prescriptions = Prescription.query.filter_by(patient_id=patient.id).order_by(Prescription.created_at.desc()).all()
    
    # Check if any PDF needs auto-generation or regeneration
    reports_folder = current_app.config['REPORTS_FOLDER']
    from utils.pdf_generator import generate_prescription_pdf
    for rx in patient_prescriptions:
        if rx.pdf_path:
            full_pdf_path = os.path.join(reports_folder, rx.pdf_path)
            if not os.path.exists(full_pdf_path):
                try:
                    generate_prescription_pdf(
                        prescription=rx,
                        doctor_user=rx.doctor.user,
                        doctor_profile=rx.doctor,
                        patient_user=current_user,
                        medicines=rx.medicines,
                        output_folder=reports_folder
                    )
                except Exception as e:
                    print(f"Error regenerating PDF: {e}")
        else:
            try:
                pdf_name = generate_prescription_pdf(
                    prescription=rx,
                    doctor_user=rx.doctor.user,
                    doctor_profile=rx.doctor,
                    patient_user=current_user,
                    medicines=rx.medicines,
                    output_folder=reports_folder
                )
                rx.pdf_path = pdf_name
                db.session.commit()
            except Exception as e:
                print(f"Error generating missing PDF: {e}")

    return render_template('patient/prescriptions.html', prescriptions=patient_prescriptions, patient=patient)


@patient_bp.route('/prescription/<int:prescription_id>')
@login_required
def view_prescription(prescription_id):
    rx = Prescription.query.get_or_404(prescription_id)
    # Check authorization (patient owner, doctor who wrote it, or admin)
    if current_user.role == 'Patient':
        if not current_user.patient_profile or rx.patient_id != current_user.patient_profile.id:
            flash('Access denied to this prescription.', 'danger')
            return redirect(url_for('patient.prescriptions'))
    elif current_user.role == 'Doctor':
        if not current_user.doctor_profile or rx.doctor_id != current_user.doctor_profile.id:
            flash('Access denied to this prescription.', 'danger')
            return redirect(url_for('doctor.dashboard'))
    elif current_user.role != 'Admin':
        flash('Access denied.', 'danger')
        return redirect(url_for('main.index'))

    # Ensure PDF exists on disk
    reports_folder = current_app.config['REPORTS_FOLDER']
    from utils.pdf_generator import generate_prescription_pdf
    if not rx.pdf_path or not os.path.exists(os.path.join(reports_folder, rx.pdf_path)):
        try:
            pdf_name = generate_prescription_pdf(
                prescription=rx,
                doctor_user=rx.doctor.user,
                doctor_profile=rx.doctor,
                patient_user=rx.patient.user,
                medicines=rx.medicines,
                output_folder=reports_folder
            )
            rx.pdf_path = pdf_name
            db.session.commit()
        except Exception as e:
            print(f"Error generating PDF on view: {e}")

    return render_template('patient/prescription_detail.html', prescription=rx)


@patient_bp.route('/download-file/<path:filename>')
@login_required
def download_file(filename):
    uploads_dir = current_app.config['UPLOAD_FOLDER']
    reports_dir = current_app.config['REPORTS_FOLDER']

    clean_name = os.path.basename(filename)

    if os.path.exists(os.path.join(uploads_dir, clean_name)):
        return send_from_directory(uploads_dir, clean_name)
    elif os.path.exists(os.path.join(reports_dir, clean_name)):
        return send_from_directory(reports_dir, clean_name)
    elif os.path.exists(os.path.join(uploads_dir, filename)):
        return send_from_directory(uploads_dir, filename)
    elif os.path.exists(os.path.join(reports_dir, filename)):
        return send_from_directory(reports_dir, filename)
    else:
        flash('Requested file not found on server.', 'danger')
        return redirect(request.referrer or url_for('patient.ehr'))


