"""
launcher.py  –  World Explorer Game Launcher
Starts the game, world builder, and multiplayer server from one place.
"""
import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import subprocess, sys, os, threading, queue, time, webbrowser

PYTHON = sys.executable
CWD    = os.path.dirname(os.path.abspath(__file__))

# ── Colour palette ────────────────────────────────────────────────────
BG       = "#0d1117"
PANEL    = "#161b22"
BORDER   = "#30363d"
ACCENT   = "#00f5d4"
ACCENT2  = "#7b2fff"
TEXT     = "#e6edf3"
MUTED    = "#6e7681"
SUCCESS  = "#3fb950"
DANGER   = "#f85149"
WARN     = "#e3b341"
BTN_HOV  = "#1f2937"

FONT_TIT  = ("Segoe UI", 22, "bold")
FONT_HEAD = ("Segoe UI", 13, "bold")
FONT_BODY = ("Segoe UI", 11)
FONT_MONO = ("Consolas", 10)
FONT_SMALL= ("Segoe UI", 9)


class ProcessCard(tk.Frame):
    """A card that manages one subprocess (start / stop / log)."""

    def __init__(self, parent, title: str, description: str,
                 cmd: list, icon: str = "▶", color: str = ACCENT, **kw):
        super().__init__(parent, bg=PANEL, **kw)
        self.cmd   = cmd
        self.proc  = None
        self.color = color
        self._q    = queue.Queue()

        self.configure(highlightbackground=BORDER, highlightthickness=1)

        # ── Header row ───────────────────────────────────────────────
        hdr = tk.Frame(self, bg=PANEL)
        hdr.pack(fill="x", padx=16, pady=(14, 4))

        icon_lbl = tk.Label(hdr, text=icon, font=("Segoe UI", 20),
                            bg=PANEL, fg=color)
        icon_lbl.pack(side="left", padx=(0, 10))

        titles = tk.Frame(hdr, bg=PANEL)
        titles.pack(side="left", fill="x", expand=True)
        tk.Label(titles, text=title, font=FONT_HEAD,
                 bg=PANEL, fg=TEXT, anchor="w").pack(anchor="w")
        tk.Label(titles, text=description, font=FONT_SMALL,
                 bg=PANEL, fg=MUTED, anchor="w").pack(anchor="w")

        self.status_dot = tk.Label(hdr, text="●", font=("Segoe UI", 14),
                                   bg=PANEL, fg=MUTED)
        self.status_dot.pack(side="right", padx=(0, 4))
        self.status_lbl = tk.Label(hdr, text="Stopped", font=FONT_SMALL,
                                   bg=PANEL, fg=MUTED, width=8, anchor="e")
        self.status_lbl.pack(side="right")

        # ── Buttons ──────────────────────────────────────────────────
        btns = tk.Frame(self, bg=PANEL)
        btns.pack(fill="x", padx=16, pady=4)

        self.start_btn = self._mk_btn(btns, "▶  Start",  self.start, color)
        self.start_btn.pack(side="left", padx=(0, 8))
        self.stop_btn  = self._mk_btn(btns, "■  Stop",   self.stop,  DANGER)
        self.stop_btn.pack(side="left")
        self.stop_btn.configure(state="disabled")

        # ── Log box ──────────────────────────────────────────────────
        log_frame = tk.Frame(self, bg=BORDER, height=1)
        log_frame.pack(fill="x", padx=16, pady=(6, 2))

        self.log = tk.Text(self, height=5, font=FONT_MONO, bg="#0a0e15",
                           fg=MUTED, insertbackground=TEXT, relief="flat",
                           state="disabled", wrap="word")
        self.log.pack(fill="x", padx=16, pady=(2, 14))
        self.log.tag_config("ok",   foreground=SUCCESS)
        self.log.tag_config("err",  foreground=DANGER)
        self.log.tag_config("info", foreground=color)

        self._poll()

    # ── Helpers ───────────────────────────────────────────────────────
    def _mk_btn(self, parent, label, cmd, col):
        b = tk.Button(parent, text=label, command=cmd,
                      font=FONT_SMALL, bg=col, fg=BG,
                      activebackground=col, activeforeground=BG,
                      relief="flat", padx=14, pady=5, cursor="hand2",
                      bd=0)
        b.bind("<Enter>", lambda e: b.configure(bg=self._lighten(col)))
        b.bind("<Leave>", lambda e: b.configure(bg=col))
        return b

    def _lighten(self, hex_col):
        r,g,b = int(hex_col[1:3],16), int(hex_col[3:5],16), int(hex_col[5:7],16)
        r,g,b = min(255,r+30), min(255,g+30), min(255,b+30)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _append(self, text, tag=""):
        self.log.configure(state="normal")
        self.log.insert("end", text, tag)
        self.log.see("end")
        self.log.configure(state="disabled")

    # ── Subprocess ────────────────────────────────────────────────────
    def start(self):
        if self.proc and self.proc.poll() is None:
            return
        self._append(f"[{time.strftime('%H:%M:%S')}] Starting...\n", "info")
        try:
            self.proc = subprocess.Popen(
                self.cmd, cwd=CWD,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1,
            )
        except FileNotFoundError as e:
            self._append(f"Error: {e}\n", "err")
            return
        self._set_running(True)
        threading.Thread(target=self._read_output, daemon=True).start()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            self._append(f"[{time.strftime('%H:%M:%S')}] Stopped.\n", "err")
        self._set_running(False)

    def _read_output(self):
        for line in self.proc.stdout:
            self._q.put(line)
        self._q.put(None)   # sentinel

    def _poll(self):
        try:
            while True:
                line = self._q.get_nowait()
                if line is None:
                    self._set_running(False)
                    self._append(f"[{time.strftime('%H:%M:%S')}] Process exited.\n", "err")
                    break
                tag = "err" if ("error" in line.lower() or "traceback" in line.lower()) else ""
                self._append(line, tag)
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _set_running(self, running: bool):
        if running:
            self.status_dot.configure(fg=SUCCESS)
            self.status_lbl.configure(text="Running", fg=SUCCESS)
            self.start_btn.configure(state="disabled")
            self.stop_btn.configure(state="normal")
        else:
            self.status_dot.configure(fg=MUTED)
            self.status_lbl.configure(text="Stopped", fg=MUTED)
            self.start_btn.configure(state="normal")
            self.stop_btn.configure(state="disabled")

    def is_running(self):
        return self.proc is not None and self.proc.poll() is None


