"""
3D Snake for the Ursina engine (pip install ursina).

Controls:  Arrow keys / WASD to steer,  R to restart,  window close button to exit.
"""

from ursina import *
import math
import random

# ----------------------------------------------------------------- settings
GRID = 20                 # 20 x 20 board
HALF = GRID / 2.0
SEGMENT_SCALE = 0.9

HEAD_COLOR = color.rgb(170, 255, 140)
BODY_COLOR = color.rgb(40, 190, 95)
DEAD_COLOR = color.rgb(210, 85, 85)
FOOD_COLOR = color.rgb(235, 70, 70)
WALL_COLOR = color.rgb(95, 100, 120)
FLOOR_COLOR = color.rgb(35, 58, 42)
LINE_COLOR = color.rgb(72, 118, 84)

DIRS = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
KEYMAP = {
    'up': ('up arrow', 'w'),
    'down': ('down arrow', 's'),
    'left': ('left arrow', 'a'),
    'right': ('right arrow', 'd'),
}

try:                                    # optional backup input source
    from ursina import held_keys
except ImportError:
    held_keys = None


def cell_position(x, y):
    """Grid cell (x, y) -> world position (grid is centred on the origin)."""
    return Vec3(x - HALF + 0.5, 0.5, y - HALF + 0.5)


# ----------------------------------------------------------------- game
class SnakeGame(Entity):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.segments = []
        self.food = None
        self.food_cell = None
        self.build_board()
        self.score_text = Text(text='Score: 0', position=(-0.86, 0.44),
                               scale=2, color=color.white)
        self.hint_text = Text(text='Arrow keys / WASD to steer   -   R restarts',
                              position=(-0.86, -0.46), scale=1.4,
                              color=color.light_gray)
        self.message_text = Text(text='', position=(0, 0.10), scale=3,
                                 color=color.red)
        self.sub_text = Text(text='', position=(0, 0.0), scale=1.6,
                             color=color.orange)
        self.message_text.enabled = False
        self.sub_text.enabled = False
        self.reset()

    # ---------------------------------------------------------- board
    def build_board(self):
        Cube(parent=self, position=(0, -0.1, 0), scale=(GRID, 0.2, GRID),
             color=FLOOR_COLOR)
        for i in range(GRID + 1):
            o = i - HALF
            Cube(parent=self, position=(o, 0.02, 0), scale=(0.05, 0.05, GRID),
                 color=LINE_COLOR)
            Cube(parent=self, position=(0, 0.02, o), scale=(GRID, 0.05, 0.05),
                 color=LINE_COLOR)
        t = 0.5
        Cube(parent=self, position=(0, 0.4, -HALF - t / 2),
             scale=(GRID + 2 * t, 0.8, t), color=WALL_COLOR)
        Cube(parent=self, position=(0, 0.4, HALF + t / 2),
             scale=(GRID + 2 * t, 0.8, t), color=WALL_COLOR)
        Cube(parent=self, position=(-HALF - t / 2, 0.4, 0),
             scale=(t, 0.8, GRID), color=WALL_COLOR)
        Cube(parent=self, position=(HALF + t / 2, 0.4, 0),
             scale=(t, 0.8, GRID), color=WALL_COLOR)

    # ---------------------------------------------------------- state
    def reset(self):
        for segment in self.segments:
            destroy(segment)
        self.segments = []
        if self.food is not None:
            destroy(self.food)
            self.food = None
            self.food_cell = None

        self.cells = [(10, 10), (10, 9), (10, 8)]   # head first
        self.direction = 'up'
        self.turn_queue = []
        self.game_over = False
        self.move_timer = 0.0
        self.score = 0

        for i, cell in enumerate(self.cells):
            self.segments.append(Cube(parent=self,
                                      position=cell_position(*cell),
                                      scale=SEGMENT_SCALE,
                                      color=HEAD_COLOR if i == 0 else BODY_COLOR))
        self.spawn_food()
        self.score_text.text = 'Score: 0'
        self.message_text.enabled = False
        self.sub_text.enabled = False

    def interval(self):
        """Seconds per step - the snake gets faster as the score grows."""
        return max(0.07, 0.25 - 0.008 * self.score)

    # ---------------------------------------------------------- food
    def spawn_food(self):
        free = [(x, y) for x in range(GRID) for y in range(GRID)
                if (x, y) not in self.cells]
        if not free:
            self.end_game('You filled the whole board!')
            return
        x, y = random.choice(free)
        self.food_cell = (x, y)
        self.food = Cube(parent=self, position=cell_position(x, y),
                         scale=0.6, color=FOOD_COLOR)

    # ---------------------------------------------------------- input
    def queue_direction(self, name):
        if self.game_over:
            return
        last = self.turn_queue[-1] if self.turn_queue else self.direction
        if name == last or name == OPPOSITE[last]:
            return
        if len(self.turn_queue) < 2:
            self.turn_queue.append(name)

    # ---------------------------------------------------------- step
    def step(self):
        if self.turn_queue:
            self.direction = self.turn_queue.pop(0)

        dx, dy = DIRS[self.direction]
        hx, hy = self.cells[0]
        nx, ny = hx + dx, hy + dy

        if not (0 <= nx < GRID and 0 <= ny < GRID):
            self.end_game('You crashed into a wall!')
            return

        eating = (nx, ny) == self.food_cell
        body = self.cells if eating else self.cells[:-1]
        if (nx, ny) in body:
            self.end_game('You crashed into yourself!')
            return

        self.cells.insert(0, (nx, ny))
        self.segments.insert(0, Cube(parent=self, position=cell_position(nx, ny),
                                     scale=SEGMENT_SCALE, color=HEAD_COLOR))

        if eating:
            self.score += 1
            self.score_text.text = 'Score: {}'.format(self.score)
            destroy(self.food)
            self.food = None
            self.food_cell = None
            self.spawn_food()
        else:
            self.cells.pop()
            destroy(self.segments.pop())

        for i, segment in enumerate(self.segments):
            segment.color = HEAD_COLOR if i == 0 else BODY_COLOR

    def end_game(self, message):
        self.game_over = True
        self.message_text.text = 'GAME OVER'
        self.sub_text.text = '{}    Press R to restart'.format(message)
        self.message_text.enabled = True
        self.sub_text.enabled = True
        for segment in self.segments:
            segment.color = DEAD_COLOR

    # ---------------------------------------------------------- frame
    def update(self):
        if self.food is not None:
            self.food.rotation_y += 120 * dt
            self.food.y = 0.55 + 0.15 * abs(math.sin(time * 3.0))

        if self.game_over:
            return

        self.move_timer += dt
        if self.move_timer >= self.interval():
            self.move_timer = 0.0
            self.step()


# ----------------------------------------------------------------- app
app = Ursina()
game = SnakeGame()

camera.position = (0, 22, -20)
camera.rotation = (50, 0, 0)
camera.fov = 60

_held = set()


def input(key):
    """Key presses (arrow keys / WASD / R)."""
    for name, keys in KEYMAP.items():
        if key in keys:
            game.queue_direction(name)
            return
    if key == 'r':
        game.reset()


def update():
    """Backup polling of held keys, in case key events are not delivered."""
    if held_keys is None:
        return
    pressed = set()
    for name, keys in KEYMAP.items():
        for k in keys:
            if held_keys.get(k):
                pressed.add(name)
                break
    for name in pressed - _held:
        game.queue_direction(name)
    _held[:] = pressed


app.run()
