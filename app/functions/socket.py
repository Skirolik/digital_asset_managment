from app import socketio


def emit_task():
    socketio.emit("task", room="Asset management")


def emit_assignment():
    socketio.emit('assignment', room="Asset management")


def emit_activity_timeline():
    socketio.emit('activity_timeline', room="Asset management")

def emit_activity_log_created():
    socketio.emit('activity_log', room="Asset management")