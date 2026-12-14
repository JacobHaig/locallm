import math
import random
import time as wall_time

from ursina import *

# ------------------------------------------------------------------
# Settings
# ------------------------------------------------------------------
GRID = 20                 # 20 x 20 board
START_LENGTH = 4
START_STEP = 0.26         # seconds per move at the start
MIN_STEP = 0.085          # fastest the snake may become
SPEED_UP = 0.96           # interval multiplier per eaten food

OFF = (GRID - 1) / 2.0    # grid cell -> world position offset

DIR_UP = (0, 1)
DIR_DOWN = (0, -1)
DIR_LEFT = (-1, 0)
DIR_RIGHT = (1, 0)

OPPOSITE = {DIR_UP: DIR_DOWN, DIR_DOWN: DIR_UP,
            DIR_LEFT: DIR_RIGHT, DIR_RIGHT: DIR_LEFT}

# ------------------------------------------------------------------
# Application / camera / lights
# ------------------------------------------------------------------
app = Ursina()

for setter in (lambda c: setattr(scene.background, 'color', c),
               lambda c: setattr(window, 'color', c)):
    try:
        setter(color.rgb(12, 14, 22))
        break
    except Exception:
        pass

try:
    camera.fov = 70
except Exception:
    pass

camera.position = (0, 21, -17)
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation = (math.degrees(math.atan2(21, 17)), 0, 0)

try:
    sun = DirectionalLight(shadows=False)
    sun.look_at(Vec3(-1, -2, -1))
except Exception:
    sun = None

try:  # make sure nothing renders pure black if no light reaches a face
    base.scene.setAmbientLight((0.32, 0.34, 0.4, 1))
except Exception:
    pass

# ------------------------------------------------------------------
# Board
# ------------------------------------------------------------------
Entity(model='cube', scale=(GRID + 1.2, 0.4, GRID + 1.2),
       position=(0, -0.2, 0), color=color.rgb(26, 30, 42))

for i in range(GRID + 1):
    p = -GRID / 2.0 + i
    Entity(model='cube', scale=(GRID, 0.02, 0.05),
           position=(0, 0.02, p), color=color.rgb(58, 68, 92))
    Entity(model='cube', scale=(0.05, 0.02, GRID),
           position=(p, 0.02, 0), color=color.rgb(58, 68, 92))

wall = color.rgb(64, 86, 128)
Entity(model='cube', scale=(GRID + 0.8, 0.9, 0.4), position=(0, 0.45, -(GRID / 2 + 0.2)), color=wall)
Entity(model='cube', scale=(GRID + 0.8, 0.9, 0.4), position=(0, 0.45, (GRID / 2 + 0.2)), color=wall)
Entity(model='cube', scale=(0.4, 0.9, GRID + 0.8), position=(-(GRID / 2 + 0.2), 0.45, 0), color=wall)
Entity(model='cube', scale=(0.4, 0.9, GRID + 0.8), position=((GRID / 2 + 0.2), 0.45, 0), color=wall)

# ------------------------------------------------------------------
# HUD
# ------------------------------------------------------------------
Text(text='3D  SNAKE', position=(-0.87, 0.44), scale=1.7, color=color.rgb(150, 230, 160))
score_text = Text(text='SCORE: 0', position=(-0.87, 0.36), scale=1.3, color=color.white)
speed_text = Text(text='SPEED: 1.0x', position=(-0.87, 0.30), scale=1.1, color=color.rgb(200, 210, 230))
Text(text='Arrows / WASD to steer      R restart      ESC quit',
     position=(0, -0.45), origin=(0, 0), scale=1.0, color=color.rgb(170, 180, 200))
game_over_text = Text(text='GAME OVER\n\npress  R  to play again',
                      position=(0, 0.06), origin=(0, 0), scale=2.6,
                      color=color.rgb(255, 90, 90), enabled=False)

# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------
def cell_pos(col, row):
    return Vec3(col - OFF, 0.42, row - OFF)


def key_active(*names):
    for n in names:
        try:
            if held_keys[n]:
                return True
        except Exception:
            pass
    return False


