"""Run once to generate maps/default.json"""
import json, random, os

random.seed(42)
W, H = 40, 40

tiles = []
walls = []

for row in range(H):
    tr, wr = [], []
    for col in range(W):
        if row < 3:                        t = 5  # water
        elif row < 5:                      t = 4  # sand
        elif row > H-6:                    t = 7  # snow
        elif col < 3 or col > W-4:         t = 2  # stone border
        else:                              t = 1  # grass
        # random stone patches
        if t == 1 and random.random() < 0.04:
            t = 6  # dirt
        tr.append(t)
        wr.append(0)
    tiles.append(tr)
    walls.append(wr)

objects = []
# Trees (all 6 types)
ALL_TREES = ["tree_pine","tree_oak","tree_birch","tree_willow","tree_maple","tree_dead"]
for _ in range(50):
    x, y = random.randint(5, W-6), random.randint(6, H-10)
    if tiles[y][x] == 1:
        objects.append({"type": random.choice(ALL_TREES), "x": x, "y": y})
# Bushes
for _ in range(20):
    x, y = random.randint(5, W-6), random.randint(6, H-10)
    if tiles[y][x] == 1:
        objects.append({"type": "bush", "x": x, "y": y})
# Rocks
for _ in range(18):
    x, y = random.randint(4, W-5), random.randint(5, H-6)
    if tiles[y][x] in (1, 6):
        objects.append({"type": "rock", "x": x, "y": y})
# Torches
for pos in [(20,20),(12,25),(28,15),(10,12),(30,28)]:
    objects.append({"type":"torch","x":pos[0],"y":pos[1],
                    "light":{"color":[255,160,60],"radius":6}})
# Campfires
for pos in [(21,21),(15,18),(25,25)]:
    objects.append({"type":"fire","x":pos[0],"y":pos[1],
                    "light":{"color":[255,120,30],"radius":10}})
# Cabin
objects.append({"type":"cabin","x":22,"y":22})
# Spawn
objects.append({"type":"spawn","x":20,"y":20})

data = {
    "name": "Default World",
    "width": W, "height": H, "tile_size": 2.0,
    "tiles": tiles, "walls": walls, "objects": objects,
    "lights": [],
    "audio_zones": [
        {"id":"water","bounds":{"x":0,"y":0,"w":40,"h":5},"track":"water_ambient.ogg"},
        {"id":"forest","bounds":{"x":0,"y":5,"w":40,"h":35},"track":"forest_ambient.ogg"}
    ],
    "spawn": {"x": 20, "y": 20},
    "sky_color": [135, 206, 235]
}

os.makedirs("maps", exist_ok=True)
with open("maps/default.json", "w") as f:
    json.dump(data, f, indent=2)
print("Generated maps/default.json")
