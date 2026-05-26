import traceback

from sqlalchemy.sql.elements import and_, or_

from app import db
from app.assignment.models import Assignment


from flask import jsonify

from app.notification.models import Notification, NotificationUserState
from app.notification.socket import emit_notification
from datetime import datetime



def resolve_border_color(entity_type: str) -> str:
    entity_type = (entity_type or "").lower()


    # 🔥 LEADS
    if "client" in entity_type:
        return "#ce7420"

    if "requirement" in entity_type:
        return "#228be6"

    if "quotation" in entity_type:
        return "#6b7280"
    if "job" in entity_type:
        return "#f59f00"

    return "#6b7280"  # default grey


def get_notifications(data):
    try:
        user_id=data.get("user_id")
        hierarchy_level=data.get("hierarchy_level")

        if not user_id:
            return jsonify({"message":"user id is required"}), 400

        query=(
            db.session.query(Notification,NotificationUserState.is_read)
            .outerjoin(
                NotificationUserState,
                and_(
                    NotificationUserState.notification_id==Notification.id,
                    NotificationUserState.user_id==user_id
                )
            )
        )

        assigned_entities_subq=(
            db.session.query(Assignment.entity_id)
            .filter(
                Assignment.user_id==user_id,
                Assignment.is_active == True
            )
            .subquery()
        )

        visibility_conditions=[]
        visibility_conditions.append(Notification.visibility_type == 0)

        if hierarchy_level<=2:
            visibility_conditions.append(Notification.visibility_type == 1)

        visibility_conditions.append(
            and_(
                Notification.visibility_type == 2,
                Notification.entity_id.in_(
                    db.session.query(assigned_entities_subq.c.entity_id)
                )
            )
        )
        visibility_conditions.append(
            and_(
                Notification.visibility_type == 3,
            or_(
                    hierarchy_level <= 2,
                        Notification.entity_id.in_(
                        db.session.query(assigned_entities_subq.c.entity_id)
                    )
                )
            )
        )

        query= query.filter(or_(*visibility_conditions))

        query=query.order_by(Notification.created_at.desc())

        result=query.all()

        notifications=[]

        for event,is_read in result:
            notifications.append({
                "id":str(event.id),
                "title":event.title,
                "message":event.message,
                "entity_type":event.entity_type,
                "entity_id":event.entity_id,
                "created_at":event.created_at,
                "is_read":bool(is_read) if is_read is not None else False,

                "border_color":resolve_border_color(event.entity_type),
            })
        return jsonify({"notifications":notifications}),200
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500

def mark_notification_read(data):
    try:
        user_id = data.get("user_id")
        notification_id = data.get("notification_id")

        if not user_id or not notification_id:
            return jsonify({"error": "user_id and notification_id required"}), 400

        state = NotificationUserState.query.filter_by(
            user_id=user_id,
            notification_id=notification_id
        ).first()

        if state:
            state.is_read = True
            state.read_at = datetime.utcnow()
        else:
            new_state = NotificationUserState(
                user_id=user_id,
                notification_id=notification_id,
                is_read=True,
                read_at=datetime.utcnow()
            )
            db.session.add(new_state)

        db.session.commit()
        emit_notification()

        return jsonify({"message": "Notification marked as read"}), 200

    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


