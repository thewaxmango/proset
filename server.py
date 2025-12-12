# --- template --- #

from dataclasses import dataclass, field
import socketio
from uuid import uuid4

sio = socketio.Server(cors_allowed_origins='*')
app = socketio.WSGIApp(sio)

@dataclass
class Room_Data:
    pwd_hash: str
    host_sid: str
    user_sids: set = field(default_factory=set)
    public_data: dict = field(default_factory=dict)
    private_data: dict = field(default_factory=dict)
# room_id: user_data
rooms = {}

@dataclass
class User_Data:
    user_id: str
    cur_room: str = ''
# session_id: user_data
users = {}

@sio.event
def connect(sid, user_id):
    users[sid] = User_Data(user_id)

@sio.event
def disconnect(sid):
    if sid in users:
        user_data = users[sid]
        if user_data.cur_room:
            move_out_of_room(user_data.cur_room, sid)
        del users[sid]

@sio.event
def list_rooms(sid, callback):
    callback(200, {room_id: public_room_data(room_id)
                   for room_id, room_data in rooms.items()})

@sio.event
def peek_room(sid, room_id):
    if room_id not in rooms:
        return callback(400, "Room does not exist.")
    
    callback(200, public_room_data(room_id))

@sio.event
def enter_room(sid, room_id, callback):
    if sid not in users:
        return callback(400, "Session ID not recognized.")
    if room_id not in rooms:
        return callback(400, "Room ID not recognized.")
    if users[sid].cur_room != '':
        return callback(400, "User is already in a room.")

    move_into_room(room_id, sid)
    callback(200, private_room_data(room_id))

@sio.event
def exit_room(sid):
    if sid not in users:
        return callback(400, "Session ID not recognized.")
    if users[sid].cur_room == '':
        return callback(400, "User is not in a room.")
    
    move_out_of_room(users[sid].cur_room, sid)
    callback(200)

@sio.event
def host_room(sid, pwd_hash='', public_data={}, private_data={}):
    if sid not in users:
        return callback(400, "Session ID not recognized.")
    if users[sid].cur_room != '':
        return callback(400, "User is already in a room.")
    
    room_id = str(uuid4())
    rooms[room_id] = Room_Data(pwd_hash, sid, {sid}, public_data, private_data)
    users[sid].cur_room = room_id
    callback(200, room_id)

@sio.event
def disband_room(sid, room_id):
    if sid not in users:
        return callback(400, "Session ID not recognized.")
    if room_id not in rooms:
        return callback(400, "Room ID not recognized.")
    if rooms[room_id].host_sid != sid:
        return callback(400, "Requester is not host of room.")
    
    for user_sid in rooms[room_id].user_sids:
        users[user_sid].cur_room = ''
        if user_sid != sid:
            alert_room_closed(user_sid)
    del rooms[room_id]
    callback(200)

@sio.event
def kick_user(sid, room_id, target_user_sid):
    if sid not in users:
        return callback(400, "Session ID not recognized.")
    if room_id not in rooms:
        return callback(400, "Room ID not recognized.")
    if rooms[room_id].host_sid != sid:
        return callback(400, "Requester is not host of room.")
    if target_user_sid not in users:
        return callback(400, "Target session ID not recognized.")
    if target_user_sid not in rooms[room_id].user_sids:
        return callback(400, "Target not in room.")
    
    move_out_of_room(room_id, target_user_sid)
    alert_room_closed(target_user_sid)
    callback(200)

# --- events --- #

# --- helpers --- #

def public_room_data(room_id):
    if room_id not in rooms:
        return None
    room_data = room_data[room_id]
    return [room_data.pwd_hash == '', 
            room_data.host_sid,         # convert sid to id
            list(room_data.user_sids),
            room_data.public_data]

def private_room_data(room_id):
    if room_id not in rooms:
        return None
    room_data = room_data[room_id]
    return [room_data.pwd_hash == '', 
            room_data.host_sid, 
            list(room_data.user_sids),
            room_data.public_data]

def move_into_room(room_id, sid):
    if sid not in users or users[sid].cur_room != '':
        return
    if room_id not in rooms:
        return
    
    users[sid].cur_room = room_id
    rooms[room_id].user_sids.add(sid)
    alert_user_joined(room_id, sid)

def move_out_of_room(room_id, sid):
    if sid not in users or users[sid].cur_room != room_id:
        return
    if room_id not in rooms:
        return
    
    users[sid].cur_room = ''
    rooms[room_id].user_sids.remove(sid)

    if len(rooms[room_id].user_sids) == 0:
        del rooms[room_id]
    elif rooms[room_id].host_sid == sid:
        new_sid = next(iter(rooms[room_id].user_sids))
        rooms[room_id].host_sid = new_sid
        alert_host_changed(room_id, sid)
    alert_user_left(room_id, sid)

def alert_room_closed(sid):
    ...

def alert_user_joined(room_id, sid):
    ...

def alert_user_left(room_id, sid):
    ...

def alert_host_changed(room_id, sid):
    ...