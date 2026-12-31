import os
import uuid
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_from_directory, current_app
from flask_login import login_required, current_user
from models import db, Appointment, Payment, Patient
from utils.pdf_generator import generate_payment_receipt_pdf
from utils.notifications import create_notification

payment_bp = Blueprint('payment', __name__, url_prefix='/payment')

@payment_bp.route('/checkout/<int:appointment_id>', methods=['GET', 'POST'])
@login_required
def checkout(appointment_id):
    appointment = Appointment.query.get_or_404(appointment_id)
    patient = current_user.patient_profile

    if request.method == 'POST':
        payment_method = request.form.get('payment_method', 'UPI')
        amount = appointment.doctor.consultation_fee
        txn_id = f"TXN-SC-{uuid.uuid4().hex[:10].upper()}"

        payment = Payment(
            appointment_id=appointment.id,
            patient_id=patient.id,
            amount=amount,
            payment_method=payment_method,
            transaction_id=txn_id,
            status='Completed'
        )
        db.session.add(payment)
        db.session.flush()

        # Update appointment status to Approved
        appointment.status = 'Approved'

        # Generate Payment Receipt PDF
        reports_folder = current_app.config['REPORTS_FOLDER']
        receipt_filename = generate_payment_receipt_pdf(payment, current_user, reports_folder)
        payment.receipt_pdf = receipt_filename

        db.session.commit()

        # Notification
        create_notification(
            user_id=current_user.id,
            title='Payment Successful',
            message=f"Payment of ₹{amount:.2f} via {payment_method} confirmed. Transaction ID: {txn_id}",
            notif_type='Payment',
            send_email=True,
            recipient_email=current_user.email
        )

        flash('Payment completed successfully! Your appointment is confirmed.', 'success')
        return redirect(url_for('appointment.ticket', appointment_id=appointment.id))

    return render_template('payment/checkout.html', appointment=appointment)
