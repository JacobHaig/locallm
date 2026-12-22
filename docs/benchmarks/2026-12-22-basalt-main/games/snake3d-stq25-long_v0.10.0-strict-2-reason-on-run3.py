"""3D Snake - single file, Ursina engine (pip install ursina).

Steer with the arrow keys or WASD.  Eat the red cubes to grow.
Hitting a wall or yourself ends the game - press R to start over.
"""

import random

from ursina import *

# --------------------------------------------------------------- settings --
GRID = 20                      # board is GRID x GRID cells
CELL = 1.0                     # world size of one cell
HALF = (GRID - 1) / 2.0        # cell centres run from -HALF .. +HALF
START_LENGTH = 3
BASE_STEP = 0.22               # seconds per move at score 0
MIN_STEP = 0.07                # fastest move interval
SPEEDUP = 0.007                # how much faster every food eaten makes it

KEYS_UP = {'up arrow', 'arrow up', 'up', 'w'}
KEYS_DOWN = {'down arrow', 'arrow down', 'down', 's'}
KEYS_LEFT = {'left arrow', 'arrow left', 'left', 'a'}
KEYS_RIGHT = {'right arrow', 'arrow right', 'right', 'd'}


def cell_position(gx, gy, y=0.5):
    """World position of the centre of grid cell (gx, gy)."""
    return vec3((gx - HALF) * CELL, y, (gy - HALF) * CELL)


# -------------------------------------------------------------- app setup --
app = Ursina()

window.title = 'Ursina 3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Camera()


def point_camera(target):
    """Put the camera above/behind the board and aim it at the middle."""
    camera.position = (0, 22, -22)
    camera.rotation_x = 45                     # works with Ursina's convention
    for try_it in (lambda: camera.look_at(target),
                   lambda: camera.camera_node.lookAt(target.x, target.y, target.z)):
        try:
            try_it()
            return
        except Exception:
            pass


point_camera(vec3(0, 0, 0))
DirectionalLight(rotation=(50, -30, 0))


# ------------------------------------------------------------------ board --
def build_board():
    for gx in range(GRID):
        for gy in range(GRID):
            shade = color.rgb(96, 102, 112) if (gx + gy) % 2 else color.rgb(64, 68, 78)
            Entity(model='cube',
                   position=cell_position(gx, gy, y=-0.06),
                   scale=(CELL, 0.12, CELL),
                   color=shade)
    h, t = 0.7, 1.0
    span = GRID + t
    for pos, scale in (
            ((0, h / 2, -(HALF + t / 2)), (span, h, t)),
            ((0, h / 2, (HALF + t / 2)), (span, h, t)),
            ((-(HALF + t / 2), h / 2, 0), (t, h, GRID)),
            (((HALF + t / 2), h / 2, 0), (t, h, GRID))):
        Entity(model='cube', position=pos, scale=scale, color=color.rgb(35, 40, 52))


build_board()

# -------------------------------------------------------------------- ui --
score_text = Text(text='Score: 0', position=(-0.86, 0.45), scale=1.7, color=color.white)
speed_text = Text(text='Speed: 1.0x', position=(-0.86, 0.37), scale=1.2, color=color.rgb(150, 220, 255))
help_text = Text(text='Arrow keys / WASD to steer   -   R to restart',
                 position=(-0.86, -0.46), scale=1.1, color=color.rgb(190, 190, 190))
message_text = Text(text='', position=(0, 0.05), scale=3,
                    color=color.rgb(255, 90, 90), anchor_x='center', anchor_y='center')


