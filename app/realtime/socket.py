import socketio

from app.core.config import settings

# Mounted in main.py. Frontend connects with socket.io-client to the same host.
sio = socketio.AsyncServer(async_mode="asgi", cors_allowed_origins=settings.cors_list)


def room_for(bus_id: int) -> str:
    return f"bus:{bus_id}"


def user_room(user_id: int) -> str:
    return f"user:{user_id}"


@sio.event
async def connect(sid, environ, auth):
    """Read auth['token'], verify the JWT, reject (return False) if invalid.
    Then join this client to its own room: await sio.enter_room(sid, user_room(user_id))."""
    pass


@sio.event
async def disconnect(sid):
    pass


@sio.on("join_bus")
async def join_bus(sid, data):
    """data = {"busId": 3}. Add this client to room_for(busId)."""
    pass


@sio.on("leave_bus")
async def leave_bus(sid, data):
    pass


async def emit_bus_location(bus_out) -> None:
    """Emit 'bus:location' to the bus room with the BusOut payload."""
    pass


async def emit_trip_status(bus_id: int, status: str) -> None:
    """Emit 'trip:status' ('started' | 'ended') to the bus room."""
    pass


async def emit_approaching(user_id: int, payload: dict) -> None:
    """Emit 'bus:approaching' to user_room(user_id) only."""
    pass
