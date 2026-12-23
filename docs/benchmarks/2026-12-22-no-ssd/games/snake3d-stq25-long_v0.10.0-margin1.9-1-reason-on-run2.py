from ursina import *
import random
import math

# ---------------- config ----------------
GRID = 20                 # 20 x 20 board
DELAY_START = 0.20        # seconds per step at score 0
DELAY_MIN = 0.07          # fastest step
SPEEDUP_PER_FOOD = 0.005  # delay removed for every food eaten

HEAD_COLOR = color.color(120, 0.85, 0.55)
BODY_COLOR = color.color(140, 0.70, 0.38)
FOOD_COLOR = color.color(0, 0.85, 0.55)
LINE_COLOR = color.color(130, 0.25, 0.55)
WALL_COLOR = color.color(25, 0.55, 0.40)

def cell_to_world(cx, cz):
    """grid cell (x, z) -> world position of the cube centre"""
    return Vec3(cx - GRID / 2 + 0.5, 0.5, cz - GRID / 2 + 0.5)

# ---------------- app / scene ----------------
app = Ursina()
window.title = '3D Snake  (arrows / WASD steer, R restart)'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.clear_color = color.color(215, 0.35, 0.10)

camera.position = (0, 24, 21)
camera.look_at(Vec3(0, 0, 0))
camera.fov = 45

# board floor
Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
       color=color.color(130, 0.20, 0.28))

# grid lines
for i in range(GRID + 1):
    t = i - GRID / 2
    Entity(model='cube', position=(t, 0.02, 0), scale=(0.045, 0.02, GRID), color=LINE_COLOR)
    Entity(model='cube', position=(0, 0.02, t), scale=(GRID, 0.02, 0.045), color=LINE_COLOR)

# walls
Entity(model='cube', position=(0, 0.45, -GRID / 2 - 0.4), scale=(GRID + 1.6, 0.9, 0.8), color=WALL_COLOR)
Entity(model='cube', position=(0, 0.45,  GRID / 2 + 0.4), scale=(GRID + 1.6, 0.9, 0.8), color=WALL_COLOR)
Entity(model='cube', position=(-GRID / 2 - 0.4, 0.45, 0), scale=(0.8, 0.9, GRID + 1.6), color=WALL_COLOR)
Entity(model='cube', position=( GRID / 2 + 0.4, 0.45, 0), scale=(0.8, 0.9, GRID + 1.6), color=WALL_COLOR)

# ---------------- ui ----------------
score_text = Text(text='SCORE: 0', position=(-0.87, 0.44), scale=1.4, color=color.white)
speed_text = Text(text='', position=(-0.87, 0.38), scale=1.0, color=color.light_gray)
help_text  = Text(text='Arrows / WASD  -  steer      R  -  restart      P  -  pause',
                  position=(-0.60, -0.46), scale=1.0, color=color.gray)
over_text  = Text(text='', position=(0, 0.06), scale=2.6, color=color.color(0, 0.9, 0.6))
hint_text  = Text(text='Press  R  to play again', position=(0, -0.04), scale=1.4, color=color.white)
over_text.enabled = False
hint_text.enabled = False

# ---------------- game ----------------
class SnakeGame:
    def __init__(self):
        self.parts = []          # cube entities, index 0 == head
        self.snake = []          # grid cells, index 0 == head
        self.food = None
        self.food_cell = None
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.alive = True
        self.paused = False
        self.timer = 0.0
        self.restart()

    # ---- setup / reset ----
    def clear(self):
        for e in self.parts:
            destroy(e)
        self.parts = []
        if self.food:
            destroy(self.food)
        self.food = None

    def restart(self):
        self.clear()
        s = GRID // 2
        self.snake = [(s, s), (s - 1, s), (s - 2, s)]      # head first, moving +x
        for i, cell in enumerate(self.snake):
            self.parts.append(Entity(model='cube',
                                     scale=1.0 if i == 0 else 0.85,
                                     position=cell_to_world(*cell),
                                     color=HEAD_COLOR if i == 0 else BODY_COLOR))
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.alive = True
        self.paused = False
        self.timer = 0.0
        self.spawn_food()
        score_text.text = 'SCORE: 0'
        speed_text.text = ''
        over_text.enabled = False
        hint_text.enabled = False

    # ---- food ----
    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in self.snake]
        if not free:
            self.game_over('BOARD FULL  -  YOU WIN!')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8, position=cell_to_world(*self.food_cell),
                           color=FOOD_COLOR)

    # ---- one grid step ----
    def step(self):
        self.direction = self.pending
        hx, hz = self.snake[0]
        nx, nz = hx + self.direction[0], hz + self.direction[1]

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.game_over('YOU HIT A WALL!')
            return

        growing = (self.food_cell is not None and (nx, nz) == self.food_cell)
        cells = self.snake if growing else self.snake[:-1]
        if (nx, nz) in cells:
            self.game_over('YOU BIT YOURSELF!')
            return

        # previous head becomes body
        old_head = self.parts[0]
        old_head.color = BODY_COLOR
        old_head.scale = 0.85

        # new head
        self.parts.insert(0, Entity(model='cube', scale=1.0,
                                    position=cell_to_world(nx, nz), color=HEAD_COLOR))
        self.snake.insert(0, (nx, nz))

        if growing:
            self.score += 1
            score_text.text = 'SCORE: %d' % self.score
            speed_text.text = 'speed: %.2f cells/sec' % (1.0 / self.delay())
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.parts.pop()
            self.snake.pop()

        for entity, cell in zip(self.parts, self.snake):
            entity.position = cell_to_world(*cell)

    def delay(self):
        return max(DELAY_MIN, DELAY_START - self.score * SPEEDUP_PER_FOOD)

    def game_over(self, message):
        self.alive = False
        over_text.text = message
        over_text.enabled = True
        hint_text.enabled = True

# ---------------- input ----------------
DIRS = {
    'right arrow': (1, 0), 'd': (1, 0),
    'left arrow': (-1, 0), 'a': (-1, 0),
    'up arrow': (0, -1),   'w': (0, -1),
    'down arrow': (0, 1),  's': (0, 1),
}

game = None  # created after class definition

def input(key):
    g = game
    if g is None:
        return
    if key in DIRS:
        d = DIRS[key]
        if (d[0], d[1]) != (-g.direction[0], -g.direction[1]):   # no 180 degree turns
            g.pending = d
    elif key == 'r':
        g.restart()
    elif key == 'p' and g.alive:
        g.paused = not g.paused

def update():
    g = game
    if g is None or not g.alive or g.paused:
        return
    g.timer += time.dt
    if g.timer >= g.delay():
        g.timer = 0.0
        g.step()
    if g.food:
        g.food.rotation_y += time.dt * 110
        g.food.rotation_x = math.sin(time.time() * 2.0) * 15
        g.food.y = 0.55 + math.sin(time.time() * 4.0) * 0.12

game = SnakeGame()
app.run()
