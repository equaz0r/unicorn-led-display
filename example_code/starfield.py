import random
import math
from galactic import GalacticUnicorn

graphics = None

NUM_STARS = 40
width = GalacticUnicorn.WIDTH
height = GalacticUnicorn.HEIGHT

stars = []

star_color_modes = [
    (255, 255, 255),  # White
    (0, 0, 255),      # Blue
    (0, 255, 0),      # Green
    (255, 0, 0),      # Red
    'rainbow'         # Rainbow mode
]
star_speed_modes = [0.25, 0.8, 0.125]  # normal, double, half
current_color_mode = 0
current_speed_mode = 0

def init():
    global stars
    stars = []
    for _ in range(NUM_STARS):
        stars.append(new_star())

def new_star():
    # Center is (width/2, height/2), z is depth
    return {
        "x": random.uniform(-width/2, width/2),
        "y": random.uniform(-height/2, height/2),
        "z": random.uniform(2, width/2)
    }

def handle_up():
    global current_color_mode
    current_color_mode = (current_color_mode + 1) % len(star_color_modes)

def handle_down():
    global current_speed_mode, NUM_STARS, stars
    current_speed_mode = (current_speed_mode + 1) % len(star_speed_modes)
    # Double stars on fastest speed, else normal
    if star_speed_modes[current_speed_mode] == 0.5:  # Fastest
        NUM_STARS = 200
    else:
        NUM_STARS = 60
    stars = []
    for _ in range(NUM_STARS):
        stars.append(new_star())

@micropython.native  # noqa: F821
def draw():
    global stars
    graphics.set_pen(0)
    graphics.clear()
    speed = star_speed_modes[current_speed_mode]

    for star in stars:
        star["z"] -= speed
        if star["z"] <= 1:
            # Respawn star
            star.update(new_star())
            star["z"] = width/2

        # Project 3D to 2D
        sx = int((star["x"] / star["z"]) * (width/2) + width/2)
        sy = int((star["y"] / star["z"]) * (height/2) + height/2)

        # Only draw if on screen
        if 0 <= sx < width and 0 <= sy < height:
            # Brightness based on depth
            brightness = max(64, min(255, int(255 - (star["z"] * 4))))
            color_mode = star_color_modes[current_color_mode]
            if color_mode == 'rainbow':
                # Rainbow: color by x/y/z
                h = ((star["x"] + width/2) / width + (star["y"] + height/2) / height + (1 - star["z"] / (width/2))) / 3
                c = from_hsv(h, 1.0, brightness / 255)
                graphics.set_pen(graphics.create_pen(*c))
            else:
                r, g, b = color_mode
                scale = brightness / 255
                graphics.set_pen(graphics.create_pen(int(r * scale), int(g * scale), int(b * scale)))
            graphics.pixel(sx, sy)

def from_hsv(h, s, v):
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
