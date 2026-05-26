from app import socketio

def emit_notification():
    socketio.emit('notification', room=f"Asset management")