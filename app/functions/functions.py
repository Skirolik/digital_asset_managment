from app.assignment.models import Task, Assignment, Timeline, ActivityLog, AssignmentHistory
from app import db
from app.functions.socket import emit_task, emit_activity_timeline, emit_activity_log_created
from app.notification.models import Notification
from app.notification.socket import emit_notification


def create_task(
    entity_type,
    entity_id,
    title,
    description,
    created_by,
    priority="medium",
    status="pending",
    start_date=None,
    due_date=None,
    parent_task_id=None
):
    task = Task(
        entity_type=entity_type,
        entity_id=entity_id,
        title=title,
        description=description,
        priority=priority,
        status=status,
        start_date=start_date,
        due_date=due_date,
        created_by=created_by,
        parent_task_id=parent_task_id,
    )

    db.session.add(task)
    db.session.flush()

    return task

def create_assignment(task_id, user_id, role, assigned_by):
    assignment = Assignment(
        entity_type="task",
        entity_id=task_id,
        user_id=user_id,
        role=role,
        assigned_by=assigned_by
    )

    db.session.add(assignment)
    db.session.flush()

    # history
    db.session.add(
        AssignmentHistory(
            assignment_id=assignment.id,
            action_type="assigned",
            new_user_id=user_id,
            changed_by=assigned_by
        )
    )

    return assignment

def create_time_line(entity_type, entity_id, title,description,start_date,due_date,priority,status, created_by):
    timeline = Timeline(
        entity_type=entity_type,
        entity_id=entity_id,
        title=title,
        description=description,
        start_date=start_date,
        due_date=due_date,
        priority=priority,
        status=status,
        created_by=created_by
    )

    db.session.add(timeline)
    db.session.flush()

    return timeline

def create_activity_log(entity_type, entity_id, activity_type, description, performed_by=None):
    activity = ActivityLog(
        entity_type=entity_type,
        entity_id=entity_id,
        activity_type=activity_type,
        description=description,
        performed_by=performed_by
    )

    db.session.add(activity)
    db.session.flush()

    return activity


def create_notification(title,message,entity_type,entity_id,activity_log_id=None,visibility_type=0):

    notification=Notification(
        title=title,
        message=message,
        entity_type=entity_type,
        entity_id=entity_id,
        activity_log_id=activity_log_id,
        visibility_type=visibility_type
    )
    db.session.add(notification)
    db.session.flush()

    return notification.id
