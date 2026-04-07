# Map_Game (World Explorer)

A hybrid 3D world project with:

- A **Python/Ursina** first-person game client
- A **Pygame** world builder/editor
- A **Python WebSocket** multiplayer server
- A **browser-based Three.js** world explorer

This repository contains both gameplay code and world-authoring tools in one place.

## Features

- First-person movement with sprint, jump, and mouse look
- Day/night toggle and flashlight controls
- Tile-based world data in JSON (`maps/default.json`)
- Visual world editor for tiles, walls, objects, lights, and zones
- Multiplayer position/chat relay server (WebSocket)
- Browser renderer with modern Three.js pipeline

## Requirements

- Python 3.10+ (3.12 recommended)
- `pip` for Python dependencies
- A modern browser (Chrome/Edge/Firefox) for the web explorer

## Setup

From the project root:

```bash
python -m pip install --upgrade pip
python -m pip install ursina pygame websockets
```

## Run Options

### 1) Desktop launcher (recommended)

```bash
python launcher.py
```

The launcher can start:
- Game client (`game.py`)
- World builder (`tools/world_builder.py`)
- Multiplayer server (`server/server.py`)
- Map generator (`generate_map.py`)

### 2) Run components directly

Game:

```bash
python game.py
```

World builder:

```bash
python tools/world_builder.py
```

Multiplayer server:

```bash
python server/server.py
```

Regenerate default map:

```bash
python generate_map.py
```

### 3) Browser explorer (Three.js)

Serve the repo root with a local HTTP server:

```bash
python -m http.server 8000
```

Then open:

- `http://localhost:8000/index.html`

## Controls

### In-game (Python/Ursina)

- `W A S D` move
- `Mouse` look
- `Space` jump
- `Shift` sprint
- `F` flashlight
- `N` day/night toggle
- `Esc` quit game

### World builder (Pygame)

- Left click paint/place
- Right click erase
- Middle mouse drag pan
- Mouse wheel zoom
- `Ctrl+S` save, `Ctrl+O` open, `Ctrl+N` new
- `Ctrl+Z`/`Ctrl+Y` undo/redo
- `Tab` cycle layer
- `1-9` quick-select tile

## Project Structure

- `game.py` - desktop 3D game client (Ursina)
- `launcher.py` - UI launcher for local tools/processes
- `tools/world_builder.py` - visual map editor
- `server/server.py` - multiplayer WebSocket server
- `generate_map.py` - default map generator
- `maps/` - world JSON data
- `textures/` - terrain/fire textures
- `engine/` - lighting/audio/network modules
- `index.html`, `style.css`, `world.js` - browser explorer

## Notes

- The current server is a relay for player data and chat; client networking is scaffolded in the codebase.
- Keep large binary assets in version control only when needed for runtime content.

