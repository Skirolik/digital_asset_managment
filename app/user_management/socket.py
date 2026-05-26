from app import socketio


def emit_create_role():
    socketio.emit("create_role", room=f"Asset management")

def emit_create_role_structure():
    socketio.emit("create_role_structure", room="Asset management")

def emit_create_module():
    socketio.emit("create_module", room="Asset management")

def emit_create_action():
    socketio.emit("create_action", room="Asset management")

def emit_delete_action():
    socketio.emit("delete_action", room="Asset management")

def emit_create_user():
    socketio.emit("create_user", room="Asset management")

def emit_designation():
    socketio.emit("designation", room="Asset management")

def emit_update_user():
    socketio.emit("update_user", room="Asset management")