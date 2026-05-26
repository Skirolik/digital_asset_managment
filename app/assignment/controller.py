import traceback
from flask import jsonify
from app import db
from sqlalchemy.orm import aliased
from sqlalchemy import and_, exists

from app.assignment.models import Assignment, Task, Timeline
from app.clients.models import Client
from app.functions.functions import create_assignment, create_time_line, create_activity_log, create_notification
from app.functions.socket import emit_task, emit_activity_timeline, emit_activity_log_created, emit_assignment
from app.assignment.socket import emit_set_assignment_generated
from app.notification.socket import emit_notification

from dateutil import parser


from sqlalchemy import exists, and_
from app import db
from flask import jsonify
import traceback

from app.assignment.models import Task, Assignment
from app.clients.models import Client, ClientRequirement


def get_unassigned():
    try:

        # -------------------------
        # Subquery: active assignments
        # -------------------------
        active_assignment_exists = db.session.query(Assignment.id).filter(
            Assignment.entity_id == Task.id,
            Assignment.entity_type == "task",
            Assignment.is_active == True
        ).exists()

        tasks = db.session.query(Task).filter(
            Task.is_active == True,
            ~active_assignment_exists
        ).all()

        result = []

        for t in tasks:

            task_data = {
                "task_id": str(t.id),
                "title": t.title,
                "description": t.description,
                "priority": t.priority,
                "status": t.status,
                "entity_type": t.entity_type,
                "entity_id": str(t.entity_id),
            }

            # =====================================================
            # 🔥 ENRICHMENT: CLIENT (Quotation Flow)
            # =====================================================
            if t.entity_type == "client":

                # -------- CLIENT --------
                client = db.session.query(Client).filter(
                    Client.id == t.entity_id,
                    Client.is_active == True
                ).first()

                if client:
                    task_data["client"] = {
                        "id": str(client.id),
                        "company_name": client.company_name,
                        "industry": client.industry,
                        "location": client.location,
                        "status": client.status
                    }
                else:
                    task_data["client"] = None

                # -------- LATEST REQUIREMENT --------
                requirement = db.session.query(ClientRequirement).filter(
                    ClientRequirement.client_id == t.entity_id,
                    ClientRequirement.is_active == True
                ).order_by(
                    ClientRequirement.created_at.desc()
                ).first()

                if requirement:
                    task_data["requirement"] = {
                        "id": str(requirement.id),
                        "title": requirement.title,
                        "description": requirement.description
                    }
                else:
                    task_data["requirement"] = None

            # =====================================================
            # Future: job / deal / etc
            # =====================================================

            result.append(task_data)

        return jsonify({
            "unassigned_tasks": result
        }), 200

    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

def assign_task(data):
    try:
        print('data in assign_task',data)
        task_id=data.get("task_id")
        assigned_by=data.get("assigned_by")
        users=data.get("users",[])
        start_date_raw=data.get("start_date")
        due_date_raw=data.get("due_date")
        priority=data.get("priority")

        start_date=parser.parse(start_date_raw) if start_date_raw else None
        due_date=parser.parse(due_date_raw) if due_date_raw else None

        if not task_id or not users:
            return jsonify({"error":"No task id or users defined"}),400

        task = Task.query.get(task_id)
        if not task:
            return jsonify({"error":"Task not found"}),404

        Assignment.query.filter(
            Assignment.entity_id == task_id,
            Assignment.entity_type == "task",
            Assignment.is_active == True,
        ).update({"is_active":False})

        for u in users:
            create_assignment(
                task_id=task_id,
                user_id=u.get("user_id"),
                role=u.get("role"),
                assigned_by=assigned_by,
            )

        create_time_line(
            entity_type="task",
            entity_id=task_id,
            title=task.title,
            description=task.description,
            start_date=start_date,
            due_date=due_date,
            priority=priority,
            status="pending",
            created_by=assigned_by,
        )

        if priority:
            task.priority=priority

        activity=create_activity_log(
            entity_type="task",
            entity_id=task_id,
            activity_type="task_assigned",
            description= " Task assigned with timeline",
            performed_by=assigned_by,
        )

        create_notification(
            title="Task Assigned",
            message=f" {task.title} has been assigned",
            entity_type="task",
            entity_id=task_id,
            activity_log_id=activity.id,
            visibility_type=3
        )

        db.session.commit()
        emit_task()
        emit_notification()
        emit_assignment()


        emit_set_assignment_generated()

        return jsonify({"message":"Task assigned successfully"}),200
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error":str(e)}),500



