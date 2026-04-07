"""
Audio Engine  –  spatial SFX, music tracks, audio-zone triggering.
Uses pygame.mixer (installed alongside pygame-ce).
"""
import math, os, threading
try:
    import pygame
    pygame.mixer.init(frequency=44100, size=-16, channels=2, buffer=512)
    pygame.mixer.set_num_channels(32)
    _mixer_ok = True
except Exception as e:
    print(f"[Audio] pygame.mixer init failed: {e}")
    _mixer_ok = False


class AudioEngine:
    MAX_DIST = 24.0   # units at which sound is silent

    def __init__(self, map_data: dict = None):
        self.map_data      = map_data or {}
        self._sfx: dict    = {}          # name -> pygame.mixer.Sound
        self._music_vol    = 0.65
        self._sfx_vol      = 0.90
        self._current_track= None
        self._current_zone = None
        self._zones        = self.map_data.get('audio_zones', [])
        self._ts           = self.map_data.get('tile_size', 2.0)
        self.player_pos    = (0, 0, 0)

    # ── SFX ──────────────────────────────────────────────────────────
    def load_sfx(self, name: str, path: str):
        if not _mixer_ok: return
        if os.path.exists(path):
            self._sfx[name] = pygame.mixer.Sound(path)
        else:
            print(f"[Audio] Missing SFX: {path}")

    def play_sfx(self, name: str, world_pos=None, loop: bool = False):
        if not _mixer_ok or name not in self._sfx: return None
        snd = self._sfx[name]
        vol = self._sfx_vol
        if world_pos is not None:
            dx = world_pos[0] - self.player_pos[0]
            dz = world_pos[2] - self.player_pos[2]
            dist = math.sqrt(dx*dx + dz*dz)
            vol *= max(0.0, 1.0 - dist / self.MAX_DIST)
        snd.set_volume(vol)
        return snd.play(-1 if loop else 0)

    def stop_sfx(self, name: str):
        if name in self._sfx:
            self._sfx[name].stop()

    # ── MUSIC ─────────────────────────────────────────────────────────
    def play_music(self, path: str, fade_ms: int = 1500):
        if not _mixer_ok: return
        if path == self._current_track: return
        if os.path.exists(path):
            pygame.mixer.music.fadeout(fade_ms // 2)
            pygame.time.delay(max(0, fade_ms // 2))
            try:
                pygame.mixer.music.load(path)
                pygame.mixer.music.set_volume(self._music_vol)
                pygame.mixer.music.play(-1, fade_ms=fade_ms // 2)
                self._current_track = path
            except Exception as e:
                print(f"[Audio] Music load error: {e}")
        else:
            self.stop_music(fade_ms)

    def stop_music(self, fade_ms: int = 1500):
        if not _mixer_ok: return
        pygame.mixer.music.fadeout(fade_ms)
        self._current_track = None

    def set_music_volume(self, v: float):
        self._music_vol = max(0.0, min(1.0, v))
        if _mixer_ok: pygame.mixer.music.set_volume(self._music_vol)

    def set_sfx_volume(self, v: float):
        self._sfx_vol = max(0.0, min(1.0, v))

    # ── PER-FRAME UPDATE ─────────────────────────────────────────────
    def update(self, player_pos):
        """Call once per frame with the player's world position."""
        if hasattr(player_pos, 'x'):
            self.player_pos = (player_pos.x, player_pos.y, player_pos.z)
        else:
            self.player_pos = tuple(player_pos)

        px = self.player_pos[0] / self._ts
        pz = self.player_pos[2] / self._ts

        active = None
        for zone in self._zones:
            b = zone['bounds']
            if b['x'] <= px <= b['x'] + b['w'] and b['y'] <= pz <= b['y'] + b['h']:
                active = zone
                break

        if active != self._current_zone:
            self._current_zone = active
            track = f"assets/audio/{active['track']}" if active and 'track' in active else None
            if track:
                self.play_music(track)
            else:
                self.stop_music()

    def cleanup(self):
        if _mixer_ok:
            pygame.mixer.quit()
