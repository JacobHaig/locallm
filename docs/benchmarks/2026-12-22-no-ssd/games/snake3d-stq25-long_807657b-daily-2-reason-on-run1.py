"""
3D Snake -- a complete, playable snake game on a 20x20 grid rendered in 3D.

Requires:  pip install ursina
Run:       python snake3d.py

Controls:
    Arrow keys / W A S D ..... steer the snake
    R ........................ restart
    ESC ...................... quit
"""

from ursina import *
import random
import math

# ------------------------------------------------------------------ settings
GRID       = 20          # the board is GRID x GRID cells
CELL       = 1.0         # world units per cell
STEP_START = 0.20        # seconds per move at the beginning
STEP_MIN   = 0.07        # fastest allowed move
STEP_DEC   = 0.0055      # how much faster each apple makes the snake

DIRS = {
    'up':    (0,  1),
    'down':  (0, -1),
    'left':  (-1, 0),
    'right': (1,  0),
}

KEYMAP = {
    'up arrow':    'up',    'up': 'up', 'w': 'up',
    'down arrow':  'down',  'down': 'down', 's': 'down',
    'left arrow':  'left',  'left': 'left', 'a': 'left',
    'right arrow': 'right', 'right': 'right', 'd': 'right',
}


def lerp3(a, b, t):
    """Linear interpolation between two Vec3s."""
    return Vec3(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t)


# ------------------------------------------------------------------ window
app = App(title='3D Snake')
window.color = color.Hex('#101820')
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Camera(position=(0, 24, -24), rotation=(45, 0, 0), fov=65)

# ------------------------------------------------------------------ board
board = Entity(model='plane', scale=(GRID, 1, GRID), color=color.Hex('#263243'), y=0)

line_color = color.Hex('#3a4a60')
for i in range(GRID + 1):
    t = -GRID / 2 + i
    Entity(model='cube', scale=(0.05, 0.02, GRID), position=(t, 0.02, 0), color=line_color)
    Entity(model='cube', scale=(GRID, 0.02, 0.05), position=(0, 0.02, t), color=line_color)

wall_color = color.Hex('#8d3b3b')
half = GRID / 2 + 0.35
for position, scale in (
        ((0, 0.4, -half), (GRID + 0.7, 0.8, 0.7)),
        ((0, 0.4,  half), (GRID + 0.7, 0.8, 0.7)),
        ((-half, 0.4, 0), (0.7, 0.8, GRID + 0.7)),
        (( half, 0.4, 0), (0.7, 0.8, GRID + 0.7))):
    Entity(model='cube', position=position, scale=scale, color=wall_color)

# ------------------------------------------------------------------ hud
score_text = Text(text='SCORE  0', position=(-0.86, 0.45), scale=1.6, color=color.white)
speed_text = Text(text='SPEED  1.00x', position=(-0.86, 0.40), scale=1.1, color=color.Hex('#9fb6c9'))
hint_text  = Text(text='Arrows / WASD to steer   |   R to restart   |   ESC to quit',
                  position=(-0.86, -0.45), scale=1.0, color=color.Hex('#7d8b99'))
message    = Text(text='', position=(0, 0), scale=2.2, color=color.Hex('#ff6b6b'))


