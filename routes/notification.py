from flask import Blueprint, render_template, redirect, url_for, flash, jsonify
from flask_login import login_required, current_user
from models import db, Notification

notification_bp = Blueprint('notification', __name__, url_prefix='/notifications')

@notification_bp.route('/')
@login_required
def list_notifications():
    notifications = Notification.query.filter_by(user_id=current_user.id).order_by(Notification.created_at.desc()).all()
    # Mark as read
    for n in notifications:
        n.is_read = True
    db.session.commit()
    return render_template('notifications.html', notifications=notifications)

@notification_bp.route('/unread-count')
@login_required
def unread_count():
    count = Notification.query.filter_by(user_id=current_user.id, is_read=False).count()
    return jsonify({'unread_count': count})

@notification_bp.route('/delete/<int:notif_id>', methods=['POST'])
@login_required
def delete(notif_id):
    notif = Notification.query.get_or_404(notif_id)
    if notif.user_id != current_user.id:
        flash('Access denied.', 'danger')
        return redirect(url_for('notification.list_notifications'))
    db.session.delete(notif)
    db.session.commit()
    flash('Notification deleted successfully.', 'info')
    return redirect(url_for('notification.list_notifications'))

@notification_bp.route('/clear-all', methods=['POST'])
@login_required
def clear_all():
    Notification.query.filter_by(user_id=current_user.id).delete()
    db.session.commit()
    flash('All notifications have been cleared.', 'info')
    return redirect(url_for('notification.list_notifications'))
