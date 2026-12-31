import os
import json
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from models import db, AIPrediction, Patient, Doctor, PersonalizedHealthTip, Appointment, Prescription, MedicalRecord, Report, LabReportAnalysis
from forms import AIDiseasePredictionForm
from utils.ai_engine import AIEngine

ai_bp = Blueprint('ai', __name__, url_prefix='/ai')
ai_engine = AIEngine()

@ai_bp.route('/prediction', methods=['GET', 'POST'])
@login_required
def prediction():
    form = AIDiseasePredictionForm()
    prediction_result = None

    if form.validate_on_submit():
        pred_type = request.form.get('prediction_type', 'Diabetes Risk')
        age = form.age.data
        gender = form.gender.data
        glucose = form.glucose.data
        bp = form.blood_pressure.data
        bmi = form.bmi.data
        cholesterol = form.cholesterol.data
        max_hr = form.heart_rate.data

        if pred_type == 'Diabetes Risk':
            result, confidence, rec = ai_engine.predict_diabetes(age, glucose, bp, bmi)
        elif pred_type == 'Cardiovascular Risk':
            result, confidence, rec = ai_engine.predict_heart_disease(age, gender, bp, cholesterol, max_hr)
        else:
            result, confidence, rec = ai_engine.predict_health_risk_score(age, bp, bmi, glucose, cholesterol)

        # Save prediction if user is patient
        if current_user.role == 'Patient' and current_user.patient_profile:
            ai_rec = AIPrediction(
                patient_id=current_user.patient_profile.id,
                prediction_type=pred_type,
                input_data=json.dumps({
                    'age': age, 'glucose': glucose, 'bp': bp, 'bmi': bmi, 'cholesterol': cholesterol
                }),
                result=result,
                confidence_score=confidence,
                recommendation=rec
            )
            db.session.add(ai_rec)
            db.session.commit()

        prediction_result = {
            'type': pred_type,
            'result': result,
            'confidence': confidence,
            'recommendation': rec
        }

    past_predictions = []
    if current_user.role == 'Patient' and current_user.patient_profile:
        past_predictions = AIPrediction.query.filter_by(patient_id=current_user.patient_profile.id).order_by(AIPrediction.created_at.desc()).all()

    return render_template('ai/prediction.html', form=form, result=prediction_result, past_predictions=past_predictions)


@ai_bp.route('/symptom-checker', methods=['POST'])
def symptom_checker():
    data = request.get_json() or {}
    symptoms = data.get('symptoms', [])
    if not symptoms:
        return jsonify({'status': 'error', 'message': 'No symptoms selected.'}), 400
        
    results = ai_engine.check_symptoms(symptoms)
    return jsonify({'status': 'success', 'results': results})


@ai_bp.route('/health-tips', methods=['GET'])
@login_required
def health_tips():
    patient = current_user.patient_profile if hasattr(current_user, 'patient_profile') else None
    goal = request.args.get('goal', 'General Wellness')

    saved_tips = []
    past_preds = []
    if patient:
        saved_tips = PersonalizedHealthTip.query.filter_by(patient_id=patient.id).order_by(PersonalizedHealthTip.created_at.desc()).all()
        past_preds = AIPrediction.query.filter_by(patient_id=patient.id).all()

    # Generate real-time daily tips
    generated_tips = ai_engine.generate_personalized_health_tips(patient, goal_category=goal, past_predictions=past_preds)

    # Process json actionable steps for display
    for tip in saved_tips:
        if isinstance(tip.actionable_steps, str):
            try:
                tip.steps_list = json.loads(tip.actionable_steps)
            except Exception:
                tip.steps_list = [tip.actionable_steps]
        else:
            tip.steps_list = tip.actionable_steps or []

    return render_template('ai/health_tips.html', patient=patient, goal=goal, generated_tips=generated_tips, saved_tips=saved_tips)


@ai_bp.route('/health-tips/generate', methods=['POST'])
@login_required
def generate_health_tip():
    if current_user.role != 'Patient' or not current_user.patient_profile:
        flash('Only registered patients can generate personalized health tips.', 'warning')
        return redirect(url_for('ai.health_tips'))

    patient = current_user.patient_profile
    goal = request.form.get('goal_category', 'General Wellness')
    past_preds = AIPrediction.query.filter_by(patient_id=patient.id).all()

    tips = ai_engine.generate_personalized_health_tips(patient, goal_category=goal, past_predictions=past_preds)
    if tips:
        chosen_tip = tips[0]
        new_tip = PersonalizedHealthTip(
            patient_id=patient.id,
            goal_category=chosen_tip.get('goal_category', goal),
            title=chosen_tip['title'],
            content=chosen_tip['content'],
            actionable_steps=json.dumps(chosen_tip.get('actionable_steps', [])),
            difficulty=chosen_tip.get('difficulty', 'Easy')
        )
        db.session.add(new_tip)
        db.session.commit()
        flash(f'New AI Health Tip "{new_tip.title}" saved to your profile!', 'success')

    return redirect(url_for('ai.health_tips', goal=goal))


