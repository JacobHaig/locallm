# 3D Snake — single-file Ursina game
# pip install ursina   ->   python snake3d.py
import math
import random
import time as pytime

from ursina import (
    Ursina, window, scene, mouse, Vec3, color, held_keys, destroy,
    Entity, Text, Camera, PerspectiveCamera, DirectionalLight,
)

# ---------------- tuning ----------------
GRID            = 20          # 20 x 20 board
HALF            = GRID / 2.0
START_INTERVAL  = 0.22        # seconds per snake step
MIN_INTERVAL    = 0.075       # fastest allowed step time
INTERVAL_PER_APPLE = 0.007    # speed-up per food eaten

DIRS = {
    'w': (0, 1), 's': (0, -1), 'a': (-1, 0), 'd': (1, 0),
    'up arrow': (0, 1), 'down arrow': (0, -1),
    'left arrow': (-1, 0), 'right arrow': (1, 0),
}


def cell_position(cell):
    """Grid cell -> world position (board centred on the origin)."""
    x, z = cell
    return Vec3(x - HALF + 0.5, 0.5, z - HALF + 0.5)


# ---------------- app / scene ----------------
app = Ursina()
window.title = '3D Snake'
window.color = color.rgb(16, 18, 26)
window.exit_button.visible = False
window.fps_counter.enabled = False
mouse.visible = False

cam = Entity(name='game_camera', position=(0, 26, -24))
cam.camera = PerspectiveCamera(field_of_view=60)

board_center = Entity(name='board_center', position=(0, 0, 0), enabled=False)
try:
    cam.look_at(board_center)          # tilt the camera down at the board
except Exception:
    cam.rotation = (45, 0, 0)

try:
    Entity(name='sun', light=DirectionalLight(), rotation=(60, -30, 0))
except Exception:
    pass


