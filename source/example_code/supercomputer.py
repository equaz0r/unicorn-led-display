import random
from galactic import GalacticUnicorn

graphics = None

def from_hsv(h, s, v):
    import math
    i = math.floor(h * 6.0)
    f = h * 6.0 - i
    v *= 255.0
    p = v * (1.0 - s)
    q = v * (1.0 - f * s)
    t = v * (1.0 - (1.0 - f) * s)
    i = int(i) % 6
    if i == 0:
        return int(v), int(t), int(p)
    if i == 1:
        return int(q), int(v), int(p)
    if i == 2:
        return int(p), int(v), int(t)
    if i == 3:
        return int(p), int(q), int(v)
    if i == 4:
        return int(t), int(p), int(v)
    if i == 5:
        return int(v), int(p), int(q)

colour_modes = [
    (230, 150, 0),   # Orange (original default)
    (0, 0, 255),    # Blue
    (0, 255, 0),    # Green
    (255, 0, 0),    # Red
    (255, 255, 255),# White
    'rainbow'       # Chaotic random color mode
]
chaos_colors = [
    (230, 150, 0),
    (0, 0, 255),
    (0, 255, 0),
    (255, 0, 0),
    (255, 255, 255)
]
chaos_pixel_color = None
current_mode = 0

def init():
    global width, height, lifetime, age, chaos_pixel_color
    width = GalacticUnicorn.WIDTH
    height = GalacticUnicorn.HEIGHT
    lifetime = [[0.0 for y in range(height)] for x in range(width)]
    age = [[0.0 for y in range(height)] for x in range(width)]
    chaos_pixel_color = [[random.choice(chaos_colors) for y in range(height)] for x in range(width)]
    for y in range(height):
        for x in range(width):
            lifetime[x][y] = 1.0 + random.uniform(0.0, 0.1)
            age[x][y] = random.uniform(0.0, 1.0) * lifetime[x][y]
            chaos_pixel_color[x][y] = random.choice(chaos_colors)


@micropython.native  # noqa: F821
def draw():
    for y in range(height):
        for x in range(width):
            if age[x][y] >= lifetime[x][y]:
                age[x][y] = 0.0
                lifetime[x][y] = 1.0 + random.uniform(0.0, 0.1)
                if colour_modes[current_mode] == 'rainbow':
                    chaos_pixel_color[x][y] = random.choice(chaos_colors)

            age[x][y] += 0.025

    for y in range(height):
        for x in range(width):
            if age[x][y] < lifetime[x][y] * 0.3:
                if colour_modes[current_mode] == 'rainbow':
                    c = chaos_pixel_color[x][y]
                    graphics.set_pen(graphics.create_pen(*c))
                else:
                    graphics.set_pen(graphics.create_pen(*colour_modes[current_mode]))
            elif age[x][y] < lifetime[x][y] * 0.5:
                decay = (lifetime[x][y] * 0.5 - age[x][y]) * 5.0
                if colour_modes[current_mode] == 'rainbow':
                    c = chaos_pixel_color[x][y]
                    graphics.set_pen(graphics.create_pen(int(decay * c[0]), int(decay * c[1]), int(decay * c[2])))
                else:
                    c = colour_modes[current_mode]
                    graphics.set_pen(graphics.create_pen(int(decay * c[0]), int(decay * c[1]), int(decay * c[2])))
            else:
                graphics.set_pen(0)
            graphics.pixel(x, y)

def handle_up():
    global current_mode
    current_mode = (current_mode + 1) % len(colour_modes)

def handle_down():
    global current_mode
    current_mode = (current_mode - 1) % len(colour_modes)
