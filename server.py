"""
Servidor puente EVA - versión mínima.
Reenvía mensajes entre dispositivos UNO Q y clientes web.
"""

import socketio
import uvicorn

# --- Configuración Socket.IO ---
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
)
app = socketio.ASGIApp(sio)

# --- Registro de quién es quién ---
devices = {}   # device_id -> sid del UNO Q
clients = {}   # sid del cliente web -> device_id


@sio.event
async def connect(sid, environ):
    print(f"[+] Conexión nueva: {sid}")


@sio.event
async def disconnect(sid):
    for device_id, device_sid in list(devices.items()):
        if device_sid == sid:
            del devices[device_id]
            print(f"[-] Dispositivo desconectado: {device_id}")
    if sid in clients:
        del clients[sid]
        print(f"[-] Cliente desconectado: {sid}")


@sio.event
async def register_device(sid, data):
    device_id = data.get('device_id')
    if not device_id:
        return
    devices[device_id] = sid
    print(f"[+] Dispositivo registrado: {device_id} (sid={sid})")
    await sio.emit('registered', {'ok': True}, to=sid)


@sio.event
async def subscribe(sid, data):
    device_id = data.get('device_id')
    if not device_id:
        return
    clients[sid] = device_id
    print(f"[+] Cliente {sid} suscrito a {device_id}")


@sio.event
async def to_device(sid, data):
    device_id = clients.get(sid)
    if not device_id or device_id not in devices:
        print(f"[!] Sin dispositivo {device_id} para reenviar")
        return
    target_sid = devices[device_id]
    await sio.emit('from_client', data, to=target_sid)
    print(f"[>] Cliente -> {device_id}: {data}")


@sio.event
async def to_clients(sid, data):
    device_id = None
    for d_id, d_sid in devices.items():
        if d_sid == sid:
            device_id = d_id
            break
    if not device_id:
        return
    for client_sid, c_device_id in clients.items():
        if c_device_id == device_id:
            await sio.emit('from_device', data, to=client_sid)
    print(f"[<] {device_id} -> clientes: {data}")


if __name__ == '__main__':
    print("Iniciando servidor EVA en puerto 8080...")
    uvicorn.run(app, host='0.0.0.0', port=8080)