@ai_bp.route('/health-tips/bookmark/<int:tip_id>', methods=['POST'])
@login_required
def bookmark_tip(tip_id):
    tip = PersonalizedHealthTip.query.get_or_404(tip_id)
    if current_user.patient_profile and tip.patient_id == current_user.patient_profile.id:
        tip.is_bookmarked = not tip.is_bookmarked
        db.session.commit()
        status_msg = "bookmarked" if tip.is_bookmarked else "unbookmarked"
        flash(f'Health tip updated ({status_msg}).', 'info')
    return redirect(url_for('ai.health_tips'))


@ai_bp.route('/health-tips/delete/<int:tip_id>', methods=['POST'])
@login_required
def delete_tip(tip_id):
    tip = PersonalizedHealthTip.query.get_or_404(tip_id)
    if current_user.patient_profile and tip.patient_id == current_user.patient_profile.id:
        db.session.delete(tip)
        db.session.commit()
        flash('Health tip removed.', 'success')
    return redirect(url_for('ai.health_tips'))


@ai_bp.route('/clinical-timeline', methods=['GET'])
@login_required
def clinical_timeline():
    # If doctor is viewing a specific patient
    patient_id_arg = request.args.get('patient_id', type=int)
    patient = None

    if current_user.role == 'Doctor' and patient_id_arg:
        patient = Patient.query.get_or_404(patient_id_arg)
    elif hasattr(current_user, 'patient_profile') and current_user.patient_profile:
        patient = current_user.patient_profile
    elif current_user.role == 'Admin' and patient_id_arg:
        patient = Patient.query.get_or_404(patient_id_arg)
    else:
        # Fallback to first patient if viewing as admin/doctor without specific patient_id
        patient = Patient.query.first()

    events = []

    if patient:
        # 1. Appointments
        appointments = Appointment.query.filter_by(patient_id=patient.id).all()
        for appt in appointments:
            doc_name = appt.doctor.user.name if appt.doctor and appt.doctor.user else "Physician"
            dept_name = appt.department.name if appt.department else "General"
            events.append({
                'id': f"appt_{appt.id}",
                'type': 'Appointment',
                'title': f"Consultation with Dr. {doc_name}",
                'subtitle': f"Department: {dept_name}",
                'date': appt.created_at or appt.appointment_date,
                'date_str': appt.appointment_date.strftime('%b %d, %Y') if appt.appointment_date else 'N/A',
                'status': appt.status,
                'description': f"Reason: {appt.reason or 'Routine Checkup'} | Time Slot: {appt.time_slot}",
                'icon': 'fa-stethoscope',
                'badge_class': 'bg-primary'
            })

        # 2. Prescriptions
        prescriptions = Prescription.query.filter_by(patient_id=patient.id).all()
        for rx in prescriptions:
            doc_name = rx.doctor.user.name if rx.doctor and rx.doctor.user else "Physician"
            med_list = [f"{m.name} ({m.dosage})" for m in rx.medicines]
            meds_str = ", ".join(med_list) if med_list else "Medication prescribed"
            events.append({
                'id': f"rx_{rx.id}",
                'type': 'Prescription',
                'title': f"Rx Prescribed by Dr. {doc_name}",
                'subtitle': f"Diagnosis: {rx.diagnosis}",
                'date': rx.created_at,
                'date_str': rx.created_at.strftime('%b %d, %Y'),
                'status': 'Active',
                'description': f"Medicines: {meds_str} | Advice: {rx.treatment_advice or 'Follow dosage rules'}",
                'pdf_path': rx.pdf_path,
                'icon': 'fa-prescription-bottle-alt',
                'badge_class': 'bg-success'
            })

        # 3. Medical Records & Lab Reports
        records = MedicalRecord.query.filter_by(patient_id=patient.id).all()
        for rec in records:
            events.append({
                'id': f"rec_{rec.id}",
                'type': 'Lab Report',
                'title': f"Medical Record: {rec.title}",
                'subtitle': f"Category: {rec.record_type}",
                'date': rec.uploaded_at,
                'date_str': rec.uploaded_at.strftime('%b %d, %Y'),
                'status': 'Uploaded',
                'description': rec.notes or 'Diagnostic lab file uploaded to EHR.',
                'file_path': rec.file_path,
                'icon': 'fa-file-medical-alt',
                'badge_class': 'bg-info'
            })

        # 4. AI Risk Predictions
        ai_preds = AIPrediction.query.filter_by(patient_id=patient.id).all()
        for pred in ai_preds:
            events.append({
                'id': f"pred_{pred.id}",
                'type': 'AI Prediction',
                'title': f"AI Benchmark: {pred.prediction_type}",
                'subtitle': f"Result: {pred.result} (Confidence: {pred.confidence_score}%)",
                'date': pred.created_at,
                'date_str': pred.created_at.strftime('%b %d, %Y'),
                'status': pred.result,
                'description': pred.recommendation or 'AI risk analysis completed.',
                'icon': 'fa-brain',
                'badge_class': 'bg-warning text-dark'
            })

        # Sort all events chronologically (newest first)
        events.sort(key=lambda x: str(x.get('date', '')), reverse=True)

    # Run AI Longitudinal Timeline Analysis
    ai_timeline_summary = ai_engine.generate_clinical_timeline_analysis(events, patient)

    return render_template('ai/clinical_timeline.html', patient=patient, events=events, ai_summary=ai_timeline_summary)


