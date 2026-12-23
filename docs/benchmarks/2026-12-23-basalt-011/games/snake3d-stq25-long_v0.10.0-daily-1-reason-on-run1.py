"""
3D Snake - a complete, playable Snake game built with the Ursina engine.

Install:  pip install ursina
Run:      python snake3d.py

Controls: Arrow keys / WASD to steer, R to restart, ESC to quit.
"""

from ursina import *
import random

# held_keys is a dict of currently pressed keys in Ursina.
try:
    from ursina import held_keys
except Exception:  # pragma: no cover - fall back if unavailable
    held_keys = {}

# ---------------------------------------------------------------- config ---
GRID = 20                  # 20 x 20 cells
CELL = 1.0                  # world size of one cell
START_LENGTH = 4
START_STEP_TIME = 0.20      # seconds per snake step (speed)
MIN_STEP_TIME = 0.07        # fastest allowed step time
SPEED_UP = 0.006            # how much faster each apple makes the snake
SEGMENT_SCALE = 0.9

HEAD_COLOR = color.Color(190, 255, 130)
BODY_COLOR = color.Color(40, 175, 75)
FOOD_COLOR = color.Color(235, 70, 70)
WALL_COLOR = color.Color(115, 60, 60)
GRID_COLOR = color.Color(70, 78, 92)

DIR_KEYS = {
    'up arrow':    (0, 1),
    'w':           (0, 1),
    'down arrow':  (0, -1),
    's':           (0, -1),
    'left arrow':  (-1, 0),
    'a':           (-1, 0),
    'right arrow': (1, 0),
    'd':           (1, 0),
}
OPPOSITE = {(1, 0): (-1, 0), (-1, 0): (1, 0), (0, 1): (0, -1), (0, -1): (0, 1)}

# ---------------------------------------------------------------- window ---
app = Ursina()
window.title = '3D Snake'
window.color = color.Color(22, 26, 34)
window.border_mode = 'windowed'
window.exit_button.visible = False
window.fps_counter.enabled = False

# camera looks down at the board from an angle
cam = Camera(position=(0, 24, -24), rotation=(45, 0, 0))

# ---------------------------------------------------------- static board ---
Entity(model='cube', scale=(GRID, 0.2, GRID),
       position=(0, -0.1, 0), color=color.Color(45, 50, 60))

for i in range(GRID + 1):
    t = -GRID / 2 + i
    Entity(model='cube', scale=(GRID + 0.1, 0.05, 0.06),
           position=(0, 0.03, t), color=GRID_COLOR)
    Entity(model='cube', scale=(0.06, 0.05, GRID + 0.1),
           position=(t, 0.03, 0), color=GRID_COLOR)

t = GRID / 2 + 0.3
Entity(model='cube', scale=(0.6, 0.7, GRID + 1.2), position=(-t, 0.25, 0), color=WALL_COLOR)
Entity(model='cube', scale=(0.6, 0.7, GRID + 1.2), position=(t, 0.25, 0), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 1.2, 0.7, 0.6), position=(0, 0.25, -t), color=WALL_COLOR)
Entity(model='cube', scale=(GRID + 1.2, 0.7, 0.6), position=(0, 0.25, t), color=WALL_COLOR)


# ------------------------------------------------------------------ game ---
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.hud_score = Text(text='', parent=cam.ui, position=(-0.87, 0.44),
                              scale=1.4, color=color.white)
        self.hud_help = Text(text='Arrows / WASD steer    |    R restart    |    ESC quit',
                             parent=cam.ui, position=(0, -0.46), scale=1.0,
                             color=color.light_gray, anchor='center')
        self.hud_message = Text(text='', parent=cam.ui, position=(0, 0.02),
                                scale=2.4, color=color.red, anchor='center')
        self.segments = []
        self.food = None
        self.food_cell = None
        self.reset()

    # ------------------------------------------------------------ helpers --
    def cell_pos(self, cell):
        return ((cell[0] - (GRID - 1) / 2) * CELL, 0.5,
                (cell[1] - (GRID - 1) / 2) * CELL)

    def make_segment(self, cell, is_head=False):
        return Entity(model='cube', scale=(SEGMENT_SCALE,) * 3,
                      position=self.cell_pos(cell),
                      color=HEAD_COLOR if is_head else BODY_COLOR,
                      parent=self)

    def update_hud(self):
        self.hud_score.text = 'Score: %d      Speed: %.1f cells/s' % (
            self.score, 1.0 / self.interval)

    # -------------------------------------------------------------- setup --
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        if self.food is not None:
            destroy(self.food)
            self.food = None

        cx, cy = GRID // 2, GRID // 2
        # head is the rightmost cell, body trails to the left
        self.snake = [(cx + START_LENGTH - 1 - i, cy) for i in range(START_LENGTH)]
        for i, cell in enumerate(self.snake):
            self.segments.append(self.make_segment(cell, is_head=(i == 0)))

        self.direction = (1, 0)
        self.score = 0
        self.interval = START_STEP_TIME
        self.timer = 0.0
        self.alive = True
        self.hud_message.text = ''
        self.update_hud()
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in occupied]
        if not free:
            self.end_game('YOU WIN!\nPress R to play again')
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=(0.9,) * 3,
                           position=self.cell_pos(self.food_cell),
                           color=FOOD_COLOR, parent=self)

    def end_game(self, message):
        self.alive = False
        self.hud_message.text = message

    # --------------------------------------------------------------- step --
    def step(self):
        head = self.snake[0]
        new = (head[0] + self.direction[0], head[1] + self.direction[1])

        # wall collision
        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.end_game('GAME OVER\nCrashed into a wall\n\nPress R to restart')
            return

        eats = (new == self.food_cell)
        # tail cell is vacated this step unless we grow
        checked = self.snake if eats else self.snake[:-1]
        if new in checked:
            self.end_game('GAME OVER\nAte yourself\n\nPress R to restart')
            return

        self.snake.insert(0, new)
        old_head = self.segments[0] if self.segments else None
        cube = self.make_segment(new, is_head=True)
        self.segments.insert(0, cube)
        if old_head is not None:
            old_head.color = BODY_COLOR

        if eats:
            self.score += 1
            self.interval = max(MIN_STEP_TIME, self.interval - SPEED_UP)
            destroy(self.food)
            self.food = None
            self.update_hud()
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

    # -------------------------------------------------------------- input --
    def poll_input(self):
        """Allow a direction to be steered while the key is held."""
        for key in reversed(key_stack):
            if key in DIR_KEYS and key in held_keys:
                new_dir = DIR_KEYS[key]
                if new_dir != OPPOSITE[self.direction]:
                    self.direction = new_dir
                break

    # ------------------------------------------------------------- update --
    def update(self):
        if self.food is not None:
            self.food.rotation_y += time.dt * 120
            self.food.rotation_x += time.dt * 60

        if not self.alive:
            return

        self.poll_input()
        self.timer += time.dt
        while self.timer >= self.interval and self.alive:
            self.timer -= self.interval
            self.step()


key_stack = []      # order in which direction keys were pressed (most recent last)


def input(key):
    if key in DIR_KEYS:
        if key in key_stack:
            key_stack.remove(key)
        key_stack.append(key)
    elif key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


game = SnakeGame()
app.run()
