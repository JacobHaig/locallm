"""
3D Snake - single file, Ursina engine (pip install ursina).

Controls:  Arrow keys / WASD  -> steer
           R                  -> restart

The snake walks on a 20 x 20 grid.  Eat the red cube to grow and to get a
little faster.  Hitting the border or your own body ends the game.
"""

from ursina import *
import random
import math


# --------------------------------------------------------------------------
# settings
# --------------------------------------------------------------------------
GRID = 20                    # 20 x 20 cells
CELL = 1.0                   # world units per cell

START_INTERVAL = 0.20        # seconds per step at the beginning
MIN_INTERVAL = 0.07          # fastest allowed step time
SPEEDUP = 0.006              # interval reduction for every food eaten

START_DIR = (0, 1)           # +z  (away from the camera)

KEY_DIRECTIONS = (
    ('w',           (0, 1)),
    ('up arrow',    (0, 1)),
    ('s',           (0, -1)),
    ('down arrow',  (0, -1)),
    ('a',           (-1, 0)),
    ('left arrow',  (-1, 0)),
    ('d',           (1, 0)),
    ('right arrow', (1, 0)),
)

WHITE  = color.Color(1, 1, 1)
GRAY   = color.Color(0.72, 0.78, 0.86)
ORANGE = color.Color(1.00, 0.68, 0.20)

COL_FLOOR = color.Color(0.17, 0.23, 0.34)
COL_LINE  = color.Color(0.33, 0.42, 0.56)
COL_WALL  = color.Color(0.86, 0.45, 0.30)
COL_HEAD  = color.Color(0.55, 0.95, 0.55)
COL_BODY  = color.Color(0.18, 0.62, 0.28)
COL_FOOD  = color.Color(1.00, 0.28, 0.28)


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def is_held(key):
    """Safely read ursina's held_keys mapping."""
    try:
        return bool(held_keys[key])
    except Exception:
        return False


def cell_center(x, z, y=0.5):
    """World position of the centre of grid cell (x, z)."""
    return ((x - GRID / 2 + 0.5) * CELL, y, (z - GRID / 2 + 0.5) * CELL)