# Panel field definitions — used in template for form rendering
LAB_PANELS = {
    'CBC': ['Hemoglobin', 'WBC', 'Platelets', 'Hematocrit'],
    'Lipid Profile': ['Total Cholesterol', 'HDL Cholesterol', 'LDL Cholesterol', 'Triglycerides'],
    'Diabetes': ['Fasting Glucose', 'Postprandial Glucose', 'HbA1c'],
    'KFT': ['Serum Creatinine', 'Blood Urea Nitrogen', 'eGFR'],
    'LFT': ['ALT (SGPT)', 'AST (SGOT)', 'Total Bilirubin'],
}

PANEL_UNITS = {
    'Hemoglobin': 'g/dL', 'WBC': '×10³/µL', 'Platelets': '×10³/µL', 'Hematocrit': '%',
    'Total Cholesterol': 'mg/dL', 'HDL Cholesterol': 'mg/dL', 'LDL Cholesterol': 'mg/dL', 'Triglycerides': 'mg/dL',
    'Fasting Glucose': 'mg/dL', 'Postprandial Glucose': 'mg/dL', 'HbA1c': '%',
    'Serum Creatinine': 'mg/dL', 'Blood Urea Nitrogen': 'mg/dL', 'eGFR': 'mL/min/1.73m²',
    'ALT (SGPT)': 'U/L', 'AST (SGOT)': 'U/L', 'Total Bilirubin': 'mg/dL',
}


@ai_bp.route('/lab-analyzer', methods=['GET'])
@login_required
def lab_analyzer():
    patient = current_user.patient_profile if hasattr(current_user, 'patient_profile') else None
    panel = request.args.get('panel', 'Lipid Profile')
    fields = LAB_PANELS.get(panel, [])

    saved_analyses = []
    if patient:
        saved_analyses = LabReportAnalysis.query.filter_by(patient_id=patient.id).order_by(LabReportAnalysis.created_at.desc()).limit(10).all()
        for analysis in saved_analyses:
            try:
                analysis.analysis_data = json.loads(analysis.analysis_json or '{}')
            except Exception:
                analysis.analysis_data = {}

    return render_template('ai/lab_analyzer.html',
        patient=patient, panel=panel, fields=fields,
        panel_units=PANEL_UNITS, lab_panels=LAB_PANELS,
        saved_analyses=saved_analyses, analysis_result=None)


@ai_bp.route('/lab-analyzer/analyze', methods=['POST'])
@login_required
def analyze_lab_report():
    if current_user.role not in ('Patient', 'Doctor', 'Admin'):
        flash('Access denied.', 'danger')
        return redirect(url_for('ai.lab_analyzer'))

    panel = request.form.get('panel_type', 'Lipid Profile')
    fields = LAB_PANELS.get(panel, [])
    patient = current_user.patient_profile if hasattr(current_user, 'patient_profile') else None

    # Collect entered lab values
    lab_values = {}
    for field in fields:
        field_key = field.replace(' ', '_').replace('(', '').replace(')', '').replace('/', '_')
        val = request.form.get(f'lab_{field_key}', '').strip()
        if val:
            lab_values[field] = val

    if not lab_values:
        flash('Please enter at least one lab value to analyze.', 'warning')
        return redirect(url_for('ai.lab_analyzer', panel=panel))

    # Run AI analysis
    analysis_result = ai_engine.analyze_lab_report(panel, lab_values, patient)

    # Save to database if patient
    if patient:
        lab_rec = LabReportAnalysis(
            patient_id=patient.id,
            panel_type=panel,
            input_data=json.dumps(lab_values),
            summary_status=analysis_result['summary_status'],
            abnormal_count=analysis_result['abnormal_count'],
            analysis_json=json.dumps(analysis_result)
        )
        db.session.add(lab_rec)
        db.session.commit()
        flash(f'Lab analysis for {panel} saved to your medical profile.', 'success')

    # Reload saved analyses
    saved_analyses = []
    if patient:
        saved_analyses = LabReportAnalysis.query.filter_by(patient_id=patient.id).order_by(LabReportAnalysis.created_at.desc()).limit(10).all()
        for a in saved_analyses:
            try:
                a.analysis_data = json.loads(a.analysis_json or '{}')
            except Exception:
                a.analysis_data = {}

    return render_template('ai/lab_analyzer.html',
        patient=patient, panel=panel, fields=fields,
        panel_units=PANEL_UNITS, lab_panels=LAB_PANELS,
        saved_analyses=saved_analyses, analysis_result=analysis_result)