# ---------------- game ----------------
class SnakeGame(Entity):
    def __init__(self):
        super().__init__(update=self.update)
        self.segments = []
        self.cells = []
        self.food = None
        self.food_entity = None
        self.dead = False
        self.score = 0
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.step_timer = 0.0
        self.elapsed = 0.0
        self.last_wall = pytime.perf_counter()
        self.r_held = False
        self.build_board()
        self.build_ui()
        self.new_game()

    # ---------- static scenery ----------
    def build_board(self):
        Entity(model='plane', scale=(220, 1, 220), position=(0, -0.15, 0),
               color=color.rgb(22, 24, 32), unlit=True)
        Entity(model='plane', scale=(GRID, 1, GRID), position=(0, 0, 0),
               color=color.rgb(46, 52, 70))

        line = color.rgb(76, 84, 108)
        for i in range(1, GRID):
            t = i - HALF
            Entity(model='cube', scale=(0.05, 0.02, GRID), position=(t, 0.03, 0),
                   color=line, unlit=True)
            Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.03, t),
                   color=line, unlit=True)

        wall = color.rgb(150, 70, 92)
        Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.7, -(HALF + 0.5)), color=wall)
        Entity(model='cube', scale=(GRID + 2, 1.4, 1), position=(0, 0.7, (HALF + 0.5)), color=wall)
        Entity(model='cube', scale=(1, 1.4, GRID + 2), position=(-(HALF + 0.5), 0.7, 0), color=wall)
        Entity(model='cube', scale=(1, 1.4, GRID + 2), position=((HALF + 0.5), 0.7, 0), color=wall)

    # ---------- on-screen text ----------
    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.86, 0.44),
                               scale=1.6, color=color.white)
        self.speed_text = Text(text='Speed: 1.0x', position=(-0.86, 0.37),
                               scale=1.0, color=color.gray)
        Text(text='Arrows / WASD to steer   |   R to restart',
             position=(0, -0.45), scale=1.0, color=color.gray)
        self.over_text = Text(text='GAME OVER  -  press R', position=(0, 0.05),
                              scale=2.4, color=color.rgb(240, 90, 90), enabled=False)

    # ---------- lifecycle ----------
    def new_game(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        if self.food_entity:
            destroy(self.food_entity)
            self.food_entity = None

        self.cells = [(10, 10), (9, 10), (8, 10)]
        self.direction = (1, 0)
        self.pending = (1, 0)
        self.score = 0
        self.dead = False
        self.step_timer = 0.0
        self.over_text.enabled = False
        self.spawn_food()
        self.sync_snake()
        self.update_text()

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.cells]
        if not free:
            self.dead = True
            self.over_text.text = 'YOU WIN!  -  press R'
            self.over_text.enabled = True
            return
        self.food = random.choice(free)
        self.food_entity = Entity(model='cube', scale=0.8,
                                  color=color.rgb(235, 80, 80),
                                  position=cell_position(self.food))

    def game_over(self):
        self.dead = True
        for e in self.segments:
            e.color = color.rgb(200, 70, 70)
        self.over_text.enabled = True

    # ---------- stepping ----------
    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        hx, hz = self.cells[0]
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):     # hit a wall
            self.game_over()
            return

        eating = ((nx, nz) == self.food)
        body = self.cells if eating else self.cells[:-1]
        if (nx, nz) in body:                            # hit itself
            self.game_over()
            return

        self.cells.insert(0, (nx, nz))
        if eating:
            self.score += 1
            self.update_text()
            self.spawn_food()
        else:
            self.cells.pop()
        self.sync_snake()

    def sync_snake(self):
        while len(self.segments) < len(self.cells):
            self.segments.append(Entity(model='cube'))
        while len(self.segments) > len(self.cells):
            destroy(self.segments.pop())

        n = max(1, len(self.cells) - 1)
        head_col = color.rgb(90, 235, 140)
        tail_col = color.rgb(24, 130, 74)
        for i, (seg, cell) in enumerate(zip(self.segments, self.cells)):
            seg.position = cell_position(cell)
            seg.scale = 1.0 if i == 0 else 0.92
            seg.color = color.lerp(head_col, tail_col, i / n)

    def update_text(self):
        self.score_text.text = 'Score: {}'.format(self.score)
        mult = START_INTERVAL / max(MIN_INTERVAL,
                                    START_INTERVAL - self.score * INTERVAL_PER_APPLE)
        self.speed_text.text = 'Speed: {:.1f}x'.format(mult)

    # ---------- per-frame ----------
    def update(self):
        now = pytime.perf_counter()
        dt = now - self.last_wall
        self.last_wall = now
        dt = min(dt, 0.1)
        self.elapsed += dt

        # restart (edge detected)
        r = held_keys.get('r', 0)
        if r and not self.r_held:
            self.r_held = True
            self.new_game()
        elif not r:
            self.r_held = False

        # steering
        if not self.dead:
            for key, direction in DIRS.items():
                if held_keys.get(key, 0):
                    if direction != (-self.direction[0], -self.direction[1]):
                        self.pending = direction
                    break

        # step-by-step movement, getting faster as the snake grows
        if not self.dead:
            self.step_timer += dt
            interval = max(MIN_INTERVAL,
                           START_INTERVAL - self.score * INTERVAL_PER_APPLE)
            if self.step_timer >= interval:
                self.step_timer = 0.0
                self.step()

        # food animation
        if self.food_entity:
            self.food_entity.rotation_y += 120 * dt
            pulse = 0.72 + 0.1 * math.sin(self.elapsed * 6.0)
            self.food_entity.scale = pulse
            self.food_entity.y = 0.55 + 0.08 * math.sin(self.elapsed * 4.0)

        # camera shake on death
        if self.dead:
            k = 0.12 * max(0.0, 1.0 - self.elapsed * 0.0)
            cam.position = (random.uniform(-k, k) + 0, 26 + random.uniform(-k, k), -24)


game = SnakeGame()
app.run()