# --------------------------------------------------------------------------
# game
# --------------------------------------------------------------------------
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()

        self.build_board()

        self.food = Entity(model='cube', scale=0.75, color=COL_FOOD, parent=self)

        self.score_text = Text(text='', position=(-0.86, 0.44), scale=1.7,
                               color=WHITE, parent=camera)
        self.speed_text = Text(text='', position=(-0.86, 0.33), scale=1.2,
                               color=GRAY, parent=camera)
        self.hint_text = Text(text='WASD / Arrow keys to steer    -    R to restart',
                              position=(-0.86, -0.44), scale=1.1,
                              color=GRAY, parent=camera)
        self.over_text = Text(text='', position=(0, 0.10), scale=3.0,
                              color=ORANGE, parent=camera)

        self.segments = []
        self.queued = []
        self.pressed = {}
        self.timer = 0.0
        self.anim = 0.0

        self.reset()

    # -------------------------------------------------------------- board
    def build_board(self):
        half = GRID * CELL / 2

        Entity(model='cube', scale=(GRID * CELL, 0.2, GRID * CELL),
               y=-0.1, color=COL_FLOOR, parent=self)

        for i in range(GRID + 1):
            t = (i - GRID / 2) * CELL
            Entity(model='cube', scale=(GRID * CELL, 0.02, 0.05),
                   y=0.02, z=t, color=COL_LINE, parent=self)
            Entity(model='cube', scale=(0.05, 0.02, GRID * CELL),
                   x=t, y=0.02, color=COL_LINE, parent=self)

        # decorative border walls (they are only visual, the grid edge kills)
        Entity(model='cube', scale=(GRID * CELL + 1, 1.2, 0.5),
               y=0.6, z=-(half + 0.25), color=COL_WALL, parent=self)
        Entity(model='cube', scale=(GRID * CELL + 1, 1.2, 0.5),
               y=0.6, z=half + 0.25, color=COL_WALL, parent=self)
        Entity(model='cube', scale=(0.5, 1.2, GRID * CELL + 1),
               x=-(half + 0.25), y=0.6, color=COL_WALL, parent=self)
        Entity(model='cube', scale=(0.5, 1.2, GRID * CELL + 1),
               x=half + 0.25, y=0.6, color=COL_WALL, parent=self)

    # ------------------------------------------------------------- restart
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []

        mid = GRID // 2
        self.snake = [(mid, mid), (mid, mid - 1), (mid, mid - 2)]
        self.direction = START_DIR
        self.queued = []
        self.pressed = {}
        self.timer = 0.0
        self.score = 0
        self.interval = START_INTERVAL
        self.alive = True

        self.food.color = COL_FOOD
        self.over_text.text = ''

        self.spawn_food()
        self.sync_segments()
        self.update_ui()

    # --------------------------------------------------------------- food
    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.you_win()
            return
        self.food_position = random.choice(free)
        self.food.position = cell_center(*self.food_position)

    # -------------------------------------------------------- snake mesh
    def sync_segments(self):
        entities = self.segments
        snake = self.snake

        while len(entities) < len(snake):
            entities.append(Entity(model='cube', scale=0.9, color=COL_BODY, parent=self))
        while len(entities) > len(snake):
            destroy(entities.pop())

        for i, (e, cell) in enumerate(zip(entities, snake)):
            e.position = cell_center(cell[0], cell[1])
            if i == 0:
                e.color = COL_HEAD
                e.scale = 0.98
            else:
                e.color = COL_BODY
                e.scale = 0.9 - 0.25 * min(1.0, i / max(12, len(snake)))

    # ------------------------------------------------------------ steering
    def queue_direction(self, direction):
        if not self.alive:
            return
        last = self.queued[-1] if self.queued else self.direction
        if direction == last:
            return
        if len(self.queued) < 2:
            self.queued.append(direction)

    def handle_input(self):
        for key, direction in KEY_DIRECTIONS:
            now = is_held(key)
            if now and not self.pressed.get(key, False):
                self.queue_direction(direction)
            self.pressed[key] = now

        if is_held('r') and not self.pressed.get('r', False):
            self.reset()
        self.pressed['r'] = is_held('r')

    # ---------------------------------------------------------------- step
    def step(self):
        # consume the oldest valid buffered turn (no 180 degree turns)
        while self.queued:
            candidate = self.queued.pop(0)
            dx, dz = self.direction
            if candidate == (dx, dz) or candidate == (-dx, -dz):
                continue
            self.direction = candidate
            break

        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz
        eats = (nx, nz) == self.food_position

        # the last cell moves away this step unless the snake grows
        solid = self.snake if eats else self.snake[:-1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in solid:
            self.game_over()
            return

        self.snake.insert(0, (nx, nz))
        if eats:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP)
            self.spawn_food()
        else:
            self.snake.pop()

        self.sync_segments()
        self.update_ui()

    # ------------------------------------------------------------------ ui
    def update_ui(self):
        self.score_text.text = 'SCORE  %d      LENGTH  %d' % (self.score, len(self.snake))
        self.speed_text.text = 'SPEED  %.2fx' % (START_INTERVAL / self.interval)

    def game_over(self):
        self.alive = False
        self.over_text.text = 'GAME OVER    -    press R to play again'

    def you_win(self):
        self.alive = False
        self.over_text.text = 'YOU WIN!'

    # ------------------------------------------------------------ per frame
    def update(self):
        self.handle_input()

        self.anim += time.dt
        self.food.rotation_y += 120 * time.dt
        self.food.y = 0.65 + 0.15 * math.sin(self.anim * 4.0)

        if not self.alive:
            return

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


# fallback / secondary input path (used if ursina calls the global input())
def input(key):
    for k, direction in KEY_DIRECTIONS:
        if key == k:
            game.queue_direction(direction)
            return
    if key == 'r':
        game.reset()


# --------------------------------------------------------------------------
def main():
    app = App(title='3D Snake - Ursina', fullscreen=False)
    window.color = color.Color(0.05, 0.06, 0.09)
    window.exit_button.visible = False
    window.fps_counter.enabled = False

    camera.position = (0, 24, -22)
    camera.rotation = (45, 0, 0)
    camera.fov = 60

    AmbientLight(color=color.Color(0.45, 0.47, 0.55))
    DirectionalLight(direction=(0.4, -1, 0.3), color=color.Color(0.70, 0.70, 0.65))

    global game
    game = SnakeGame()

    app.run()


if __name__ == '__main__':
    main()
