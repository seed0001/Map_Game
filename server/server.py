"""
Multiplayer Game Server
Run: python server/server.py
Players connect, share positions, and chat.
"""
import asyncio, json, uuid, time

try:
    import websockets
except ImportError:
    print("Install: pip install websockets")
    exit(1)

players: dict = {}  # pid -> {ws, x, y, z, rx, ry, name, joined}


async def broadcast(msg: dict, exclude: str = None):
    data = json.dumps(msg)
    for pid, p in list(players.items()):
        if pid == exclude:
            continue
        try:
            await p['ws'].send(data)
        except Exception:
            pass


async def handle(ws):
    pid  = str(uuid.uuid4())[:8]
    name = f"Player_{pid[:4]}"
    players[pid] = dict(ws=ws, x=0, y=0, z=0, rx=0, ry=0, name=name, joined=time.time())
    print(f"[+] {name} connected  ({len(players)} online)")

    try:
        # Welcome: send own ID + current players
        await ws.send(json.dumps({
            'type': 'welcome', 'id': pid,
            'players': {k: {kk: vv for kk, vv in v.items() if kk != 'ws'}
                        for k, v in players.items() if k != pid}
        }))
        await broadcast({'type': 'player_join', 'id': pid, 'name': name}, exclude=pid)

        async for raw in ws:
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue

            t = data.get('type')
            if t == 'position':
                players[pid].update({k: data.get(k, 0) for k in ('x','y','z','rx','ry')})
                await broadcast({'type': 'player_update', 'id': pid,
                                 'x': data.get('x',0), 'y': data.get('y',0), 'z': data.get('z',0),
                                 'rx': data.get('rx',0), 'ry': data.get('ry',0)}, exclude=pid)
            elif t == 'set_name':
                players[pid]['name'] = str(data.get('name', name))[:24]
            elif t == 'chat':
                msg = str(data.get('message',''))[:256]
                print(f"[Chat] {players[pid]['name']}: {msg}")
                await broadcast({'type': 'chat', 'id': pid,
                                 'name': players[pid]['name'], 'message': msg})

    except websockets.exceptions.ConnectionClosed:
        pass
    finally:
        del players[pid]
        print(f"[-] {name} disconnected  ({len(players)} online)")
        await broadcast({'type': 'player_leave', 'id': pid})


async def main():
    host, port = '0.0.0.0', 8765
    print(f"╔══════════════════════════════╗")
    print(f"║  World Explorer Game Server  ║")
    print(f"║  ws://{host}:{port}        ║")
    print(f"╚══════════════════════════════╝")
    async with websockets.serve(handle, host, port):
        await asyncio.Future()

if __name__ == '__main__':
    asyncio.run(main())
