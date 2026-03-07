import random
from galactic import GalacticUnicorn

graphics = None
palette = None

# setup heat value buffer and fire parameters
width = GalacticUnicorn.WIDTH + 2
height = GalacticUnicorn.HEIGHT + 4
heat = [[0.0 for y in range(height)] for x in range(width)]
fire_spawns = 5
damping_factor = 0.97

fire_palettes = [
    # Default
    [
        (0, 0, 0),
        (20, 20, 20),
        (180, 30, 0),
        (220, 160, 0),
        (255, 255, 180)
    ],
    # Green
    [
        (0, 0, 0),
        (20, 40, 20),
        (0, 180, 30),
        (0, 220, 160),
        (180, 255, 180)
    ],
    # Blue
    [
        (0, 0, 0),
        (20, 20, 40),
        (30, 0, 180),
        (0, 160, 220),
        (180, 180, 255)
    ],
    # Yellow
    [
        (0, 0, 0),
        (40, 40, 20),
        (180, 180, 30),
        (220, 220, 160),
        (255, 255, 220)
    ],
    # White
    [
        (0, 0, 0),
        (60, 60, 60),
        (180, 180, 180),
        (220, 220, 220),
        (255, 255, 255)
    ],
    # Inverted
    [
        (255, 255, 255),
        (220, 220, 220),
        (180, 180, 180),
        (60, 60, 60),
        (0, 0, 0)
    ]
]
current_palette = 0
flame_sizes = [5, 3, 9]  # current, smaller, larger
current_flame_size = 0

def handle_up():
    global current_palette
    current_palette = (current_palette + 1) % len(fire_palettes)
    update_palette()

def handle_down():
    global current_flame_size
    current_flame_size = (current_flame_size + 1) % len(flame_sizes)
    update_flame_size()

def update_palette():
    global palette
    palette = [graphics.create_pen(*c) for c in fire_palettes[current_palette]]

def update_flame_size():
    global fire_spawns
    fire_spawns = flame_sizes[current_flame_size]

def init():
    # a palette of five firey colours (white, yellow, orange, red, smoke)
    update_palette()
    update_flame_size()


# returns the palette entry for a given heat value
@micropython.native  # noqa: F821
def pen_from_value(value):
    if value < 0.15:
        return palette[0]
    elif value < 0.25:
        return palette[1]
    elif value < 0.35:
        return palette[2]
    elif value < 0.45:
        return palette[3]
    return palette[4]


@micropython.native  # noqa: F821
def draw():
    # clear the the rows off the bottom of the display
    for x in range(width):
        heat[x][height - 1] = 0.0
        heat[x][height - 2] = 0.0

    # add new fire spawns
    for c in range(fire_spawns):
        x = random.randint(0, width - 4) + 2
        heat[x + 0][height - 1] = 1.0
        heat[x + 1][height - 1] = 1.0
        heat[x - 1][height - 1] = 1.0
        heat[x + 0][height - 2] = 1.0
        heat[x + 1][height - 2] = 1.0
        heat[x - 1][height - 2] = 1.0

    # average and damp out each value to create rising flame effect
    for y in range(0, height - 2):
        for x in range(1, width - 1):
            # update this pixel by averaging the below pixels
            average = (
                heat[x][y] + heat[x][y + 1] + heat[x][y + 2] + heat[x - 1][y + 1] + heat[x + 1][y + 1]
            ) / 5.0

            # damping factor to ensure flame tapers out towards the top of the displays
            average *= damping_factor

            # update the heat map with our newly averaged value
            heat[x][y] = average

    # render the heat values to the graphics buffer
    for y in range(GalacticUnicorn.HEIGHT):
        for x in range(GalacticUnicorn.WIDTH):
            graphics.set_pen(pen_from_value(heat[x + 1][y]))
            graphics.pixel(x, y)


def test():
    print("A")