# ------------------------------------------------------------------ game
class SnakeGame(Entity):
    SEG_SCALE = 0.90
    SEG_Y     = 0.45

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.segments = []
        self.food = None
        self.food_mesh = None
        self.food_cell = None
        self.cells = []
        self.prev_cells = []
        self.direction = DIRS['right']
        self.queue = []
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.reset()

    # ---------------------------------------------------------- helpers
    def pos_of(self, x, z, y=0.0):
        """Grid cell (x, z) -> world position."""
        return Vec3((x - (GRID - 1) / 2) * CELL, y, (z - (GRID - 1) / 2) * CELL)

    @property
    def step_time(self):
        return max(STEP_MIN, STEP_START - STEP_DEC * self.score)

    def update_hud(self):
        score_text.text = 'SCORE  {}'.format(self.score)
        speed_text.text = 'SPEED  {:.2f}x'.format(STEP_START / self.step_time)

    # ---------------------------------------------------------- setup
    def reset(self):
        for e in self.segments:
            destroy(e)
        self.segments = []
        if self.food is not None:
            destroy(self.food)
            self.food = None
            self.food_mesh = None

        mid = GRID // 2
        self.cells = [(mid + 1, mid), (mid, mid), (mid - 1, mid)]   # head first
        self.prev_cells = list(self.cells)
        self.direction = DIRS['right']
        self.queue = []
        self.score = 0
        self.alive = True
        self.timer = 0.0
        self.message_shown = False

        for i, (x, z) in enumerate(self.cells):
            e = Entity(model='cube', scale=self.SEG_SCALE,
                       position=self.pos_of(x, z, self.SEG_Y), color=color.green)
            self.segments.append(e)

        self.segments[0].color = color.Hex('#7ee787')
        self.segments[0].scale = 0.98
        self.spawn_food()

        message.text = ''
        message.color = color.Hex('#ff6b6b')
        self.update_hud()

    def spawn_food(self):
        taken = set(self.cells)
        free = [(x, z) for x in range(GRID) for z in range(GRID) if (x, z) not in taken]
        if not free:                       # board completely filled -> win
            self.win()
            return

        x, z = random.choice(free)
        self.food_cell = (x, z)
        self.food = Entity(position=self.pos_of(x, z))
        self.food_mesh = Entity(parent=self.food, model='cube', scale=0.75,
                                y=0.55, color=color.Hex('#ffb703'))

    # ---------------------------------------------------------- input
    def queue_direction(self, direction):
        last = self.queue[-1] if self.queue else self.direction
        if direction == last:
            return
        if direction[0] == -last[0] and direction[1] == -last[1]:
            return                                   # no 180 degree turns
        if len(self.queue) < 2:
            self.queue.append(direction)

    def input(self, key):
        k = key.lower()
        if k == 'r':
            self.reset()
            return
        if k == 'escape':
            application.quit()
            return
        direction = KEYMAP.get(k)
        if direction and self.alive:
            self.queue_direction(DIRS[direction])

    # ---------------------------------------------------------- logic
    def step(self):
        """Perform one grid step. Returns True if the snake may keep moving."""
        if self.queue:
            d = self.queue.pop(0)
            if d != self.direction and not (d[0] == -self.direction[0] and d[1] == -self.direction[1]):
                self.direction = d

        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:      # wall
            self.crash(nx, nz)
            return False
        if (nx, nz) in self.cells:                            # itself
            self.crash(nx, nz)
            return False

        self.cells.insert(0, (nx, nz))

        if (nx, nz) == self.food_cell:                        # eat
            self.score += 1
            destroy(self.food)
            self.food = None
            self.food_mesh = None
            self.spawn_food()
            while len(self.segments) < len(self.cells):       # grow
                x, z = self.cells[-1]
                self.segments.append(Entity(model='cube', scale=self.SEG_SCALE,
                                            position=self.pos_of(x, z, self.SEG_Y),
                                            color=color.green))
            self.update_hud()
        else:
            self.cells.pop()                                  # keep length

        return True

    def interpolate(self, a=1.0):
        """Smoothly slide every segment from its old cell to its new one."""
        prev = self.prev_cells
        for i, e in enumerate(self.segments):
            cur = self.cells[i]
            old = prev[i] if i < len(prev) else prev[-1]
            e.position = lerp3(self.pos_of(old[0], old[1], self.SEG_Y),
                               self.pos_of(cur[0], cur[1], self.SEG_Y), a)

    def crash(self, nx, nz):
        self.alive = False
        tx, tz = clamp(nx, 0, GRID - 1), clamp(nz, 0, GRID - 1)
        self.segments[0].position = lerp3(self.pos_of(self.cells[0][0], self.cells[0][1], self.SEG_Y),
                                          self.pos_of(tx, tz, self.SEG_Y), 0.9)
        for e in self.segments:
            e.color = color.Hex('#e05555')
        if self.food is not None:
            destroy(self.food)
            self.food = None
            self.food_mesh = None
        message.color = color.Hex('#ff6b6b')
        message.text = 'GAME OVER   --   press  R  to restart'

    def win(self):
        self.alive = False
        message.color = color.Hex('#7ee787')
        message.text = 'YOU FILLED THE BOARD!   --   press  R  to restart'

    # ---------------------------------------------------------- update
    def update(self):
        # animated food
        if self.food is not None:
            t = time()
            self.food_mesh.y = 0.55 + math.sin(t * 3.0) * 0.16
            self.food_mesh.rotation_y = (t * 90.0) % 360

        if not self.alive:
            return

        self.timer += time.dt
        if self.timer >= self.step_time:
            self.timer = 0.0
            self.prev_cells = list(self.cells)
            if self.step():
                self.interpolate(clamp(self.timer / self.step_time, 0, 1))


game = SnakeGame()
app.run()
