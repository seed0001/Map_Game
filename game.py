"""
game.py  –  First-person 3D game (Ursina)
Controls: WASD move, Mouse look, Space jump, Shift sprint
          F flashlight, N toggle day/night, ESC quit
"""
from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import json, sys, os, random

# Helper: Ursina color.rgb() expects 0-1 floats, not 0-255 ints
def rgb(r, g, b):    return Color(r/255, g/255, b/255, 1)
def rgba(r, g, b, a): return Color(r/255, g/255, b/255, a/255)

sys.path.insert(0, os.path.dirname(__file__))
from engine.lighting import LightingEngine
from engine.audio    import AudioEngine
# from engine.network import NetworkClient  # uncomment for multiplayer

# ─── App ─────────────────────────────────────────────────────────────
app = Ursina(
    title='World Explorer',
    borderless=False,
    fullscreen=False,
    development_mode=False,
)
window.fps_counter.enabled = True
window.exit_button.visible = True
window.fog         = True
window.fog_density = 0.025
window.fog_color   = rgb(160, 210, 230)

# ─── Load map ─────────────────────────────────────────────────────────
MAP = 'maps/default.json'
try:
    with open(MAP) as f:
        md = json.load(f)
    print(f"[Game] Map: {md.get('name','?')}")
except FileNotFoundError:
    print(f"[Game] ERROR: {MAP} not found – run: python generate_map.py")
    sys.exit(1)

