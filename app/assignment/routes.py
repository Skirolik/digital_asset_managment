from flask import Blueprint,request

from app.assignment.controller import get_unassigned, assign_task, get_assigned_tasks, update_task_assignment, \
    update_task_timeline, update_task_priority

assignment_bp=Blueprint('assignment',__name__,url_prefix='/api/assignment')

@assignment_bp.route('/unassigned_task',methods=["POST"])
def unassigned_task():
    return get_unassigned()

@assignment_bp.route('/assign_task',methods=["POST"])
def assign_task_route():
    data = request.get_json()
    return assign_task(data)

@assignment_bp.route('/assigned_task',methods=["POST"])
def assigned_task_route():
    data = request.get_json()
    return get_assigned_tasks(data)

@assignment_bp.route('/update_assignment',methods=["POST"])
def update_assignment_route():
    data = request.get_json()
    return update_task_assignment(data)

@assignment_bp.route('/update_timeline',methods=["POST"])
def update_timeline_route():
    data = request.get_json()
    return update_task_timeline(data)

@assignment_bp.route('/update_task',methods=["POST"])
def update_task_route():
    data = request.get_json()
    return update_task_priority(data)