"""
3D Snake - a complete, playable snake game in a single file.

engine : Ursina  (pip install ursina)
board  : 20 x 20 grid, camera looking down at an angle
control: Arrow keys / WASD to steer,  R to restart
"""

from ursina import *
import math
import random

# ------------------------------------------------------------------ settings
GRID = 20                       # 20 x 20 cells
START_LENGTH = 3                # initial snake length
BASE_STEP = 0.25                # seconds per move at the start
MIN_STEP = 0.075                # fastest move allowed
SPEEDUP_PER_POINT = 0.008       # seconds removed per point of score

UP    = (0, 1)
DOWN  = (0, -1)
LEFT  = (-1, 0)
RIGHT = (1, 0)

KEYMAP = {
    'up arrow': UP,    'w': UP,
    'down arrow': DOWN,'s': DOWN,
    'left arrow': LEFT,'a': LEFT,
    'right arrow': RIGHT,'d': RIGHT,
}


def mix(a, b, t):
    return a + (b - a) * t


def cell_position(cell):
    """World position of the centre of a grid cell (cell = (x, z))."""
    x, z = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


# --------------------------------------------------------------------- game
class SnakeGame(Entity):

    def __init__(self):
        super().__init__()

        self.cells = []              # grid coords, head first
        self.snake = []              # entities, head first
        self.buffer = []             # queued direction changes
        self.prev_keys = {}
        self.timer = 0.0
        self.score = 0
        self.alive = True
        self.direction = RIGHT
        self.food_cell = None
        self.game_over_text = None

        self.build_world()
        self.build_ui()
        self.reset()

    # ---------------------------------------------------------------- setup
    def build_world(self):
        # floor
        Entity(model='plane', scale=(GRID, 1, GRID), color=Color(0.13, 0.30, 0.19))

        # grid lines
        grid_color = Color(0.22, 0.44, 0.29)
        for i in range(GRID + 1):
            p = -GRID / 2 + i
            Entity(model='cube', scale=(0.05, 0.02, GRID), position=(p, 0.011, 0), color=grid_color)
            Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.011, p), color=grid_color)

        # walls (hitting them = game over)
        wall_color = Color(0.32, 0.34, 0.44)
        half = GRID / 2 + 0.5
        Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.6, half), color=wall_color)
        Entity(model='cube', scale=(GRID + 2, 1.2, 1), position=(0, 0.6, -half), color=wall_color)
        Entity(model='cube', scale=(1, 1.2, GRID), position=(half, 0.6, 0), color=wall_color)
        Entity(model='cube', scale=(1, 1.2, GRID), position=(-half, 0.6, 0), color=wall_color)

        # food
        self.food = Entity(model='cube', scale=0.8, color=Color(1, 0.36, 0.24))

    def build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.86, 0.44),
                               scale=1.4, color=Color(0.9, 1.0, 0.9))
        self.speed_text = Text(text='Speed  x1.00', position=(-0.86, 0.38),
                               scale=1.0, color=Color(0.7, 0.8, 0.7))
        Text(text='Steer: Arrow keys / WASD        Restart: R',
             position=(-0.86, -0.44), scale=1.0, color=Color(0.6, 0.65, 0.72))
        Text(text='3 D   S N A K E', position=(0, 0.44), origin=(0, 0),
             scale=1.5, color=Color(0.55, 0.9, 0.5))

    def reset(self):
        for entity in self.snake:
            destroy(entity)
        if self.game_over_text:
            destroy(self.game_over_text)

        self.snake = []
        self.game_over_text = None
        self.cells = [(6, 10), (5, 10), (4, 10)]      # head first
        self.direction = RIGHT
        self.buffer = []
        self.prev_keys = {}
        self.timer = 0.0
        self.score = 0
        self.alive = True

        for i in range(len(self.cells)):
            self.snake.append(self.make_segment(i, len(self.cells)))

        self.spawn_food()
        self.refresh_text()

    # ------------------------------------------------------------- segments
    def segment_color(self, index, total):
        if index == 0:
            return Color(0.55, 0.95, 0.40)
        t = index / max(total - 1, 1)
        return Color(mix(0.30, 0.08, t), mix(0.80, 0.40, t), mix(0.30, 0.18, t))

    def make_segment(self, index, total):
        cell = self.cells[index]
        if index == 0:
            entity = Entity(model='cube', scale=0.95)
            Entity(parent=entity, model='cube', scale=0.16,
                   position=(-0.22, 0.22, 0.40), color=color.black)
            Entity(parent=entity, model='cube', scale=0.16,
                   position=(0.22, 0.22, 0.40), color=color.black)
        else:
            entity = Entity(model='cube', scale=0.85)
        entity.color = self.segment_color(index, total)
        entity.position = cell_position(cell)
        return entity

    # ----------------------------------------------------------------- food
    def spawn_food(self):
        occupied = set(self.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in occupied]
        if not free:
            self.finish('YOU WIN!\nthe board is completely full', Color(0.5, 1.0, 0.6))
            return
        self.food_cell = random.choice(free)
        self.food.position = cell_position(self.food_cell)

    # -------------------------------------------------------------- helpers
    def step_time(self):
        return max(MIN_STEP, BASE_STEP - SPEEDUP_PER_POINT * self.score)

    def refresh_text(self):
        self.score_text.text = 'Score: {}'.format(self.score)
        self.speed_text.text = 'Speed  x{:.2f}'.format(BASE_STEP / self.step_time())

    def finish(self, message, color):
        self.alive = False
        self.snake[0].color = Color(1, 0.30, 0.30)
        self.game_over_text = Text(text=message, origin=(0, 0.5), scale=2,
                                   position=(0, 0.05), color=color)

    # ---------------------------------------------------------------- input
    def handle_input(self):
        for key, direction in KEYMAP.items():
            pressed = held_keys[key]
            if pressed and not self.prev_keys.get(key, False) and len(self.buffer) < 3:
                self.buffer.append(direction)
            self.prev_keys[key] = pressed

        r = held_keys['r']
        if r and not self.prev_keys.get('r', False):
            self.reset()
        self.prev_keys['r'] = r

        if held_keys['escape']:
            application.quit()

    # ----------------------------------------------------------------- loop
    def update(self):
        self.handle_input()

        if self.food is not None:
            self.food.rotation_y += time.dt * 110
            pulse = 0.8 + 0.10 * math.sin(time.time() * 7)
            self.food.scale = (pulse, pulse, pulse)

        if not self.alive:
            return

        self.timer += time.dt
        steps = 0
        while self.timer >= self.step_time() and self.alive and steps < 5:
            steps += 1
            self.timer -= self.step_time()
            self.step()

    # ----------------------------------------------------------------- step
    def step(self):
        # apply a queued direction change (never 180 degrees, never no-op)
        while self.buffer:
            candidate = self.buffer.pop(0)
            if candidate == self.direction or candidate == (-self.direction[0], -self.direction[1]):
                continue
            self.direction = candidate
            break

        head = self.cells[0]
        dx, dz = self.direction
        nxt = (head[0] + dx, head[1] + dz)

        # wall
        if not (0 <= nxt[0] < GRID and 0 <= nxt[1] < GRID):
            self.finish('GAME OVER\nscore {}\npress R to restart'.format(self.score),
                        Color(1, 0.35, 0.35))
            return

        eating = (nxt == self.food_cell)
        # the tail cell is vacated this step unless the snake grows
        body_to_check = self.cells if eating else self.cells[:-1]

        # self collision
        if nxt in body_to_check:
            self.finish('GAME OVER\nscore {}\npress R to restart'.format(self.score),
                        Color(1, 0.35, 0.35))
            return

        # move
        self.cells.insert(0, nxt)
        if eating:
            self.score += 1
            self.snake.append(self.make_segment(len(self.snake), len(self.cells) + 1))
            self.spawn_food()
            self.refresh_text()
        else:
            self.cells.pop()

        for index, (entity, cell) in enumerate(zip(self.snake, self.cells)):
            entity.position = cell_position(cell)
            entity.color = self.segment_color(index, len(self.snake))

        self.snake[0].rotation_y = math.degrees(math.atan2(dx, dz))


# ------------------------------------------------------------------- engine
app = Ursina(title='3D Snake', fullscreen=False, vsync=True)

window.exit_button.visible = False
window.fps_counter.enabled = False
window.set_background_color(Color(0.07, 0.09, 0.13))

camera.position = (0, 19, -23)
camera.rotation = (40, 0, 0)
camera.fov = 55

AmbientLight(color=Color(0.45, 0.48, 0.55))
PointLight(position=(0, 16, -14), color=Color(1, 0.98, 0.9), range=60)

SnakeGame()
app.run()
