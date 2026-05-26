from app import socketio


def emit_create_lead_generated():
    socketio.emit("create_lead_generated", room=f"Asset management")

def emit_quotation_created():
    socketio.emit("quotation_created", room=f"Asset management")