def get_assigned_tasks(data):

    try:
        user_id = data.get("user_id")
        hierarchy_level = data.get("hierarchy_level")
        print("Assigned tasks", data)
        if not user_id:
            return jsonify({"error": "No user id defined"}), 400

        if hierarchy_level is None:
            return jsonify({"error": "No hierarchy_level defined"}), 400

        # -------------------------
        # Base Query
        # -------------------------

        query = db.session.query(
            Task,
            Assignment,
            Timeline,
            User
        ).join(
            Assignment,
            and_(
                Assignment.entity_id == Task.id,
                Assignment.entity_type == "task",
                Assignment.is_active == True,
            )
        ).join(
            User,
            User.id == Assignment.user_id
        ).outerjoin(
            Timeline,
            and_(
                Timeline.entity_id == Task.id,
                Timeline.entity_type == "task",
            )
        ).filter(
            Task.is_active == True
        )

        # -------------------------
        # Permission Logic
        # -------------------------

        if hierarchy_level > 2:
            query = query.filter(Assignment.user_id == user_id)
        rows = query.all()

        # -------------------------
        # Structure Response
        # -------------------------

        task_map = {}

        for task, assignment, timeline, user in rows:

            tid = str(task.id)
            if tid not in task_map:
                task_map[tid] = {
                    "task_id": tid,
                    "title": task.title,
                    "description": task.description,
                    "priority": task.priority,
                    "status": task.status,
                    "entity_type": task.entity_type,
                    "assignments": [],
                    "timeline": None,
                }

            # Add assignment with user_name

            task_map[tid]["assignments"].append({
                "user_id": str(assignment.user_id),
                "user_name": user.name,
                "role": assignment.role,
            })

            # Add timeline (only once)

            if timeline and not task_map[tid]["timeline"]:
                task_map[tid]["timeline"] = {
                    "start_date": timeline.start_date.isoformat() if timeline.start_date else None,
                    "due_date": timeline.due_date.isoformat() if timeline.due_date else None,
                    "status": timeline.status,
                    "priority": timeline.priority,
                }

        return jsonify({
            "tasks": list(task_map.values())
        }), 200

    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error": str(e)}), 500


def update_task_assignment(data):
    try:
        task_id=data.get("task_id")
        user_ids=data.get("user_ids",[])
        assigned_by=data.get("assigned_by")

        if not task_id or not user_ids:
            return jsonify({"error":"No task id defined"}),400

        Assignment.query.filter_by(
            entity_id=task_id,
            entity_type="task",
            is_active=True,
        ).update({"is_active":False})

        for a in user_ids:
            user_id=a.get("user_id")
            role= a.get("role")

            if not user_id or not role:
                return jsonify({"error":"No user id defined"}),400
            create_assignment(
                task_id=task_id,
                user_id=user_id,
                role=role,
                assigned_by=assigned_by,
            )

        activity=create_activity_log(
            entity_type="task",
            entity_id=task_id,
            activity_type="task_assigned",
            description= " Task assignment updated",
            performed_by=assigned_by,
        )

        create_notification(
            title="Task Assigned",
            message="Task assignment updated",
            entity_type="task",
            entity_id=task_id,
            activity_log_id=activity.id,
            visibility_type=3
        )
        db.session.commit()
        emit_notification()
        emit_assignment()

        return jsonify({"message":"Assignment updated"}),200

    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error":str(e)}),500


def update_task_timeline(data):
    try:
        task_id=data.get("task_id")
        start_date=data.get("start_date")
        due_date=data.get("due_date")
        updated_by=data.get("assigned_by")

        if not task_id or not start_date:
            return jsonify({"error":"No task id defined"}),400

        timeline=Timeline.query.filter_by(
            entity_id=task_id,
            entity_type="task",
        ).first()

        if timeline:
            timeline.start_date = start_date
            timeline.due_date = due_date

        else:
            timeline = create_time_line(
                entity_type="task",
                entity_id=task_id,
                title="Task Timeline",
                description=None,
                start_date=start_date,
                due_date=due_date,
                created_by=updated_by
            )

        activity = create_activity_log(
            entity_type="task",
            entity_id=task_id,
            activity_type="timeline_updated",
            description="Timeline updated",
            performed_by=updated_by,
        )

        create_notification(
            title="Timeline updated",
            message="Task Timeline updated",
            entity_type="task",
            entity_id=task_id,
            activity_log_id=activity.id,
            visibility_type=3
        )
        db.session.commit()
        emit_activity_timeline()
        return jsonify({"message":"Timeline updated"}),200
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error":str(e)}),500


def update_task_priority(data):
    try:
        task_id=data.get("task_id")
        priority=data.get("priority")
        updated_by=data.get("updated_by")

        if not task_id or not priority:
            return jsonify({"error":"No task id defined"}),400

        task=Task.query.get(task_id)

        if not task:
            return jsonify({"error":"No task id defined"}),400

        task.priority=priority

        activity=create_activity_log(
            entity_type="task",
            entity_id=task_id,
            activity_type="priority_updated",
            description=f"Priority changed to {priority}",
            performed_by=updated_by,
        )

        create_notification(
            title="Priority Updated",
            message=f"Task priority changed to {priority}",
            entity_type="task",
            entity_id=task_id,
            activity_log_id=activity.id,
            visibility_type=3
        )
        db.session.commit()
        emit_task()
        return jsonify({"message":"Priority updated"}),200
    except Exception as e:
        traceback.print_exc()
        db.session.rollback()
        return jsonify({"error":str(e)}),500


