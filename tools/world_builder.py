"""
World Builder  –  visual map editor for the game.
Controls:
  Left-click      Paint / Place object
  Right-click     Erase
  Middle-drag     Pan camera
  Scroll wheel    Zoom
  Ctrl+Z / Y      Undo / Redo
  Ctrl+S          Save   Ctrl+O  Open   Ctrl+N  New
  G               Toggle grid    TAB  Cycle layer
  1-9             Quick-select tile
"""
import pygame, json, os, sys, copy, math
pygame.init()

# ─── Constants ────────────────────────────────────────────────────────
TITLE        = "World Builder  –  World Explorer"
WIN_W, WIN_H = 1340, 800
FPS          = 60

LEFT_W  = 190   # tile palette
RIGHT_W = 200   # object palette
TOP_H   = 44    # toolbar
BOT_H   = 26    # status bar
MINI_SZ = 140   # minimap pixels

C = {  # colour palette
    'bg':       '#0d1117', 'panel':    '#161b22', 'border':   '#30363d',
    'accent':   '#00f5d4', 'accent2':  '#7b2fff', 'text':     '#e6edf3',
    'muted':    '#6e7681', 'hover':    '#1f2937', 'select':   '#2ea04326',
    'danger':   '#f85149', 'warn':     '#e3b341',
}
def rgb(h): r,g,b = int(h[1:3],16),int(h[3:5],16),int(h[5:7],16); return (r,g,b)
BG=rgb(C['bg']); PANEL=rgb(C['panel']); BORDER=rgb(C['border'])
ACCENT=rgb(C['accent']); TEXT=rgb(C['text']); MUTED=rgb(C['muted'])
HOVER=rgb(C['hover']); SEL_C=rgb(C['accent']); DANGER=rgb(C['danger'])

TILES = {
    0: {'name':'Empty',  'color':(18,22,32)},
    1: {'name':'Grass',  'color':(76,153,0)},
    2: {'name':'Stone',  'color':(128,128,128)},
    3: {'name':'Wood',   'color':(139,90,43)},
    4: {'name':'Sand',   'color':(194,178,128)},
    5: {'name':'Water',  'color':(0,105,170)},
    6: {'name':'Dirt',   'color':(101,67,33)},
    7: {'name':'Snow',   'color':(210,215,240)},
    8: {'name':'Wall',   'color':(60,62,72)},
    9: {'name':'Lava',   'color':(200,60,0)},
}
OBJECTS = {
    'tree_pine':   {'color':(30,100,30), 'label':'Pine'},
    'tree_oak':    {'color':(50,120,20), 'label':'Oak'},
    'tree_birch':  {'color':(180,200,130),'label':'Birch'},
    'tree_willow': {'color':(80,140,60), 'label':'Willow'},
    'tree_maple':  {'color':(170,60,30), 'label':'Maple'},
    'tree_dead':   {'color':(110,90,70), 'label':'Dead Tree'},
    'bush':        {'color':(45,110,40), 'label':'Bush'},
    'rock':        {'color':(110,105,100),'label':'Rock'},
    'cabin':       {'color':(120,75,35), 'label':'Cabin'},
    'tower':       {'color':(80,82,90),  'label':'Tower'},
    'torch':       {'color':(255,150,0), 'label':'Torch','light':{'color':[255,160,60],'radius':6}},
    'fire':        {'color':(220,80,10), 'label':'Fire', 'light':{'color':[255,120,30],'radius':10}},
    'chest':       {'color':(180,140,30),'label':'Chest'},
    'spawn':       {'color':(0,220,100), 'label':'SPAWN'},
}

FONT_SM = pygame.font.SysFont('Segoe UI', 11)
FONT_MD = pygame.font.SysFont('Segoe UI', 13)
FONT_LG = pygame.font.SysFont('Segoe UI', 15, bold=True)
FONT_HUD= pygame.font.SysFont('Consolas', 11)
FONT_TIT= pygame.font.SysFont('Segoe UI', 18, bold=True)


