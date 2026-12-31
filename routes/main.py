from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import current_user
from models import Doctor, Department, User, db, ContactMessage
from sqlalchemy import or_

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    departments = Department.query.limit(6).all()
    doctors = Doctor.query.filter_by(status='Approved').limit(4).all()
    return render_template('index.html', departments=departments, doctors=doctors)

@main_bp.route('/about')
def about():
    return render_template('about.html')

@main_bp.route('/services')
def services():
    return render_template('services.html')

@main_bp.route('/departments')
def departments():
    departments_list = Department.query.all()
    return render_template('departments.html', departments=departments_list)

@main_bp.route('/doctors')
def doctors():
    dept_id = request.args.get('department_id', type=int)
    if dept_id:
        doctors_list = Doctor.query.filter_by(status='Approved', department_id=dept_id).all()
    else:
        doctors_list = Doctor.query.filter_by(status='Approved').all()
    departments_list = Department.query.all()
    return render_template('doctors.html', doctors=doctors_list, departments=departments_list, selected_dept=dept_id)

@main_bp.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        message = request.form.get('message')
        if name and email and message:
            u_id = current_user.id if current_user.is_authenticated else None
            c_msg = ContactMessage(
                name=name.strip(),
                email=email.strip(),
                message=message.strip(),
                user_id=u_id,
                status='Pending'
            )
            db.session.add(c_msg)
            db.session.commit()
            flash('Thank you for contacting AuraNova Support! Your message has been received.', 'success')
            return redirect(url_for('main.contact'))
        else:
            flash('Please complete all required fields.', 'warning')

    user_messages = []
    if current_user.is_authenticated:
        user_messages = ContactMessage.query.filter(
            or_(ContactMessage.user_id == current_user.id, ContactMessage.email == current_user.email)
        ).order_by(ContactMessage.created_at.desc()).all()

    return render_template('contact.html', user_messages=user_messages)


