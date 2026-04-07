"""
Network Client  –  multiplayer stub.
Connect to server/server.py with: client.connect()
Will broadcast player position and receive other players' states.
"""
import asyncio, json, threading, time


class NetworkClient:
    def __init__(self, server_url: str = 'ws://localhost:8765'):
        self.server_url  = server_url
        self.connected   = False
        self.player_id   = None
        self.players: dict = {}   # id -> {x, y, z, rx, ry, name}
        self._callbacks: dict = {}
        self._ws         = None
        self._loop       = None
        self._thread     = None
        self._send_rate  = 0.05   # seconds between position updates
        self._last_send  = 0.0

    # ── Event callbacks ───────────────────────────────────────────────
    def on(self, event: str, fn):
        self._callbacks[event] = fn

    def _emit(self, event: str, data):
        if event in self._callbacks:
            try: self._callbacks[event](data)
            except Exception as e: print(f"[Net] callback error: {e}")

    # ── Connect ───────────────────────────────────────────────────────
    def connect(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        print(f"[Net] Connecting to {self.server_url} ...")

    def _run(self):
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._connect())

    async def _connect(self):
        try:
            import websockets
        except ImportError:
            print("[Net] Missing: pip install websockets")
            return
        try:
            async with websockets.connect(self.server_url) as ws:
                self._ws = ws
                self.connected = True
                self._emit('connect', {})
                async for raw in ws:
                    self._handle(json.loads(raw))
        except Exception as e:
            print(f"[Net] Disconnected: {e}")
        finally:
            self.connected = False
            self._ws = None
            self._emit('disconnect', {})

    # ── Message handling ──────────────────────────────────────────────
    def _handle(self, data: dict):
        t = data.get('type')
        if t == 'welcome':
            self.player_id = data['id']
            for pid, pd in data.get('players', {}).items():
                self.players[pid] = pd
        elif t == 'player_join':
            self.players[data['id']] = data
        elif t == 'player_leave':
            self.players.pop(data['id'], None)
        elif t == 'player_update':
            if data['id'] in self.players:
                self.players[data['id']].update(data)
        self._emit(t or 'unknown', data)

    # ── Sending ───────────────────────────────────────────────────────
    def _send(self, msg: dict):
        if self.connected and self._ws and self._loop:
            asyncio.run_coroutine_threadsafe(
                self._ws.send(json.dumps(msg)), self._loop
            )

    def send_position(self, x: float, y: float, z: float, rx: float, ry: float):
        now = time.time()
        if now - self._last_send < self._send_rate:
            return
        self._last_send = now
        self._send({'type': 'position', 'x': x, 'y': y, 'z': z, 'rx': rx, 'ry': ry})

    def send_chat(self, message: str):
        self._send({'type': 'chat', 'message': message[:256]})

    def disconnect(self):
        if self._ws and self._loop:
            asyncio.run_coroutine_threadsafe(self._ws.close(), self._loop)
