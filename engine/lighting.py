"""
Lighting Engine  –  manages day/night cycle, point lights, torch flicker, flashlight.
Used by game.py (Ursina-based).
"""
from ursina import *
import math, random

# Helper: Ursina color.rgb() expects 0-1 floats, not 0-255 ints
def _rgb(r, g, b):    return Color(r/255, g/255, b/255, 1)
def _rgba(r, g, b, a): return Color(r/255, g/255, b/255, a/255)


class LightingEngine:
    def __init__(self, map_data: dict):
        self.map_data  = map_data
        self.day_time  = 0.35       # 0=midnight  0.5=noon
        self.day_speed = 1 / 200   # full cycle ~3 min
        self._torch_lights: list   = []
        self._flashlight           = None
        self._flashlight_on        = False

        # Ambient
        self.ambient = AmbientLight(color=_rgba(80, 80, 100, 255))

        # Directional sun
        self.sun = DirectionalLight(shadows=True)
        self.sun.look_at(Vec3(1, -1, 1))

        ts = map_data.get('tile_size', 2.0)

        # Point lights from objects (torches etc.)
        for obj in map_data.get('objects', []):
            ld = obj.get('light')
            if not ld:
                continue
            c = ld.get('color', [255, 160, 60])
            pl = PointLight(
                position=Vec3(obj['x'] * ts, 1.6, obj['y'] * ts),
                color=_rgba(*c, 255),
            )
            pl.intensity = 2.0
            self._torch_lights.append({'light': pl, 'phase': random.uniform(0, math.pi * 2)})

        # Extra named lights
        for ld in map_data.get('lights', []):
            c = ld.get('color', [255, 240, 200])
            pl = PointLight(
                position=Vec3(ld['x'] * ts, ld.get('height', 2.0), ld['y'] * ts),
                color=_rgba(*c, 255),
            )
            pl.intensity = ld.get('intensity', 1.5)

    # ------------------------------------------------------------------
    def attach_flashlight(self, parent_entity):
        self._flashlight = SpotLight(parent=parent_entity, shadows=False)
        self._flashlight.intensity = 0
        return self._flashlight

    def toggle_flashlight(self):
        self._flashlight_on = not self._flashlight_on
        if self._flashlight:
            self._flashlight.intensity = 60 if self._flashlight_on else 0

    # ------------------------------------------------------------------
    def set_day_time(self, t: float):
        self.day_time = t % 1.0

    def toggle_day_night(self):
        self.day_time = 0.0 if self.day_time > 0.25 else 0.35

    # ------------------------------------------------------------------
    def get_time_label(self) -> str:
        hr = int(((self.day_time + 0.25) % 1) * 24)
        if hr < 5:   return "Night"
        if hr < 8:   return "Dawn"
        if hr < 12:  return "Morning"
        if hr < 17:  return "Afternoon"
        if hr < 20:  return "Dusk"
        return "Night"

    # ------------------------------------------------------------------
    def update(self, dt: float):
        self.day_time = (self.day_time + self.day_speed * dt) % 1.0
        elev = math.sin(self.day_time * math.pi * 2)   # -1 .. +1

        # Rotate sun across the sky
        self.sun.rotation_y = self.day_time * 360
        self.sun.rotation_x = 45 - elev * 45
        self.sun.color      = color.white

        if elev > 0:
            t = elev
            self.sun.intensity = t * 1.8
            # Balanced ambient
            r = int(60 + 80 * t)
            g = int(60 + 80 * t)
            b = int(70 + 70 * t)
            window.fog_color = _rgb(int(100 + 60*t), int(160 + 46*t), int(170 + 50*t))
        else:
            self.sun.intensity = 0
            r, g, b = 15, 15, 30
            window.fog_color = _rgb(10, 10, 30)

        self.ambient.color = _rgba(r, g, b, 255)

        # Torch flicker
        t = time.time()
        for td in self._torch_lights:
            flicker = 0.75 + 0.25 * math.sin(t * 9.1 + td['phase']) * math.sin(t * 3.9 + td['phase'])
            td['light'].intensity = 2.0 * flicker
