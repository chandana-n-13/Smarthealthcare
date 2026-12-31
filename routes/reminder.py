from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from flask_wtf.csrf import CSRFError
from models import db, Reminder, Appointment, Prescription
from forms import ReminderForm
from datetime import date, datetime, timedelta

try:
    from flask_wtf.csrf import exempt as csrf_exempt
except ImportError:
    # If CSRFProtect is not initialized, create a no-op decorator
    def csrf_exempt(f): return f

reminder_bp = Blueprint('reminder', __name__, url_prefix='/reminders')


# ─────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────

TYPE_ICONS = {
    'Medication':  ('fa-pills',          'text-danger'),
    'Appointment': ('fa-calendar-check', 'text-primary'),
    'Follow-up':   ('fa-rotate-right',   'text-warning'),
    'Hydration':   ('fa-droplet',        'text-info'),
    'Exercise':    ('fa-person-running', 'text-success'),
    'Custom':      ('fa-bell',           'text-secondary'),
}

def _type_meta(reminder_type):
    return TYPE_ICONS.get(reminder_type, ('fa-bell', 'text-secondary'))


def _auto_create_appointment_reminders(user_id):
    """Auto-generate reminder records for upcoming appointments (24 h & 1 h before)."""
    from models import Patient
    patient = current_user.patient_profile
    if not patient:
        return
    upcoming = Appointment.query.filter(
        Appointment.patient_id == patient.id,
        Appointment.appointment_date >= date.today(),
        Appointment.status.in_(['Scheduled', 'Approved'])
    ).all()
    for appt in upcoming:
        # Only create if no reminder exists for this appointment
        exists = Reminder.query.filter_by(
            user_id=user_id,
            appointment_id=appt.id,
            reminder_type='Appointment'
        ).first()
        if not exists:
            title = f"Appointment with Dr. {appt.doctor.user.name}"
            # 1-day-before reminder at 09:00
            reminder_date = appt.appointment_date - timedelta(days=1)
            if reminder_date >= date.today():
                r = Reminder(
                    user_id=user_id,
                    title=title,
                    message=f"Your appointment is tomorrow at {appt.time_slot}. Department: {appt.department.name if appt.department else 'N/A'}.",
                    reminder_type='Appointment',
                    reminder_date=reminder_date,
                    reminder_time='09:00',
                    repeat='None',
                    appointment_id=appt.id,
                    status='Active'
                )
                db.session.add(r)
    db.session.commit()


# ─────────────────────────────────────────
# Routes
# ─────────────────────────────────────────

@reminder_bp.route('/')
@login_required
def list_reminders():
    filter_type   = request.args.get('type', 'All')
    filter_status = request.args.get('status', 'All')

    query = Reminder.query.filter_by(user_id=current_user.id)
    if filter_type != 'All':
        query = query.filter_by(reminder_type=filter_type)
    if filter_status != 'All':
        query = query.filter_by(status=filter_status)

    reminders = query.order_by(Reminder.reminder_date.asc(), Reminder.reminder_time.asc()).all()

    # Stats
    total       = Reminder.query.filter_by(user_id=current_user.id).count()
    active      = Reminder.query.filter_by(user_id=current_user.id, status='Active').count()
    today_count = Reminder.query.filter_by(user_id=current_user.id, reminder_date=date.today(), status='Active').count()
    overdue     = Reminder.query.filter(
        Reminder.user_id == current_user.id,
        Reminder.status == 'Active',
        Reminder.reminder_date < date.today()
    ).count()

    stats = dict(total=total, active=active, today=today_count, overdue=overdue)

    # Enrich reminders with icon meta
    enriched = [
        {
            'obj': r,
            'icon': _type_meta(r.reminder_type)[0],
            'color': _type_meta(r.reminder_type)[1],
            'is_overdue': r.reminder_date < date.today() and r.status == 'Active',
            'is_today': r.reminder_date == date.today()
        }
        for r in reminders
    ]

    return render_template(
        'reminders/list.html',
        enriched=enriched,
        stats=stats,
        filter_type=filter_type,
        filter_status=filter_status,
        today=date.today()
    )


@reminder_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create():
    form = ReminderForm()

    # Pre-fill from query params (e.g. from prescription link)
    if request.method == 'GET':
        form.reminder_type.data = request.args.get('type', 'Custom')
        form.medicine_name.data = request.args.get('medicine', '')
        form.reminder_date.data = date.today()
        form.reminder_time.data = '08:00'

    if form.validate_on_submit():
        reminder = Reminder(
            user_id=current_user.id,
            title=form.title.data,
            reminder_type=form.reminder_type.data,
            medicine_name=form.medicine_name.data or None,
            message=form.message.data or None,
            reminder_date=form.reminder_date.data,
            reminder_time=form.reminder_time.data,
            repeat=form.repeat.data,
            status='Active'
        )
        db.session.add(reminder)
        db.session.commit()
        flash('Reminder created successfully! 🔔', 'success')
        return redirect(url_for('reminder.list_reminders'))

    return render_template('reminders/create.html', form=form)


@reminder_bp.route('/edit/<int:reminder_id>', methods=['GET', 'POST'])
@login_required
def edit(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('reminder.list_reminders'))

    form = ReminderForm(obj=reminder)
    if form.validate_on_submit():
        reminder.title         = form.title.data
        reminder.reminder_type = form.reminder_type.data
        reminder.medicine_name = form.medicine_name.data or None
        reminder.message       = form.message.data or None
        reminder.reminder_date = form.reminder_date.data
        reminder.reminder_time = form.reminder_time.data
        reminder.repeat        = form.repeat.data
        db.session.commit()
        flash('Reminder updated! ✅', 'success')
        return redirect(url_for('reminder.list_reminders'))

    return render_template('reminders/create.html', form=form, editing=True, reminder=reminder)


@reminder_bp.route('/complete/<int:reminder_id>', methods=['POST'])
@login_required
@csrf_exempt
def complete(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        return jsonify({'error': 'Forbidden'}), 403
    reminder.status = 'Completed'
    db.session.commit()
    return jsonify({'status': 'completed'})


@reminder_bp.route('/dismiss/<int:reminder_id>', methods=['POST'])
@login_required
@csrf_exempt
def dismiss(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        return jsonify({'error': 'Forbidden'}), 403
    reminder.status = 'Dismissed'
    db.session.commit()
    return jsonify({'status': 'dismissed'})


@reminder_bp.route('/delete/<int:reminder_id>', methods=['POST'])
@login_required
def delete(reminder_id):
    reminder = Reminder.query.get_or_404(reminder_id)
    if reminder.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('reminder.list_reminders'))
    db.session.delete(reminder)
    db.session.commit()
    flash('Reminder deleted.', 'info')
    return redirect(url_for('reminder.list_reminders'))


@reminder_bp.route('/today-count')
@login_required
def today_count():
    count = Reminder.query.filter_by(
        user_id=current_user.id,
        reminder_date=date.today(),
        status='Active'
    ).count()
    overdue = Reminder.query.filter(
        Reminder.user_id == current_user.id,
        Reminder.status == 'Active',
        Reminder.reminder_date < date.today()
    ).count()
    return jsonify({'today': count, 'overdue': overdue, 'total': count + overdue})