# ------------------------------------------------------------------ game --
class Snake3D:
    def __init__(self):
        self.entities = []            # one cube per occupied cell, index 0 = head
        self.snake = []               # one (gx, gy) per occupied cell, index 0 = head
        self.direction = (1, 0)
        self.pending = []             # buffered turns
        self.score = 0
        self.step_time = BASE_STEP
        self.timer = 0.0
        self.clock = 0.0
        self.alive = True
        self.food = (0, 0)
        self.food_entity = Entity(model='cube', scale=0.8, color=color.rgb(235, 70, 70))
        self.start()

    # -- helpers ----------------------------------------------------------
    def make_segment(self, cell, is_head=False):
        return Entity(model='cube',
                      position=cell_position(*cell),
                      scale=0.9,
                      color=color.rgb(120, 240, 140) if is_head else color.rgb(40, 185, 95))

    def clear(self):
        for entity in self.entities:
            destroy(entity)
        self.entities = []
        self.snake = []

    def spawn_food(self):
        taken = set(self.snake)
        free = [(gx, gy) for gx in range(GRID) for gy in range(GRID)
                if (gx, gy) not in taken]
        if not free:                      # snake fills the whole board
            self.food = None
            self.food_entity.enabled = False
            self.end('YOU WIN!\nPress R to play again')
            return
        self.food = random.choice(free)
        self.food_entity.enabled = True
        self.food_entity.position = cell_position(*self.food)

    def end(self, message):
        self.alive = False
        if self.entities:
            self.entities[0].color = color.rgb(235, 70, 70)
        message_text.text = message

    def queue_direction(self, direction):
        last = self.pending[-1] if self.pending else self.direction
        if direction == last or direction == (-last[0], -last[1]):
            return                        # same way or straight back = ignored
        if len(self.pending) < 2:
            self.pending.append(direction)

    # -- lifecycle --------------------------------------------------------
    def start(self):
        self.clear()
        middle = GRID // 2
        cells = [(middle - i, middle) for i in range(START_LENGTH)]
        for i, cell in enumerate(cells):
            self.snake.append(cell)
            self.entities.append(self.make_segment(cell, is_head=(i == 0)))
        self.direction = (1, 0)
        self.pending = []
        self.score = 0
        self.step_time = BASE_STEP
        self.timer = 0.0
        self.alive = True
        message_text.text = ''
        self.spawn_food()
        self.refresh_ui()

    def refresh_ui(self):
        score_text.text = 'Score: %d' % self.score
        speed_text.text = 'Speed: %.1fx' % (BASE_STEP / self.step_time)

    def step(self):
        if self.pending:
            self.direction = self.pending.pop(0)
        dx, dy = self.direction
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < GRID and 0 <= ny < GRID):        # wall
            self.end('GAME OVER\nPress R to restart')
            return
        if (nx, ny) in self.snake and (nx, ny) != self.snake[-1]:   # self
            self.end('GAME OVER\nPress R to restart')
            return

        eating = (nx, ny) == self.food
        self.snake.insert(0, (nx, ny))
        self.entities.insert(0, self.make_segment((nx, ny), is_head=True))
        if len(self.entities) > 1:
            self.entities[1].color = color.rgb(40, 185, 95)

        if eating:
            self.score += 1
            self.step_time = max(MIN_STEP, BASE_STEP - self.score * SPEEDUP)
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.entities.pop())

        self.refresh_ui()

    def update(self):
        self.clock += time.dt
        if self.food_entity.enabled:
            self.food_entity.rotation_y = self.clock * 140
            self.food_entity.y = 0.55 + sin(self.clock * 4) * 0.12
        if not self.alive:
            return
        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.step()


game = Snake3D()


# -------------------------------------------------------------- controls --
def steer(key):
    if not game.alive:
        return
    k = key.lower()
    if k in KEYS_UP:
        game.queue_direction((0, 1))
    elif k in KEYS_DOWN:
        game.queue_direction((0, -1))
    elif k in KEYS_LEFT:
        game.queue_direction((-1, 0))
    elif k in KEYS_RIGHT:
        game.queue_direction((1, 0))


def input(key):
    if str(key).lower() == 'r':
        game.start()
    else:
        steer(key)


def update():
    for keys, direction in ((KEYS_UP, (0, 1)), (KEYS_DOWN, (0, -1)),
                            (KEYS_LEFT, (-1, 0)), (KEYS_RIGHT, (1, 0))):
        if keys & set(held_keys):        # also accept holding the key down
            game.queue_direction(direction)
            break
    game.update()


app.run()
