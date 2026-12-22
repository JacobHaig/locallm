"""
3D Snake - a complete, playable 3D snake game for the Ursina engine.

Install:  pip install ursina
Run:      python snake3d.py

Controls:  Arrow keys / WASD  -> steer
           R                   -> restart
           ESC                 -> quit
"""

from ursina import *
import random
import math

# ------------------------------------------------------------------ settings
GRID = 20                 # 20 x 20 board
HALF = GRID / 2.0
START_INTERVAL = 0.20     # seconds per step when score == 0
MIN_INTERVAL = 0.055      # fastest allowed step (seconds)
SPEEDUP_PER_FOOD = 0.006  # how much faster each step becomes per food eaten

# ------------------------------------------------------------------ app/window
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False
window.color = color.rgb(12, 14, 22)


def shade(v):
    """Grey color helper (0..1) so we don't depend on named helpers."""
    v = int(max(0.0, min(1.0, v)) * 255)
    return color.rgb(v, v, v)


try:
    DirectionalLight(direction=Vec3(0.35, -1.0, 0.25), color=color.gray(0.9))
except Exception:
    pass

# ------------------------------------------------------------------ camera
camera.position = (0, 24, -25)
try:
    camera.look_at(Vec3(0, 0, 0))
except Exception:
    camera.rotation = (44, 0, 0)

# ------------------------------------------------------------------ board
Entity(model='plane', scale=(GRID, 1, GRID), y=-0.5, color=shade(0.14))

for i in range(GRID + 1):
    p = i - HALF
    Entity(model='cube', scale=(GRID, 0.03, 0.06), position=(0, -0.47, p), color=shade(0.33))
    Entity(model='cube', scale=(0.06, 0.03, GRID), position=(p, -0.47, 0), color=shade(0.33))

wall = shade(0.30)
Entity(model='cube', scale=(GRID + 1.0, 1.2, 0.5), position=(0, 0.10, -HALF - 0.25), color=wall)
Entity(model='cube', scale=(GRID + 1.0, 1.2, 0.5), position=(0, 0.10, HALF + 0.25), color=wall)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1.0), position=(-HALF - 0.25, 0.10, 0), color=wall)
Entity(model='cube', scale=(0.5, 1.2, GRID + 1.0), position=(HALF + 0.25, 0.10, 0), color=wall)

food = Entity(model='cube', scale=0.8, color=color.red)

# ------------------------------------------------------------------ UI
ui_root = getattr(camera, 'ui', camera)


def ui_text(txt, position, scale, col=color.white, align=None):
    if align:
        try:
            return Text(text=txt, parent=ui_root, position=position,
                        scale=scale, color=col, alignment=align)
        except TypeError:
            pass
    return Text(text=txt, parent=ui_root, position=position, scale=scale, color=col)


score_text = ui_text('SCORE: 0', (-0.88, 0.42), 0.30)
msg_text = ui_text('', (-0.30, 0.05), 0.35, color.yellow, 'center')
hint_text = ui_text('WASD / ARROWS to move    -    R to restart', (-0.88, -0.45), 0.18, shade(0.75))


# ------------------------------------------------------------------ helpers
def held(*names):
    """True if any of the given key names is currently held down."""
    for n in names:
        if n in held_keys and held_keys[n]:
            return True
    return False


# ------------------------------------------------------------------ game
class SnakeGame:
    def __init__(self):
        self.segments = []
        self.anim = 0.0
        self.reset()

    # --- board <-> world -------------------------------------------------
    def cell_pos(self, cell):
        return Vec3(cell[0] - HALF + 0.5, -0.05, cell[1] - HALF + 0.5)

    def sync(self):
        """Make the number of cube entities match the snake length."""
        while len(self.segments) < len(self.snake):
            self.segments.append(Entity(model='cube', scale=0.9))
        while len(self.segments) > len(self.snake):
            destroy(self.segments.pop())
        for i, (seg, cell) in enumerate(zip(self.segments, self.snake)):
            seg.position = self.cell_pos(cell)
            s = 0.95 if i == 0 else 0.86
            seg.scale = (s, s, s)
            seg.color = color.green if i == 0 else color.rgb(60, 190, 90)

    def spawn_food(self):
        taken = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
        if not free:
            self.finish(won=True)
            return
        self.food = random.choice(free)
        food.position = self.cell_pos(self.food)

    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments = []
        self.snake = [(11, 10), (10, 10), (9, 10)]     # snake[0] is the head
        self.direction = (1, 0)
        self.queued = []
        self.score = 0
        self.over = False
        self.timer = 0.0
        self.interval = START_INTERVAL
        self.spawn_food()
        self.sync()
        score_text.text = 'SCORE: 0'
        msg_text.text = ''
        window.title = '3D Snake'

    # --- input -----------------------------------------------------------
    def queue(self, d):
        last = self.queued[-1] if self.queued else self.direction
        if d == last:
            return
        if d[0] == -last[0] and d[1] == -last[1]:      # no 180 degree turns
            return
        if len(self.queued) < 2:
            self.queued.append(d)

    def read_input(self):
        if held('w', 'up arrow', 'up'):
            self.queue((0, 1))
        if held('s', 'down arrow', 'down'):
            self.queue((0, -1))
        if held('a', 'left arrow', 'left'):
            self.queue((-1, 0))
        if held('d', 'right arrow', 'right'):
            self.queue((1, 0))

    # --- game logic ------------------------------------------------------
    def step(self):
        if self.queued:
            self.direction = self.queued.pop(0)

        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        # wall collision
        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.finish()
            return

        eating = (nx, nz) == self.food
        body = self.snake if eating else self.snake[:-1]

        # self collision
        if (nx, nz) in body:
            self.finish()
            return

        self.snake.insert(0, (nx, nz))

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, START_INTERVAL - self.score * SPEEDUP_PER_FOOD)
            score_text.text = 'SCORE: %d' % self.score
            window.title = '3D Snake  -  Score: %d' % self.score
            self.spawn_food()
        else:
            self.snake.pop()

        self.sync()

    def finish(self, won=False):
        self.over = True
        msg_text.text = 'YOU WIN!' if won else 'GAME OVER'
        for seg in self.segments:
            seg.color = color.red
        window.title = '3D Snake  -  Score: %d  (GAME OVER - press R)' % self.score

    # --- frame -----------------------------------------------------------
    def update(self):
        self.anim += time.dt
        food.rotation_y += time.dt * 120
        food.y = -0.05 + abs(math.sin(self.anim * 3.0)) * 0.25

        if self.over:
            return

        self.read_input()
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


game = SnakeGame()


# ------------------------------------------------------------------ ursina hooks
def update():
    game.update()


def input(key):
    if key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


app.run()
