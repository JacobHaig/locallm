# ============================================================
#  3D SNAKE  --  single file, Ursina engine
#  pip install ursina
#  Arrow keys / WASD to steer, R to restart.
# ============================================================

import math
import random

from ursina import *

# ------------------------------------------------------------
#  configuration
# ------------------------------------------------------------
GRID         = 20                      # 20 x 20 board
HALF         = GRID / 2 - 0.5          # 9.5  (world offset of cell (0,0))
BODY_Y       = 0.5                     # height of the snake cubes
START_DELAY  = 0.26                    # seconds per step at the start
MIN_DELAY    = 0.075                   # fastest allowed step time
SPEED_GAIN   = 0.007                   # delay removed for every apple eaten

KEY_DIRS = {
    'up arrow':    (0,  1), 'w': (0,  1),
    'down arrow':  (0, -1), 's': (0, -1),
    'left arrow':  (-1, 0), 'a': (-1, 0),
    'right arrow': (1,  0), 'd': (1,  0),
}

COL_GROUND = color.Color(46, 56, 74)
COL_LINE   = color.Color(84, 96, 120)
COL_WALL   = color.Color(196, 70, 82)
COL_HEAD   = color.Color(140, 240, 140)
COL_BODY   = color.Color(58, 190, 110)
COL_FOOD   = color.Color(255, 120, 90)
COL_DEAD   = color.Color(160, 80, 80)


def cell_world(cell, y=BODY_Y):
    """grid cell (x, y) -> world position"""
    return Vec3(cell[0] - HALF, y, cell[1] - HALF)


# ------------------------------------------------------------
#  board
# ------------------------------------------------------------
app = Ursina('3D Snake')

try:
    window.fps_counter.enabled = False
except Exception:
    pass

camera.field_of_view = 60
camera.position = (0, 25, -25)
try:                                   # nice angled top-down view
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation_x = 45

AmbientLight(color=color.Color(120, 128, 145))
DirectionalLight(direction=(0.35, -1, 0.45), color=color.Color(255, 246, 230))

Entity(model='cube', scale=(GRID, 0.3, GRID), position=(0, -0.15, 0), color=COL_GROUND)

for i in range(GRID + 1):                       # grid lines
    p = i - GRID / 2
    Entity(model='cube', scale=(0.035, 0.02, GRID), position=(p, 0.011, 0), color=COL_LINE)
    Entity(model='cube', scale=(GRID, 0.02, 0.035), position=(0, 0.011, p), color=COL_LINE)

W = GRID / 2 + 0.35                            # outer wall
for px, pz, sx, sz in ((0, -W, GRID + 1.3, 0.7), (0, W, GRID + 1.3, 0.7),
                       (-W, 0, 0.7, GRID - 0.7), (W, 0, 0.7, GRID - 0.7)):
    Entity(model='cube', scale=(sx, 0.9, sz), position=(px, 0.45, pz), color=COL_WALL)


# ------------------------------------------------------------
#  HUD
# ------------------------------------------------------------
score_text = Text(text='Score: 0', position=(-0.88, 0.44, 0), scale=1,
                  color=color.Color(150, 255, 150))
length_text = Text(text='', position=(-0.88, 0.38, 0), scale=0.8,
                   color=color.Color(200, 210, 230))
speed_text = Text(text='', position=(-0.88, 0.32, 0), scale=0.8,
                  color=color.Color(200, 210, 230))
over_text = Text(text='GAME OVER  --  press  R  to restart',
                 position=(0, 0.42, 0), scale=1.4,
                 color=color.Color(255, 90, 90), alignment='center')
over_text.enabled = False


# ------------------------------------------------------------
#  game
# ------------------------------------------------------------
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.segments = []
        self.cells = []
        self.direction = (1, 0)
        self.queue = []
        self.score = 0
        self.alive = True
        self.delay = START_DELAY
        self.timer = 0.0
        self.food_cell = (0, 0)

        self.food = Entity(model='cube', scale=0.7, color=COL_FOOD, visible=False)
        self.reset()

    # ---------- helpers ----------
    def add_segment(self, cell, head=False):
        e = Entity(model='cube', scale=0.9, position=cell_world(cell),
                   color=(COL_HEAD if head else COL_BODY))
        return e

    def make_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:                                   # board completely full
            self.food.visible = False
            score_text.text = 'YOU WIN!'
            self.alive = False
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_world(self.food_cell, 0.5)
        self.food.visible = True

    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments.clear()
        self.cells.clear()
        self.direction = (1, 0)
        self.queue = []
        self.score = 0
        self.alive = True
        self.delay = START_DELAY
        self.timer = 0.0

        y = GRID // 2
        for i in range(3):                             # 3 cells long, heading +x
            cell = (GRID // 2 - 1 - i, y)
            self.cells.append(cell)
            self.segments.append(self.add_segment(cell, head=(i == 0)))

        self.food.rotation_y = 0
        self.make_food()
        self.update_hud()
        over_text.enabled = False

    def update_hud(self):
        score_text.text = f'Score: {self.score}'
        length_text.text = f'Length: {len(self.cells)}'
        speed_text.text = f'Speed: {(START_DELAY / self.delay):.1f}x'

    def queue_direction(self, d):
        last = self.queue[-1] if self.queue else self.direction
        if d == last or d == (-last[0], -last[1]):
            return
        if len(self.queue) < 3:
            self.queue.append(d)

    # ---------- one grid step ----------
    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)

        head = self.cells[0]
        new = (head[0] + self.direction[0], head[1] + self.direction[1])

        hits_wall = not (0 <= new[0] < GRID and 0 <= new[1] < GRID)
        eats = (new == self.food_cell)
        body_to_check = self.cells if eats else self.cells[:-1]

        if hits_wall or new in body_to_check:
            self.die()
            return

        if self.segments[0]:
            self.segments[0].color = COL_BODY
        self.segments.insert(0, self.add_segment(new, head=True))
        self.cells.insert(0, new)

        if eats:
            self.score += 1
            self.delay = max(MIN_DELAY, self.delay - SPEED_GAIN)
            self.make_food()
            self.update_hud()
        else:
            destroy(self.segments.pop())
            self.cells.pop()

    def die(self):
        self.alive = False
        for s in self.segments:
            s.color = COL_DEAD
        over_text.enabled = True

    # ---------- frame ----------
    def update(self):
        dt = time.time() - time.time_real if False else time.dt
        if self.alive:
            self.timer += dt
            if self.timer >= self.delay:
                self.timer = 0.0
                self.step()

        if self.food.visible:
            self.food.rotation_y += 120 * dt
            self.food.y = 0.5 + 0.12 * math.sin(time.time() * 3.0)


game = SnakeGame()


def input(key):
    if key in ('r', 'R'):
        game.reset()
        return
    if not game.alive:
        return
    d = KEY_DIRS.get(key)
    if d is not None:
        game.queue_direction(d)


app.run()
