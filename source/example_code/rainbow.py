import math
from galactic import GalacticUnicorn

graphics = None
palette = None

width = GalacticUnicorn.WIDTH
height = GalacticUnicorn.HEIGHT


@micropython.native  # noqa: F821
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


phase = 0
hue_map = [from_hsv(x / width, 1.0, 1.0) for x in range(width)]
hue_offset = 0.0
stripe_width = 3.0
directions = ['diagonal', 'horizontal', 'vertical']
current_direction = 0
speeds = [5.0, 10.0, 2.5]
current_speed = 0


def init():
    pass


def handle_up():
    global current_direction
    current_direction = (current_direction + 1) % len(directions)


def handle_down():
    global current_speed
    current_speed = (current_speed + 1) % len(speeds)


@micropython.native  # noqa: F821
def draw():
    global hue_offset, phase

    phase += speeds[current_speed]

    phase_percent = phase / 15
    for x in range(width):
        colour = hue_map[int((x + (hue_offset * width)) % width)]
        for y in range(height):
            if directions[current_direction] == 'diagonal':
                v = ((math.sin((x + y) / stripe_width + phase_percent) + 1.5) / 2.5)
            elif directions[current_direction] == 'horizontal':
                v = ((math.sin(x / stripe_width + phase_percent) + 1.5) / 2.5)
            else:  # vertical
                v = ((math.sin(y / stripe_width + phase_percent) + 1.5) / 2.5)
            graphics.set_pen(graphics.create_pen(int(colour[0] * v), int(colour[1] * v), int(colour[2] * v)))
            graphics.pixel(x, y)