@ai_bp.route('/lab-analyzer/delete/<int:analysis_id>', methods=['POST'])
@login_required
def delete_lab_analysis(analysis_id):
    rec = LabReportAnalysis.query.get_or_404(analysis_id)
    if current_user.patient_profile and rec.patient_id == current_user.patient_profile.id:
        db.session.delete(rec)
        db.session.commit()
        flash('Lab analysis report removed.', 'success')
    return redirect(url_for('ai.lab_analyzer'))


@ai_bp.route('/lab-analyzer/upload-pdf', methods=['POST'])
@login_required
def upload_pdf_lab_report():
    if 'pdf_file' not in request.files:
        flash('No file was uploaded.', 'warning')
        return redirect(url_for('ai.lab_analyzer'))

    file = request.files['pdf_file']
    if not file or file.filename == '':
        flash('Please select a PDF report to upload.', 'warning')
        return redirect(url_for('ai.lab_analyzer'))

    if not file.filename.lower().endswith('.pdf'):
        flash('Invalid file format. Please upload a PDF file (.pdf).', 'danger')
        return redirect(url_for('ai.lab_analyzer'))

    patient = current_user.patient_profile if hasattr(current_user, 'patient_profile') else None

    # Process PDF with AI Engine
    document_analysis = ai_engine.analyze_pdf_medical_document(file, patient=patient)

    # Save uploaded PDF to disk if user is logged in
    filename = secure_filename(f"pdf_report_{current_user.id}_{file.filename}")
    upload_dir = current_app.config.get('UPLOAD_FOLDER', 'uploads')
    os.makedirs(upload_dir, exist_ok=True)
    file.seek(0)
    file.save(os.path.join(upload_dir, filename))

    # Save Medical Record entry for patient
    if patient:
        record_title = f"AI PDF Report: {file.filename}"
        record_type = "Lab Report" if document_analysis.get('is_lab_panel') else "General"
        notes = f"AI PDF Analysis ({document_analysis.get('summary_status', 'Analyzed')}): {document_analysis.get('risk_level', 'Analyzed')}"
        rec = MedicalRecord(
            patient_id=patient.id,
            title=record_title,
            record_type=record_type,
            file_path=filename,
            notes=notes
        )
        db.session.add(rec)
        db.session.commit()

        if document_analysis.get('is_lab_panel'):
            lab_rec = LabReportAnalysis(
                patient_id=patient.id,
                record_id=rec.id,
                panel_type=document_analysis.get('panel_type', 'CBC'),
                input_data=json.dumps(document_analysis.get('lab_values', {})),
                summary_status=document_analysis.get('summary_status', 'Analyzed'),
                abnormal_count=document_analysis.get('abnormal_count', 0),
                analysis_json=json.dumps(document_analysis)
            )
            db.session.add(lab_rec)
            db.session.commit()

        flash(f'PDF report "{file.filename}" uploaded and analyzed by AI successfully!', 'success')

    panel = document_analysis.get('panel_type', 'Lipid Profile') if document_analysis.get('is_lab_panel') else request.args.get('panel', 'Lipid Profile')
    fields = LAB_PANELS.get(panel, [])
    extracted_values = document_analysis.get('lab_values', {})

    saved_analyses = []
    if patient:
        saved_analyses = LabReportAnalysis.query.filter_by(patient_id=patient.id).order_by(LabReportAnalysis.created_at.desc()).limit(10).all()
        for a in saved_analyses:
            try:
                a.analysis_data = json.loads(a.analysis_json or '{}')
            except Exception:
                a.analysis_data = {}

    return render_template('ai/lab_analyzer.html',
        patient=patient, panel=panel, fields=fields,
        panel_units=PANEL_UNITS, lab_panels=LAB_PANELS,
        saved_analyses=saved_analyses, analysis_result=document_analysis,
        extracted_values=extracted_values, uploaded_filename=file.filename)

