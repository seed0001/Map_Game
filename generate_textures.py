"""Generate realistic terrain textures for the game."""
from PIL import Image, ImageDraw, ImageFilter
import random, math, os

random.seed(99)
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures', 'terrain')
os.makedirs(OUT, exist_ok=True)
SZ = 256  # texture resolution


def noise_layer(w, h, scale=8):
    """Create a simple value-noise grid and interpolate."""
    gw, gh = max(2, w // scale), max(2, h // scale)
    grid = [[random.random() for _ in range(gw + 1)] for _ in range(gh + 1)]
    img = Image.new('L', (w, h))
    px = img.load()
    for y in range(h):
        for x in range(w):
            gx = x / scale
            gy = y / scale
            ix, iy = int(gx) % gw, int(gy) % gh
            fx, fy = gx - int(gx), gy - int(gy)
            fx = fx * fx * (3 - 2 * fx)  # smoothstep
            fy = fy * fy * (3 - 2 * fy)
            a = grid[iy][ix] * (1 - fx) + grid[iy][(ix + 1) % (gw + 1)] * fx
            b = grid[(iy + 1) % (gh + 1)][ix] * (1 - fx) + grid[(iy + 1) % (gh + 1)][(ix + 1) % (gw + 1)] * fx
            v = a * (1 - fy) + b * fy
            px[x, y] = int(v * 255)
    return img


def make_grass():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 16)
    n2 = noise_layer(SZ, SZ, 6)
    n3 = noise_layer(SZ, SZ, 3)
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    for y in range(SZ):
        for x in range(SZ):
            v1 = p1[x, y] / 255.0
            v2 = p2[x, y] / 255.0
            v3 = p3[x, y] / 255.0
            v = v1 * 0.5 + v2 * 0.3 + v3 * 0.2
            r = int(30 + v * 55)
            g = int(90 + v * 90)
            b = int(10 + v * 30)
            # blade highlights
            if random.random() < 0.03:
                r = min(255, r + 20)
                g = min(255, g + 35)
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'grass.png'))
    print("  grass.png")


def make_dirt():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 12)
    n2 = noise_layer(SZ, SZ, 4)
    n3 = noise_layer(SZ, SZ, 2)
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.45 + p2[x, y] / 255 * 0.35 + p3[x, y] / 255 * 0.2
            r = int(75 + v * 65)
            g = int(50 + v * 40)
            b = int(20 + v * 25)
            # pebble spots
            if random.random() < 0.015:
                r = min(255, r + 30)
                g = min(255, g + 25)
                b = min(255, b + 20)
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'dirt.png'))
    print("  dirt.png")


def make_sand():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 10)
    n2 = noise_layer(SZ, SZ, 3)
    p1, p2 = n1.load(), n2.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.6 + p2[x, y] / 255 * 0.4
            r = int(180 + v * 50)
            g = int(165 + v * 40)
            b = int(110 + v * 35)
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'sand.png'))
    print("  sand.png")


def make_stone():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 20)
    n2 = noise_layer(SZ, SZ, 6)
    n3 = noise_layer(SZ, SZ, 2)
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.4 + p2[x, y] / 255 * 0.35 + p3[x, y] / 255 * 0.25
            base = int(95 + v * 70)
            r = base
            g = base - 2
            b = base + 3
            # crack lines
            if p3[x, y] < 30:
                r, g, b = r - 20, g - 18, b - 15
            px[x, y] = (max(0, r), max(0, g), max(0, b))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'stone.png'))
    print("  stone.png")


def make_snow():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 14)
    n2 = noise_layer(SZ, SZ, 4)
    p1, p2 = n1.load(), n2.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.6 + p2[x, y] / 255 * 0.4
            r = int(210 + v * 40)
            g = int(215 + v * 38)
            b = int(230 + v * 25)
            # sparkle
            if random.random() < 0.005:
                r, g, b = 255, 255, 255
            px[x, y] = (min(255, r), min(255, g), min(255, b))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'snow.png'))
    print("  snow.png")


