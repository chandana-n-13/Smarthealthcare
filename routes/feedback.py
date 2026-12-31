from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_required, current_user
from models import db, Feedback, Doctor, Patient, Appointment
from forms import FeedbackForm

feedback_bp = Blueprint('feedback', __name__, url_prefix='/feedback')

@feedback_bp.route('/rate', methods=['GET', 'POST'])
@feedback_bp.route('/rate/<int:doctor_id>', methods=['GET', 'POST'])
@feedback_bp.route('/doctor/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
def give_feedback(doctor_id=None):
    if current_user.role != 'Patient':
        flash('Only registered patients can submit doctor ratings and reviews.', 'warning')
        return redirect(url_for('feedback.list_feedback'))

    patient = current_user.patient_profile
    if not patient:
        flash('Please complete your patient profile before submitting reviews.', 'warning')
        return redirect(url_for('patient.profile'))

    all_doctors = Doctor.query.filter_by(status='Approved').all()
    
    selected_doctor = None
    if doctor_id:
        selected_doctor = Doctor.query.get(doctor_id)
    elif request.args.get('doctor_id'):
        selected_doctor = Doctor.query.get(request.args.get('doctor_id', type=int))

    form = FeedbackForm()

    if request.method == 'POST':
        submitted_doc_id = request.form.get('doctor_id') or (selected_doctor.id if selected_doctor else None)
        rating_val = request.form.get('rating', type=int) or form.rating.data
        review_val = request.form.get('review') or form.review.data
        complaint_val = request.form.get('complaint') or form.complaint.data

        if not submitted_doc_id:
            flash('Please select a doctor to review.', 'danger')
            return render_template('feedback/give.html', form=form, doctor=selected_doctor, doctors=all_doctors)

        target_doctor = Doctor.query.get(submitted_doc_id)
        if not target_doctor:
            flash('Selected doctor not found.', 'danger')
            return render_template('feedback/give.html', form=form, doctor=selected_doctor, doctors=all_doctors)

        fb = Feedback(
            patient_id=patient.id,
            doctor_id=target_doctor.id,
            rating=rating_val or 5,
            review=review_val,
            complaint=complaint_val
        )
        db.session.add(fb)

        # Recalculate doctor average rating
        all_doc_feedbacks = Feedback.query.filter_by(doctor_id=target_doctor.id).all()
        all_ratings = [f.rating for f in all_doc_feedbacks] + [rating_val or 5]
        target_doctor.rating = round(sum(all_ratings) / len(all_ratings), 1)

        db.session.commit()
        flash(f'Thank you! Your rating and review for Dr. {target_doctor.user.name} has been published.', 'success')
        return redirect(url_for('feedback.list_feedback'))

    return render_template('feedback/give.html', form=form, doctor=selected_doctor, doctors=all_doctors)


@feedback_bp.route('/list')
def list_feedback():
    feedbacks = Feedback.query.order_by(Feedback.created_at.desc()).all()
    approved_doctors = Doctor.query.filter_by(status='Approved').all()
    return render_template('feedback/list.html', feedbacks=feedbacks, doctors=approved_doctors)
