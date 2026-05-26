from app import socketio






def emit_set_assignment_generated():
    socketio.emit('set_assignment', room="Asset management")