def make_water():
    """Generate a translucent water texture with caustic-like patterns."""
    img = Image.new('RGBA', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 18)
    n2 = noise_layer(SZ, SZ, 7)
    n3 = noise_layer(SZ, SZ, 3)
    p1, p2, p3 = n1.load(), n2.load(), n3.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.4 + p2[x, y] / 255 * 0.35 + p3[x, y] / 255 * 0.25
            # caustic shimmer
            cx = math.sin(x * 0.12 + v * 6) * 0.5 + 0.5
            cy = math.sin(y * 0.10 + v * 5) * 0.5 + 0.5
            shimmer = (cx * cy) * 0.4
            r = int(15 + (v + shimmer) * 60)
            g = int(80 + (v + shimmer) * 100)
            b = int(130 + (v + shimmer) * 80)
            a = int(100 + v * 60)  # semi-transparent
            px[x, y] = (min(255, r), min(255, g), min(255, b), min(255, a))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'water.png'))
    print("  water.png")


def make_wood():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 24)
    n2 = noise_layer(SZ, SZ, 4)
    p1, p2 = n1.load(), n2.load()
    for y in range(SZ):
        for x in range(SZ):
            # wood grain bands
            grain = math.sin(y * 0.3 + p1[x, y] / 255 * 3) * 0.5 + 0.5
            v = grain * 0.6 + p2[x, y] / 255 * 0.4
            r = int(100 + v * 55)
            g = int(60 + v * 40)
            b = int(20 + v * 25)
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'wood.png'))
    print("  wood.png")


def make_lava():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 12)
    n2 = noise_layer(SZ, SZ, 4)
    p1, p2 = n1.load(), n2.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.55 + p2[x, y] / 255 * 0.45
            r = int(160 + v * 95)
            g = int(30 + v * 80)
            b = int(0 + v * 20)
            # bright veins
            if v > 0.75:
                r, g, b = min(255, r + 40), min(255, g + 50), min(255, b + 10)
            px[x, y] = (min(255, r), min(255, g), min(255, b))
    img = img.filter(ImageFilter.GaussianBlur(1))
    img.save(os.path.join(OUT, 'lava.png'))
    print("  lava.png")


def make_wall():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    draw = ImageDraw.Draw(img)
    n1 = noise_layer(SZ, SZ, 8)
    p1 = n1.load()
    # Brick pattern base
    bh, bw = 32, 64
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255
            row = y // bh
            off_x = (bw // 2) if (row % 2) else 0
            lx = (x + off_x) % bw
            ly = y % bh
            # mortar lines (gaps between bricks)
            if lx < 2 or ly < 2:
                r, g, b = int(40 + v * 20), int(42 + v * 20), int(48 + v * 15)
            else:
                r = int(50 + v * 30)
                g = int(52 + v * 28)
                b = int(58 + v * 22)
            px[x, y] = (r, g, b)
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'wall.png'))
    print("  wall.png")


def make_seabed():
    img = Image.new('RGB', (SZ, SZ))
    px = img.load()
    n1 = noise_layer(SZ, SZ, 10)
    n2 = noise_layer(SZ, SZ, 3)
    p1, p2 = n1.load(), n2.load()
    for y in range(SZ):
        for x in range(SZ):
            v = p1[x, y] / 255 * 0.6 + p2[x, y] / 255 * 0.4
            r = int(130 + v * 45)
            g = int(115 + v * 35)
            b = int(75 + v * 30)
            # small pebbles
            if random.random() < 0.01:
                r, g, b = r + 20, g + 15, b + 10
            px[x, y] = (min(255, r), min(255, g), min(255, b))
    img = img.filter(ImageFilter.SMOOTH)
    img.save(os.path.join(OUT, 'seabed.png'))
    print("  seabed.png")


if __name__ == '__main__':
    print("Generating terrain textures...")
    make_grass()
    make_dirt()
    make_sand()
    make_stone()
    make_snow()
    make_water()
    make_wood()
    make_lava()
    make_wall()
    make_seabed()
    print(f"Done! Textures saved to {OUT}")
