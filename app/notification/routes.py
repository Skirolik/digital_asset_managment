from flask import jsonify, Blueprint, request

from app.notification.controller import get_notifications, mark_notification_read

notification_bp=Blueprint("notification_bp", __name__,url_prefix="/api/notification")

@notification_bp.route("/get_notification",methods=['POST'])
def notification_route():
    data=request.get_json()
    return get_notifications(data)

@notification_bp.route("/mark_notifications",methods=['POST'])
def mark_notifications():
    data=request.get_json()
    return mark_notification_read(data)