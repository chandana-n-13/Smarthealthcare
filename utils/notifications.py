from flask import current_app
from flask_mail import Mail, Message
from models import db, Notification
import threading

mail = Mail()

def send_async_email(app, msg):
    with app.app_context():
        try:
            mail.send(msg)
            print(f"[Email Sent Successfully] To: {msg.recipients} | Subject: {msg.subject}")
        except Exception as e:
            print(f"[Email Send Error] Could not send email to {msg.recipients}: {e}")

def create_notification(user_id, title, message, notif_type='System', send_email=True, recipient_email=None):
    # 1. Create database notification entry
    try:
        notif = Notification(user_id=user_id, title=title, message=message, type=notif_type)
        db.session.add(notif)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Error saving notification: {e}")

    # 2. Async email notification if recipient email provided
    if send_email and recipient_email:
        app = current_app._get_current_object()
        msg = Message(
            subject=f"[SmartCare] {title}",
            recipients=[recipient_email],
            body=f"Hello,\n\n{message}\n\nBest regards,\nSmartCare Telemedicine Team"
        )
        thr = threading.Thread(target=send_async_email, args=[app, msg])
        thr.start()