def txt(surf, text, x, y, font=FONT_MD, col=None, center=False):
    col = col or TEXT
    s = font.render(str(text), True, col)
    r = s.get_rect()
    if center: r.center = (x, y)
    else:       r.topleft = (x, y)
    surf.blit(s, r)
    return r

def panel_rect(surf, rect, fill=None, border=None, radius=6):
    if fill:
        pygame.draw.rect(surf, fill, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surf, border, rect, 1, border_radius=radius)

def btn(surf, rect, label, active=False, danger=False):
    fc = ACCENT if active else (DANGER if danger else HOVER)
    tc = BG if active else (DANGER if danger else TEXT)
    panel_rect(surf, rect, fill=fc, border=BORDER)
    txt(surf, label, rect.centerx, rect.centery, FONT_SM, tc, center=True)
    return rect


# ─── Editor ───────────────────────────────────────────────────────────
class WorldBuilder:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIN_W, WIN_H), pygame.RESIZABLE)
        pygame.display.set_caption(TITLE)
        self.clock  = pygame.time.Clock()

        # Map data
        self.reset_map(40, 40)

        # Editor state
        self.sel_tile    = 1
        self.sel_obj     = 'tree_pine'
        self.tool        = 'paint'    # paint erase object light zone pick fill
        self.layer       = 'ground'   # ground wall object light zone
        self.show_grid   = True
        self.right_tab   = 'objects'  # objects lights zones

        # Camera
        self.cam_x = self.map_w / 2
        self.cam_y = self.map_h / 2
        self.zoom  = 20

        # State
        self.history   = []
        self.redo_stk  = []
        self.file_path = None
        self.dirty     = False
        self.toast_msg = ''
        self.toast_t   = 0
        self.dragging  = False
        self.drag_last = None
        self.painting  = False
        self.paint_btn = 0

    # ─── Map init ─────────────────────────────────────────────────────
    def reset_map(self, w=40, h=40):
        self.map_w   = w
        self.map_h   = h
        self.tiles   = [[1]*w for _ in range(h)]
        self.walls   = [[0]*w for _ in range(h)]
        self.objects : list = []
        self.lights  : list = []
        self.zones   : list = []
        self.spawn   = {'x': w//2, 'y': h//2}
        self.dirty   = False

    # ─── Undo / Redo ──────────────────────────────────────────────────
    def push(self):
        self.history.append(self._snapshot())
        self.redo_stk.clear()
        if len(self.history) > 60: self.history.pop(0)
        self.dirty = True

    def _snapshot(self):
        return {
            'tiles':   copy.deepcopy(self.tiles),
            'walls':   copy.deepcopy(self.walls),
            'objects': copy.deepcopy(self.objects),
            'lights':  copy.deepcopy(self.lights),
            'zones':   copy.deepcopy(self.zones),
            'spawn':   dict(self.spawn),
        }

    def undo(self):
        if not self.history: return
        self.redo_stk.append(self._snapshot())
        s = self.history.pop()
        self.__dict__.update(s); self.dirty = True
        self.toast("Undo")

    def redo(self):
        if not self.redo_stk: return
        self.history.append(self._snapshot())
        s = self.redo_stk.pop()
        self.__dict__.update(s); self.dirty = True
        self.toast("Redo")

    def toast(self, msg, duration=1.8):
        self.toast_msg = msg; self.toast_t = pygame.time.get_ticks() + int(duration*1000)

    # ─── Coord helpers ────────────────────────────────────────────────
    @property
    def canvas_rect(self):
        w, h = self.screen.get_size()
        return pygame.Rect(LEFT_W, TOP_H, w - LEFT_W - RIGHT_W, h - TOP_H - BOT_H)

    def to_screen(self, cx, cy):
        cr = self.canvas_rect
        sx = cr.x + cr.w//2 + (cx - self.cam_x) * self.zoom
        sy = cr.y + cr.h//2 + (cy - self.cam_y) * self.zoom
        return int(sx), int(sy)

    def to_map(self, sx, sy):
        cr = self.canvas_rect
        cx = (sx - cr.x - cr.w//2) / self.zoom + self.cam_x
        cy = (sy - cr.y - cr.h//2) / self.zoom + self.cam_y
        return int(cx), int(cy)

    def in_bounds(self, col, row):
        return 0 <= col < self.map_w and 0 <= row < self.map_h

    # ─── Tools ────────────────────────────────────────────────────────
    def apply_tool(self, col, row, btn):
        if not self.in_bounds(col, row): return
        if btn == 3:          # right-click always erases
            self.erase(col, row); return
        if self.tool == 'paint':
            if self.layer == 'ground':
                if self.tiles[row][col] != self.sel_tile:
                    self.push()
                    self.tiles[row][col] = self.sel_tile
            elif self.layer == 'wall':
                v = 1
                if self.walls[row][col] != v:
                    self.push(); self.walls[row][col] = v
        elif self.tool == 'erase':
            self.erase(col, row)
        elif self.tool == 'object' and btn == 1:
            # remove existing obj at this cell first
            self.objects = [o for o in self.objects if not (o['x']==col and o['y']==row)]
            if self.sel_obj == 'spawn':
                self.spawn = {'x': col, 'y': row}
            else:
                od = OBJECTS[self.sel_obj]
                o = {'type': self.sel_obj, 'x': col, 'y': row}
                if 'light' in od: o['light'] = copy.deepcopy(od['light'])
                self.push(); self.objects.append(o)
        elif self.tool == 'light' and btn == 1:
            self.lights = [l for l in self.lights if not (l['x']==col and l['y']==row)]
            self.push()
            self.lights.append({'x':col,'y':row,'color':[255,230,160],'intensity':1.5,'height':2.0,'radius':8})
        elif self.tool == 'fill' and btn == 1:
            self.flood_fill(col, row, self.sel_tile)
        elif self.tool == 'pick' and btn == 1:
            self.sel_tile = self.tiles[row][col]
            self.tool = 'paint'

    def erase(self, col, row):
        changed = False
        if self.layer in ('ground','wall'):
            if self.layer=='ground' and self.tiles[row][col]!=0:
                if not changed: self.push(); changed=True
                self.tiles[row][col] = 0
            if self.layer=='wall' and self.walls[row][col]:
                if not changed: self.push(); changed=True
                self.walls[row][col] = 0
        before = len(self.objects)+len(self.lights)
        self.objects = [o for o in self.objects if not (o['x']==col and o['y']==row)]
        self.lights  = [l for l in self.lights  if not (l['x']==col and l['y']==row)]
        if len(self.objects)+len(self.lights) != before:
            if not changed: self.push()

    def flood_fill(self, col, row, new_t):
        old_t = self.tiles[row][col]
        if old_t == new_t: return
        self.push()
        stack = [(col, row)]
        while stack:
            c, r = stack.pop()
            if not self.in_bounds(c,r) or self.tiles[r][c] != old_t: continue
            self.tiles[r][c] = new_t
            for dc,dr in ((1,0),(-1,0),(0,1),(0,-1)):
                stack.append((c+dc, r+dr))

    # ─── File IO ──────────────────────────────────────────────────────
    def map_dict(self):
        return {
            'name': os.path.splitext(os.path.basename(self.file_path or 'untitled'))[0],
            'width': self.map_w, 'height': self.map_h, 'tile_size': 2.0,
            'tiles': self.tiles, 'walls': self.walls,
            'objects': self.objects, 'lights': self.lights,
            'audio_zones': self.zones,
            'spawn': self.spawn, 'sky_color': [135, 206, 235],
        }

    def save(self, path=None):
        path = path or self.file_path
        if not path:
            path = 'maps/untitled.json'
        os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
        with open(path, 'w') as f:
            json.dump(self.map_dict(), f, indent=2)
        self.file_path = path; self.dirty = False
        self.toast(f"Saved: {os.path.basename(path)}")

    def load(self, path):
        try:
            with open(path) as f: d = json.load(f)
            self.map_w, self.map_h = d['width'], d['height']
            self.tiles   = d.get('tiles',   [[0]*self.map_w]*self.map_h)
            self.walls   = d.get('walls',   [[0]*self.map_w]*self.map_h)
            self.objects = d.get('objects', [])
            self.lights  = d.get('lights',  [])
            self.zones   = d.get('audio_zones', [])
            self.spawn   = d.get('spawn',   {'x':self.map_w//2,'y':self.map_h//2})
            self.file_path = path; self.dirty = False
            self.toast(f"Opened: {os.path.basename(path)}")
        except Exception as e:
            self.toast(f"Error: {e}", 3)

    # ─── Events ───────────────────────────────────────────────────────
    def handle(self, event):
        cr = self.canvas_rect
        mx, my = pygame.mouse.get_pos()
        in_canvas = cr.collidepoint(mx, my)

        if event.type == pygame.QUIT: pygame.quit(); sys.exit()

        elif event.type == pygame.KEYDOWN:
            ctrl = event.mod & pygame.KMOD_CTRL
            if ctrl:
                if event.key == pygame.K_s:  self.save()
                elif event.key == pygame.K_z: self.undo()
                elif event.key == pygame.K_y: self.redo()
                elif event.key == pygame.K_n: self.reset_map(); self.toast("New map")
                elif event.key == pygame.K_o: self.load('maps/default.json')
            else:
                ks = {pygame.K_1:1,pygame.K_2:2,pygame.K_3:3,pygame.K_4:4,pygame.K_5:5,
                      pygame.K_6:6,pygame.K_7:7,pygame.K_8:8,pygame.K_9:9}
                if event.key in ks: self.sel_tile = ks[event.key]
                elif event.key == pygame.K_g: self.show_grid = not self.show_grid
                elif event.key == pygame.K_TAB:
                    layers = ['ground','wall','object','light']
                    self.layer = layers[(layers.index(self.layer)+1)%len(layers)]
                elif event.key == pygame.K_e: self.tool='erase'
                elif event.key == pygame.K_p: self.tool='paint'
                elif event.key == pygame.K_f: self.tool='fill'
                elif event.key == pygame.K_i: self.tool='pick'

        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button in (1,3) and in_canvas:
                self.painting = True; self.paint_btn = event.button
                col, row = self.to_map(mx, my)
                self.apply_tool(col, row, event.button)
            elif event.button == 2 and in_canvas:
                self.dragging = True; self.drag_last = (mx, my)
            self._check_ui_click(mx, my, event.button)

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button in (1,3): self.painting = False
            if event.button == 2:     self.dragging = False

        elif event.type == pygame.MOUSEMOTION:
            if self.painting and in_canvas:
                col, row = self.to_map(mx, my)
                self.apply_tool(col, row, self.paint_btn)
            if self.dragging and self.drag_last:
                dx, dy = mx-self.drag_last[0], my-self.drag_last[1]
                self.cam_x -= dx / self.zoom
                self.cam_y -= dy / self.zoom
                self.drag_last = (mx, my)

        elif event.type == pygame.MOUSEWHEEL and in_canvas:
            old = self.zoom
            self.zoom = max(4, min(80, self.zoom + event.y * 2))
            # zoom towards mouse
            col, row = self.to_map(mx, my)
            self.cam_x = col - (mx - cr.x - cr.w//2) / self.zoom
            self.cam_y = row - (my - cr.y - cr.h//2) / self.zoom

        elif event.type == pygame.VIDEORESIZE:
            pass  # auto-handled

    def _check_ui_click(self, mx, my, btn):
        if btn != 1: return
        # Tile palette (left panel)
        for tid, td in TILES.items():
            r = self._tile_btn_rect(tid)
            if r and r.collidepoint(mx, my):
                self.sel_tile = tid; self.tool = 'paint'; self.layer='ground'
        # Tool buttons
        for tool, tr in self._tool_rects().items():
            if tr.collidepoint(mx, my): self.tool = tool
        # Right panel object buttons
        for oid, r in self._obj_rects().items():
            if r.collidepoint(mx, my):
                self.sel_obj = oid; self.tool='object'; self.layer='object'
        # Toolbar buttons
        for action, r in self._toolbar_rects().items():
            if r.collidepoint(mx, my):
                if action=='new':   self.reset_map(); self.toast("New map")
                elif action=='open': self.load('maps/default.json')
                elif action=='save': self.save()

    # ─── Drawing ──────────────────────────────────────────────────────
    def draw(self):
        w, h = self.screen.get_size()
        self.screen.fill(BG)
        self._draw_canvas()
        self._draw_left(h)
        self._draw_right(w, h)
        self._draw_toolbar(w)
        self._draw_statusbar(w, h)
        self._draw_minimap(w, h)
        self._draw_toast(w, h)
        pygame.display.flip()

    def _tile_btn_rect(self, tid):
        row_i = list(TILES.keys()).index(tid)
        x = 8; y = TOP_H + 52 + row_i * 38
        if y + 34 > self.screen.get_height() - BOT_H: return None
        return pygame.Rect(x, y, LEFT_W-16, 34)

    def _draw_left(self, h):
        panel_rect(self.screen, pygame.Rect(0,0,LEFT_W,h), PANEL, BORDER, 0)
        txt(self.screen, "TILES", LEFT_W//2, TOP_H+10, FONT_LG, ACCENT, center=True)
        txt(self.screen, "1-9 quick-select", LEFT_W//2, TOP_H+28, FONT_SM, MUTED, center=True)
        for tid, td in TILES.items():
            r = self._tile_btn_rect(tid)
            if not r: continue
            active = (tid == self.sel_tile)
            bg = ACCENT if active else HOVER
            panel_rect(self.screen, r, bg, BORDER)
            pygame.draw.rect(self.screen, td['color'], pygame.Rect(r.x+4, r.y+4, 26, 26), border_radius=4)
            txt(self.screen, td['name'], r.x+36, r.centery, FONT_MD, BG if active else TEXT, center=False)
            if active:
                pygame.draw.rect(self.screen, ACCENT, r, 2, border_radius=4)
        # Tool section
        ty = TOP_H + 52 + len(TILES)*38 + 6
        if ty + 30 < h - BOT_H:
            txt(self.screen, "TOOLS", LEFT_W//2, ty, FONT_LG, ACCENT, center=True)
            ty += 18
            tools = [('paint','✏ Paint','p'),('erase','🗑 Erase','e'),
                     ('fill','🪣 Fill','f'),('pick','🔍 Pick','i'),('object','🏠 Object',''),('light','💡 Light','')]
            for tid2, label, hotkey in tools:
                r = pygame.Rect(8, ty, LEFT_W-16, 22)
                if r.bottom > h - BOT_H: break
                panel_rect(self.screen, r, ACCENT if self.tool==tid2 else HOVER, BORDER)
                txt(self.screen, label, r.x+6, r.centery, FONT_SM,
                    BG if self.tool==tid2 else TEXT, center=False)
                ty += 26

    def _tool_rects(self):
        res = {}
        ty = TOP_H + 52 + len(TILES)*38 + 24
        for tid2, label, hotkey in [('paint','✏ Paint',''),('erase','🗑 Erase',''),
                                     ('fill','🪣 Fill',''),('pick','🔍 Pick',''),
                                     ('object','🏠 Object',''),('light','💡 Light','')]:
            res[tid2] = pygame.Rect(8, ty, LEFT_W-16, 22)
            ty += 26
        return res

    def _obj_rects(self):
        res = {}
        w, h = self.screen.get_size()
        x0 = w - RIGHT_W + 8
        y0 = TOP_H + 46
        for i, oid in enumerate(OBJECTS):
            r = pygame.Rect(x0, y0 + i*38, RIGHT_W-16, 34)
            if r.bottom < h - BOT_H:
                res[oid] = r
        return res

    def _draw_right(self, w, h):
        panel_rect(self.screen, pygame.Rect(w-RIGHT_W,0,RIGHT_W,h), PANEL, BORDER, 0)
        txt(self.screen, "OBJECTS", w-RIGHT_W//2-4, TOP_H+10, FONT_LG, ACCENT, center=True)
        for oid, r in self._obj_rects().items():
            od = OBJECTS[oid]
            active = (oid == self.sel_obj and self.tool == 'object')
            panel_rect(self.screen, r, ACCENT if active else HOVER, BORDER)
            pygame.draw.rect(self.screen, od['color'], pygame.Rect(r.x+4, r.y+4, 26, 26), border_radius=4)
            txt(self.screen, od['label'], r.x+36, r.centery, FONT_MD, BG if active else TEXT)
            if active: pygame.draw.rect(self.screen, ACCENT, r, 2, border_radius=4)

    def _toolbar_rects(self):
        rects = {}
        x = 8
        for label in ('new','open','save'):
            rects[label] = pygame.Rect(x, 6, 60, 30)
            x += 66
        return rects

    def _draw_toolbar(self, w):
        panel_rect(self.screen, pygame.Rect(0,0,w,TOP_H), PANEL, BORDER, 0)
        rects = self._toolbar_rects()
        LABELS = {'new':'New','open':'Open','save':'Save'}
        for k,r in rects.items():
            btn(self.screen, r, LABELS[k])
        x = 8 + 3*66 + 10
        txt(self.screen, f"  Layer: {self.layer.upper()}", x, 14, FONT_MD, ACCENT)
        txt(self.screen, f"  Tool: {self.tool}", x+130, 14, FONT_MD, TEXT)
        title = os.path.basename(self.file_path) if self.file_path else "Untitled"
        if self.dirty: title += " *"
        txt(self.screen, title, w//2, 14, FONT_LG, TEXT, center=True)
        txt(self.screen, "Ctrl+S Save  Ctrl+Z Undo  G Grid  TAB Layer", w-260, 14, FONT_SM, MUTED)

    def _draw_statusbar(self, w, h):
        r = pygame.Rect(0, h-BOT_H, w, BOT_H)
        panel_rect(self.screen, r, PANEL, BORDER, 0)
        mx, my = pygame.mouse.get_pos()
        col, row = self.to_map(mx, my)
        tid = self.tiles[row][col] if self.in_bounds(col, row) else -1
        tname = TILES.get(tid,{}).get('name','')
        nobj  = len(self.objects); nlt = len(self.lights)
        info  = (f"  Cell ({col},{row})  Tile: {tname}  |  "
                 f"Objects: {nobj}  Lights: {nlt}  |  "
                 f"Map: {self.map_w}×{self.map_h}  |  Zoom: {self.zoom}px")
        txt(self.screen, info, 4, h-BOT_H+6, FONT_HUD, MUTED)

    def _draw_canvas(self):
        cr = self.canvas_rect
        pygame.draw.rect(self.screen, (12,14,20), cr)
        z = self.zoom

        # Tiles
        for row in range(self.map_h):
            for col in range(self.map_w):
                sx, sy = self.to_screen(col, row)
                if sx+z < cr.x or sx > cr.right or sy+z < cr.y or sy > cr.bottom:
                    continue
                tid = self.tiles[row][col]
                c = TILES.get(tid, TILES[0])['color']
                pygame.draw.rect(self.screen, c, (sx, sy, z, z))
                # Wall overlay
                if self.walls[row][col]:
                    s = pygame.Surface((z, z), pygame.SRCALPHA)
                    s.fill((40,40,60,180))
                    self.screen.blit(s, (sx, sy))

        # Objects
        for obj in self.objects:
            sx, sy = self.to_screen(obj['x'], obj['y'])
            od = OBJECTS.get(obj['type'], {'color':(200,200,200)})
            r = max(3, z//3)
            pygame.draw.circle(self.screen, od['color'], (sx+z//2, sy+z//2), r)
            pygame.draw.circle(self.screen, (255,255,255), (sx+z//2, sy+z//2), r, 1)

        # Lights
        for ld in self.lights:
            sx, sy = self.to_screen(ld['x'], ld['y'])
            c = tuple(ld.get('color',[255,230,160]))
            r = max(3, z//3)
            # glow
            s = pygame.Surface((r*4,r*4), pygame.SRCALPHA)
            pygame.draw.circle(s, (*c,60), (r*2,r*2), r*2)
            self.screen.blit(s, (sx+z//2-r*2, sy+z//2-r*2))
            pygame.draw.circle(self.screen, c, (sx+z//2, sy+z//2), r)

        # Spawn
        sx, sy = self.to_screen(self.spawn['x'], self.spawn['y'])
        pygame.draw.circle(self.screen, (0,220,100), (sx+z//2, sy+z//2), max(4,z//2), 2)

        # Grid
        if self.show_grid and z >= 8:
            gc = (30,35,48)
            for row in range(self.map_h+1):
                sx0,sy0 = self.to_screen(0, row); sxe,_ = self.to_screen(self.map_w, row)
                if cr.y <= sy0 <= cr.bottom:
                    pygame.draw.line(self.screen, gc, (max(cr.x,sx0),sy0),(min(cr.right,sxe),sy0))
            for col in range(self.map_w+1):
                sx0,sy0 = self.to_screen(col, 0); _,sye = self.to_screen(col, self.map_h)
                if cr.x <= sx0 <= cr.right:
                    pygame.draw.line(self.screen, gc, (sx0,max(cr.y,sy0)),(sx0,min(cr.bottom,sye)))

        # Canvas border
        pygame.draw.rect(self.screen, BORDER, cr, 1)

    def _draw_minimap(self, w, h):
        ms = MINI_SZ
        mr = pygame.Rect(LEFT_W+8, h-BOT_H-ms-8, ms, ms)
        pygame.draw.rect(self.screen, (10,12,18), mr)
        pygame.draw.rect(self.screen, BORDER, mr, 1)

        sx = ms / self.map_w; sy = ms / self.map_h
        for row in range(self.map_h):
            for col in range(self.map_w):
                tid = self.tiles[row][col]
                c = TILES.get(tid, TILES[0])['color']
                px = mr.x + int(col*sx); py = mr.y + int(row*sy)
                pw = max(1,int(sx)); ph = max(1,int(sy))
                pygame.draw.rect(self.screen, c, (px,py,pw,ph))
        for obj in self.objects:
            px = mr.x + int(obj['x']*sx); py = mr.y + int(obj['y']*sy)
            od = OBJECTS.get(obj['type'],{'color':(200,200,200)})
            pygame.draw.rect(self.screen, od['color'], (px,py,2,2))
        # Viewport box
        cr = self.canvas_rect
        tlx,tly = self.to_map(cr.x, cr.y); brx,bry = self.to_map(cr.right, cr.bottom)
        vr = pygame.Rect(
            mr.x + int(tlx*sx), mr.y + int(tly*sy),
            int((brx-tlx)*sx), int((bry-tly)*sy)
        )
        pygame.draw.rect(self.screen, ACCENT, vr, 1)
        txt(self.screen, "MINIMAP", mr.x+2, mr.y-14, FONT_SM, MUTED)

    def _draw_toast(self, w, h):
        if not self.toast_msg: return
        if pygame.time.get_ticks() > self.toast_t: self.toast_msg=''; return
        s = FONT_LG.render(self.toast_msg, True, BG)
        pw, ph = s.get_width()+24, s.get_height()+12
        r = pygame.Rect(w//2-pw//2, 60, pw, ph)
        panel_rect(self.screen, r, ACCENT, None, 8)
        self.screen.blit(s, (r.x+12, r.y+6))

    # ─── Main loop ────────────────────────────────────────────────────
    def run(self):
        self.load('maps/default.json')
        while True:
            for event in pygame.event.get():
                self.handle(event)
            self.draw()
            self.clock.tick(FPS)


if __name__ == '__main__':
    WorldBuilder().run()