# ── Main launcher window ───────────────────────────────────────────────
class Launcher(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("World Explorer  –  Launcher")
        self.configure(bg=BG)
        self.resizable(True, True)
        self.minsize(720, 640)
        self._center(820, 760)
        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _center(self, w, h):
        sw = self.winfo_screenwidth(); sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

    # ── UI ────────────────────────────────────────────────────────────
    def _build(self):
        # Header
        hdr = tk.Frame(self, bg=BG)
        hdr.pack(fill="x", padx=28, pady=(24, 6))

        tk.Label(hdr, text="WORLD EXPLORER", font=FONT_TIT,
                 bg=BG, fg=ACCENT).pack(side="left")

        ver = tk.Label(hdr, text="v0.1  alpha", font=FONT_SMALL,
                       bg=BG, fg=MUTED)
        ver.pack(side="left", padx=12, pady=6)

        # Quick-start bar
        qbar = tk.Frame(self, bg=PANEL,
                        highlightbackground=BORDER, highlightthickness=1)
        qbar.pack(fill="x", padx=28, pady=(0, 10))

        tk.Label(qbar, text="  Quick start:", font=FONT_SMALL,
                 bg=PANEL, fg=MUTED).pack(side="left", padx=4, pady=8)

        qs_btn = tk.Button(qbar, text="▶  Launch Game + Server",
                           command=self._quick_start,
                           font=FONT_SMALL, bg=ACCENT2, fg=TEXT,
                           activebackground=ACCENT, activeforeground=BG,
                           relief="flat", padx=16, pady=6, cursor="hand2", bd=0)
        qs_btn.pack(side="left", padx=8, pady=6)

        stop_all = tk.Button(qbar, text="■  Stop All",
                             command=self._stop_all,
                             font=FONT_SMALL, bg=DANGER, fg=BG,
                             activebackground=DANGER, activeforeground=BG,
                             relief="flat", padx=16, pady=6, cursor="hand2", bd=0)
        stop_all.pack(side="left", padx=4, pady=6)

        browser_btn = tk.Button(qbar, text="🌐  Launch Browser Explorer",
                                command=self._launch_browser,
                                font=FONT_SMALL, bg=ACCENT, fg=BG,
                                activebackground=ACCENT, activeforeground=BG,
                                relief="flat", padx=16, pady=6, cursor="hand2", bd=0)
        browser_btn.pack(side="left", padx=8, pady=6)

        # Scrollable card area
        canvas_frame = tk.Frame(self, bg=BG)
        canvas_frame.pack(fill="both", expand=True, padx=28)

        scroll_canvas = tk.Canvas(canvas_frame, bg=BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(canvas_frame, orient="vertical",
                                  command=scroll_canvas.yview)
        scroll_canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        scroll_canvas.pack(side="left", fill="both", expand=True)

        inner = tk.Frame(scroll_canvas, bg=BG)
        scroll_canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>",
                   lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
        scroll_canvas.bind("<MouseWheel>",
                           lambda e: scroll_canvas.yview_scroll(-1*(e.delta//120), "units"))

        # ── Process cards ─────────────────────────────────────────────
        self.game_card = ProcessCard(
            inner,
            title       = "First-Person Game",
            description = "Walk around your world in 3D  ·  WASD + Mouse",
            cmd         = [PYTHON, "game.py"],
            icon        = "🎮",
            color       = ACCENT,
        )
        self.game_card.pack(fill="x", pady=(0, 10))

        self.builder_card = ProcessCard(
            inner,
            title       = "World Builder",
            description = "Visual map editor  ·  paint tiles · place objects · export JSON",
            cmd         = [PYTHON, "tools/world_builder.py"],
            icon        = "🗺",
            color       = WARN,
        )
        self.builder_card.pack(fill="x", pady=(0, 10))

        self.server_card = ProcessCard(
            inner,
            title       = "Multiplayer Server",
            description = "WebSocket game server  ·  listens on ws://0.0.0.0:8765",
            cmd         = [PYTHON, "server/server.py"],
            icon        = "🌐",
            color       = ACCENT2,
        )
        self.server_card.pack(fill="x", pady=(0, 10))

        self.map_card = ProcessCard(
            inner,
            title       = "Generate Default Map",
            description = "Re-create maps/default.json from scratch",
            cmd         = [PYTHON, "generate_map.py"],
            icon        = "⚙",
            color       = SUCCESS,
        )
        self.map_card.pack(fill="x", pady=(0, 10))

        # ── Footer ────────────────────────────────────────────────────
        foot = tk.Frame(self, bg=PANEL,
                        highlightbackground=BORDER, highlightthickness=1)
        foot.pack(fill="x", padx=28, pady=(6, 16))

        self._clock_lbl = tk.Label(foot, text="", font=FONT_MONO,
                                   bg=PANEL, fg=MUTED)
        self._clock_lbl.pack(side="left", padx=12, pady=6)

        tk.Label(foot, text="ESC  ·  Alt+F4  to quit", font=FONT_SMALL,
                 bg=PANEL, fg=MUTED).pack(side="right", padx=12, pady=6)

        self.bind("<Escape>", lambda e: self._on_close())
        self._tick()

    # ── Actions ───────────────────────────────────────────────────────
    def _quick_start(self):
        self.server_card.start()
        self.after(800, self.game_card.start)

    def _launch_browser(self):
        webbrowser.open("http://localhost:8000")

    def _stop_all(self):
        for card in (self.game_card, self.builder_card,
                     self.server_card, self.map_card):
            card.stop()

    def _tick(self):
        running = sum(1 for c in (self.game_card, self.builder_card,
                                   self.server_card, self.map_card)
                      if c.is_running())
        self._clock_lbl.configure(
            text=f"  {time.strftime('%H:%M:%S')}   ·   {running} process(es) running"
        )
        self.after(1000, self._tick)

    def _on_close(self):
        any_running = any(c.is_running() for c in (
            self.game_card, self.builder_card, self.server_card, self.map_card))
        if any_running:
            if messagebox.askyesno("Quit", "Stop all running processes and quit?"):
                self._stop_all()
                self.after(600, self.destroy)
        else:
            self.destroy()


if __name__ == "__main__":
    # Style ttk scrollbar
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("Vertical.TScrollbar",
                    background=PANEL, troughcolor=BG,
                    arrowcolor=MUTED, bordercolor=BORDER)

    Launcher().mainloop()