# ------------------------------------------------------------------
# Game logic
# ------------------------------------------------------------------
class SnakeGame(Entity):

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.snake = []
        self.parts = []
        self.food = None
        self.food_entity = None
        self.direction = DIR_RIGHT
        self.pending = []
        self.score = 0
        self.best = 0
        self.alive = True
        self.step_time = START_STEP
        self.clock = 0.0
        self.prev = wall_time.perf_counter()
        self.reset()

    # ---------- setup ----------
    def reset(self):
        for part in self.parts:
            destroy(part)
        self.parts = []

        mid = GRID // 2
        self.snake = [(mid - i, mid) for i in range(START_LENGTH)]  # head first, moving right
        for index in range(len(self.snake)):
            self.parts.append(self.make_part(index))

        self.direction = DIR_RIGHT
        self.pending = []
        self.score = 0
        self.alive = True
        self.step_time = START_STEP
        self.clock = 0.0
        game_over_text.enabled = False
        self.spawn_food()
        self.refresh_hud()

    def make_part(self, index):
        head = (index == 0)
        col, row = self.snake[index]
        return Entity(model='cube',
                      scale=(0.98 if head else 0.88),
                      position=cell_pos(col, row),
                      color=color.rgb(190, 255, 190) if head
                      else color.rgb(70, 190, 110) if index % 2 == 0
                      else color.rgb(45, 150, 85))

    def free_cells(self):
        taken = set(self.snake)
        if self.food in taken:
            taken.discard(self.food)
        return [c for c in ((x, y) for x in range(GRID) for y in range(GRID))
                if c not in taken]

    def spawn_food(self):
        free = self.free_cells()
        if not free:                     # board completely filled -> win-like end
            self.end_game()
            return
        self.food = random.choice(free)
        if self.food_entity is None:
            self.food_entity = Entity(model='cube', scale=0.8, color=color.rgb(240, 70, 70))
        self.food_entity.position = cell_pos(*self.food)

    def refresh_hud(self):
        score_text.text = 'SCORE: {}'.format(self.score)
        speed_text.text = 'SPEED: {:.1f}x'.format(START_STEP / self.step_time)

    # ---------- input ----------
    def read_input(self):
        if key_active('up arrow', 'arrow_up', 'up', 'w'):
            want = DIR_UP
        elif key_active('down arrow', 'arrow_down', 'down', 's'):
            want = DIR_DOWN
        elif key_active('left arrow', 'arrow_left', 'left', 'a'):
            want = DIR_LEFT
        elif key_active('right arrow', 'arrow_right', 'right', 'd'):
            want = DIR_RIGHT
        else:
            return

        last = self.pending[-1] if self.pending else self.direction
        if want != last and want != OPPOSITE[last] and len(self.pending) < 2:
            self.pending.append(want)

    # ---------- one grid step ----------
    def do_step(self):
        if self.pending:
            self.direction = self.pending.pop(0)

        dx, dy = self.direction
        hx, hy = self.snake[0]
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game()
            return

        new_head = (nx, ny)
        ate = (new_head == self.food)
        body = self.snake if ate else self.snake[:-1]

        if new_head in body:
            self.end_game()
            return

        self.snake.insert(0, new_head)

        if ate:
            self.score += 1
            self.best = max(self.best, self.score)
            self.step_time = max(MIN_STEP, self.step_time * SPEED_UP)
            self.refresh_hud()

        while len(self.parts) < len(self.snake):
            self.parts.append(self.make_part(len(self.parts)))
        while len(self.parts) > len(self.snake):
            destroy(self.parts.pop())

        for part, cell in zip(self.parts, self.snake):
            part.position = cell_pos(*cell)

        if ate:
            self.spawn_food()

    def end_game(self):
        self.alive = False
        self.parts[0].color = color.rgb(255, 120, 120)
        game_over_text.enabled = True

    # ---------- per frame ----------
    def update(self):
        now = wall_time.perf_counter()
        dt = min(now - self.prev, 0.1)
        self.prev = now

        if self.food_entity is not None:
            self.food_entity.rotation_y += dt * 110
            self.food_entity.y = 0.45 + math.sin(now * 4.0) * 0.13

        if not self.alive:
            if key_active('r'):
                self.reset()
            return

        if key_active('escape'):
            application.quit()

        self.read_input()

        self.clock += dt
        while self.clock >= self.step_time and self.alive:
            self.clock -= self.step_time
            self.do_step()


game = SnakeGame()

# ------------------------------------------------------------------
app.run()