TS = md.get('tile_size', 2.0)
MW = md['width']
MH = md['height']
TILES   = md.get('tiles',   [[]])
WALLS   = md.get('walls',   [[]])
OBJECTS = md.get('objects', [])
SPAWN   = md.get('spawn',   {'x': MW//2, 'y': MH//2})

# ─── Tile textures ────────────────────────────────────────────────────
TEX_DIR = os.path.join('textures', 'terrain')

TILE_TEX = {
    1: 'grass.png',
    2: 'stone.png',
    3: 'wood.png',
    4: 'sand.png',
    5: 'water.png',    # handled specially
    6: 'dirt.png',
    7: 'snow.png',
    8: 'wall.png',
    9: 'lava.png',
}

# Pre-load textures once
_tex_cache = {}
for tid, fname in TILE_TEX.items():
    path = os.path.join(TEX_DIR, fname)
    if os.path.exists(path):
        _tex_cache[tid] = path

def _tile_hash(row, col):
    """Simple deterministic pseudo-random per-tile value 0.0-1.0."""
    n = (row * 7919 + col * 104729 + row * col * 31) % 1000
    return n / 1000.0

# ─── Terrain ──────────────────────────────────────────────────────────
print("[Game] Building terrain...")
for row in range(MH):
    for col in range(MW):
        tid = TILES[row][col] if row < len(TILES) and col < len(TILES[row]) else 0
        if tid == 0 or tid == 5:   # skip empty & water (handled below)
            continue

        tex = _tex_cache.get(tid)

        Entity(
            model    = 'cube',
            texture  = tex,
            color    = color.white,
            position = Vec3(col * TS, -0.02, row * TS),
            scale    = Vec3(TS, 0.04, TS),
            collider = 'box',
        )

# ─── Water ────────────────────────────────────────────────────────────
print("[Game] Building water...")
import math as _math
_water_tiles = []
_seabed_tex = os.path.join(TEX_DIR, 'seabed.png')
_water_tex  = _tex_cache.get(5)
for row in range(MH):
    for col in range(MW):
        tid = TILES[row][col] if row < len(TILES) and col < len(TILES[row]) else 0
        if tid != 5:
            continue
        # Textured seabed underneath
        Entity(
            model    = 'cube',
            texture  = _seabed_tex,
            color    = color.white,
            position = Vec3(col * TS, -1.5, row * TS),
            scale    = Vec3(TS, 1, TS),
        )
        # Transparent water surface with shimmer texture
        w = Entity(
            model    = 'cube',
            texture  = _water_tex,
            color    = Color(0.7, 0.9, 1.0, 0.5),
            position = Vec3(col * TS, -0.65, row * TS),
            scale    = Vec3(TS, 0.15, TS),
        )
        _water_tiles.append((w, row, col))

# ─── Walls ────────────────────────────────────────────────────────────
_wall_tex = _tex_cache.get(8)
for row in range(MH):
    for col in range(MW):
        if WALLS and row < len(WALLS) and col < len(WALLS[row]) and WALLS[row][col]:
            Entity(
                model    = 'cube',
                texture  = _wall_tex,
                color    = color.white,
                position = Vec3(col * TS, TS * 0.5, row * TS),
                scale    = Vec3(TS, TS, TS),
                collider = 'box',
            )

# ─── Object factory ───────────────────────────────────────────────────
def pine(x, z):
    g = Entity()
    Entity(parent=g, model='cylinder', color=rgb(80,55,20),
           position=(x,0,z), scale=(TS*.18, TS*.9, TS*.18))
    Entity(parent=g, model='cone', color=rgb(30,100,30),
           position=(x, TS*.95, z), scale=(TS*.55, TS*1.3, TS*.55))
    Entity(parent=g, model='cone', color=rgb(40,120,40),
           position=(x, TS*1.55, z), scale=(TS*.4, TS*1.0, TS*.4))
    Entity(parent=g, model='sphere', collider='sphere', visible=False,
           position=(x,0,z), scale=TS*.4)

def oak(x, z):
    g = Entity()
    Entity(parent=g, model='cylinder', color=rgb(90,60,25),
           position=(x,0,z), scale=(TS*.16, TS*.8, TS*.16))
    Entity(parent=g, model='sphere', color=rgb(50,115,30),
           position=(x, TS*1.0, z), scale=(TS*.8, TS*.65, TS*.8))
    Entity(parent=g, model='sphere', collider='sphere', visible=False,
           position=(x,0,z), scale=TS*.45)

def rock(x, z):
    Entity(model='sphere', color=rgb(110,105,100),
           position=(x, TS*.12, z), scale=(TS*.38, TS*.26, TS*.38),
           collider='sphere')

def torch_obj(x, z):
    Entity(model='cylinder', color=rgb(90,60,30),
           position=(x, TS*.28, z), scale=(TS*.05, TS*.55, TS*.05))
    Entity(model='sphere', color=rgb(255,190,40),
           position=(x, TS*.62, z), scale=TS*.14)

def cabin(x, z):
    Entity(model='cube', color=rgb(120,75,35),
           position=(x, TS*1.1, z), scale=(TS*2.2, TS*2.2, TS*2.2), collider='box')
    Entity(model='cone', color=rgb(80,40,10),
           position=(x, TS*2.7, z), scale=(TS*1.7, TS*1.4, TS*1.7))

# ─── FBX tree pack models ─────────────────────────────────────────────
TREE_PACK = 'tree_pack_1.1'

def _load_tree(x, z, model_name, tex_name, s=1.0):
    """Load a tree/bush FBX from the tree_pack_1.1 folder."""
    Entity(
        model    = os.path.join(TREE_PACK, 'models', model_name),
        texture  = os.path.join(TREE_PACK, 'textures', tex_name),
        position = (x, 0, z),
        scale    = 0.01 * s,
        rotation = (0, random.randint(0, 360), 0),
    )

def birch(x, z):   _load_tree(x, z, 'tree02.fbx', 'tree02.png', 1.0)
def willow(x, z):  _load_tree(x, z, 'tree06.fbx', 'tree06.png', 1.2)
def maple(x, z):   _load_tree(x, z, 'tree16.fbx', 'tree16.png', 1.0)
def dead_tree(x, z): _load_tree(x, z, 'tree21.fbx', 'tree21.png', 0.9)
def bush_obj(x, z):  _load_tree(x, z, 'bush01.fbx', 'bush01.png', 0.7)

# ─── Animated fire ────────────────────────────────────────────────────
import glob as _glob
_fire_frames = sorted(_glob.glob(os.path.join('textures', 'fire', 'fire_*.png')))
_fire_entities = []  # track for animation

def fire_obj(x, z):
    """Animated billboard fire with point light."""
    g = Entity()
    # Fire billboard (quad always faces camera)
    f = Entity(
        parent   = g,
        model    = 'quad',
        texture  = _fire_frames[0] if _fire_frames else None,
        color    = color.white,
        position = (0, TS * 0.5, 0),
        scale    = (TS * 0.8, TS * 1.0),
        billboard = True,
        double_sided = True,
    )
    # Warm point light
    PointLight(
        parent    = g,
        position  = (0, TS * 0.5, 0),
        color     = Color(1.0, 0.6, 0.15, 1.0),
        intensity = 3.0,
    )
    g.position = (x, 0, z)
    _fire_entities.append({'entity': f, 'frame': random.randint(0, len(_fire_frames) - 1)})

BUILDERS = {
    'tree_pine': pine, 'tree_oak': oak,
    'tree_birch': birch, 'tree_willow': willow,
    'tree_maple': maple, 'tree_dead': dead_tree,
    'bush': bush_obj,
    'rock': rock, 'torch': torch_obj, 'cabin': cabin,
    'fire': fire_obj,
}

for obj in OBJECTS:
    fn = BUILDERS.get(obj.get('type',''))
    if fn:
        fn(obj['x'] * TS, obj['y'] * TS)

# ─── Sky ──────────────────────────────────────────────────────────────
sky_col = md.get('sky_color', [135, 206, 235])
sky = Sky()
sky.color = rgb(*sky_col)

# ─── Engines ──────────────────────────────────────────────────────────
lighting = LightingEngine(md)
audio    = AudioEngine(md)

# ─── Player ───────────────────────────────────────────────────────────
player = FirstPersonController(
    position = Vec3(SPAWN['x'] * TS, 3, SPAWN['y'] * TS),
    speed    = 7,
    jump_height = 2.5,
    jump_up_duration = 0.35,
    fall_after = 0.1,
    gravity  = 1.0,
)
player.cursor.color = rgba(255,255,255,180)

# Attach flashlight to camera
lighting.attach_flashlight(camera)

# ─── HUD ──────────────────────────────────────────────────────────────
hud_bg = Entity(
    parent   = camera.ui,
    model    = 'quad',
    color    = rgba(0, 0, 0, 140),
    scale    = (0.44, 0.14),
    position = (-0.62, 0.45),
)
pos_txt  = Text(parent=camera.ui, text='POS  0, 0, 0',     scale=0.8, position=(-0.83, 0.46), color=rgba(0,245,212,255))
time_txt = Text(parent=camera.ui, text='TIME  Day',        scale=0.8, position=(-0.83, 0.43), color=rgba(255,240,180,255))
hint_txt = Text(parent=camera.ui,
    text='[WASD] Move  [SPACE] Jump  [SHIFT] Sprint  [F] Flashlight  [N] Day/Night  [ESC] Quit',
    scale=0.6, position=(-0.83, 0.40), color=rgba(140,150,180,255))

# ─── Input & Update ───────────────────────────────────────────────────
def input(key):
    if key == 'f':
        lighting.toggle_flashlight()
    elif key == 'n':
        lighting.toggle_day_night()
    elif key == 'escape':
        application.quit()

def update():
    # Hold shift to sprint
    player.speed = 14 if held_keys['left shift'] or held_keys['right shift'] else 7
    # Engines
    lighting.update(time.dt)
    audio.update(player.position)
    # Water wave animation
    t = time.time() * 1.2
    for w, row, col in _water_tiles:
        w.y = -0.75 + _math.sin(t + row * 0.4 + col * 0.3) * 0.06
    # Fire spritesheet animation (~15 FPS)
    if _fire_frames:
        for fd in _fire_entities:
            fd['frame'] = (fd['frame'] + 1) % len(_fire_frames)
            fd['entity'].texture = _fire_frames[fd['frame']]
    # HUD
    p = player.position
    pos_txt.text  = f"POS  {p.x:.1f}, {p.y:.1f}, {p.z:.1f}"
    time_txt.text = f"TIME  {lighting.get_time_label()}"

print("[Game] Running – press ESC to quit")
app.run()
