from flask_socketio import join_room,emit
from app import socketio


@socketio.on("connect")
def handle_connect():
    print("Client Connected")

@socketio.on("join_room")
def handle_join_room(data):
    room= data.get("room","Asset management")
    join_room(room)

    emit("server_message",{"message":f"Joined room {room}"}, room=room)

    @socketio.on("disconnect")
    def handle_disconnect():
        print("Client Disconnected")
