from ursina import *
import math
import random

# ==========================================================================
#  3D SNAKE  --  single file, Ursina engine   (pip install ursina)
# ==========================================================================

GRID         = 20            # 20 x 20 board
CELL         = 1.0           # world size of a single cell
BOARD        = GRID * CELL
HALF         = BOARD / 2.0

START_DELAY  = 0.16          # seconds per step at the start
MIN_DELAY    = 0.055         # fastest allowed step
SPEED_UP     = 0.0055        # seconds removed from the delay per apple
QUEUE_MAX    = 2             # how many turns may be buffered

DIRECTIONS = {'up': (0, -1), 'down': (0, 1), 'left': (-1, 0), 'right': (1, 0)}

KEYMAP = {
    'w': 'up',   'z': 'up',   'up arrow': 'up',    'arrow up': 'up',
    's': 'down', 'down arrow': 'down', 'arrow down': 'down',
    'a': 'left', 'left arrow': 'left',  'arrow left': 'left',
    'd': 'right','right arrow': 'right','arrow right': 'right',
}


# --------------------------------------------------------------- helpers
def cell_center(i):
    """World coordinate of the centre of cell i along one axis."""
    return (i - (GRID - 1) * 0.5) * CELL


def cell_position(gx, gz, y=0.5):
    return Vec3(cell_center(gx), y, cell_center(gz))


def mix(c1, c2, t):
    return color.rgb(int(c1.r + (c2.r - c1.r) * t),
                     int(c1.g + (c2.g - c1.g) * t),
                     int(c1.b + (c2.b - c1.b) * t))


# ---------------------------------------------------------- window / view
app = Ursina()
window.title = '3D Snake'
try:
    window.exit_button.visible = False
    window.fps_counter.enabled = False
except Exception:
    pass

scene.background_color = color.rgb(13, 17, 26)

camera.position = (0, 16, 19)
camera.fov = 55
camera.look_at(Vec3(0, 0, 1.5))


# -------------------------------------------------------------- the board
def build_board():
    Entity(model='cube', scale=(BOARD, 0.3, BOARD), position=(0, -0.15, 0),
           color=color.rgb(22, 27, 38))

    # checkerboard strips
    for i in range(GRID):
        tone = 28 if i % 2 == 0 else 37
        Entity(model='cube', scale=(CELL, 0.02, BOARD),
               position=(cell_center(i), 0.01, 0),
               color=color.rgb(tone, tone + 6, tone + 15))

    # grid lines
    line_color = color.rgb(66, 92, 122)
    for i in range(GRID + 1):
        p = -HALF + i * CELL
        Entity(model='cube', scale=(0.035, 0.02, BOARD),
               position=(p, 0.03, 0), color=line_color)
        Entity(model='cube', scale=(BOARD, 0.02, 0.035),
               position=(0, 0.03, p), color=line_color)

    # walls
    wall = color.rgb(58, 84, 120)
    t = 0.35
    Entity(model='cube', scale=(BOARD + 2 * t, 0.6, t),
           position=(0, 0.3, -(HALF + t / 2)), color=wall)
    Entity(model='cube', scale=(BOARD + 2 * t, 0.6, t),
           position=(0, 0.3,  (HALF + t / 2)), color=wall)
    Entity(model='cube', scale=(t, 0.6, BOARD + 2 * t),
           position=(-(HALF + t / 2), 0.3, 0), color=wall)
    Entity(model='cube', scale=(t, 0.6, BOARD + 2 * t),
           position=( (HALF + t / 2), 0.3, 0), color=wall)


build_board()

# ------------------------------------------------------------------- HUD
score_text     = Text(text='SCORE 0', position=(-0.87, 0.44), origin=(-0.5, 0.5),
                      scale=1.5, color=color.rgb(170, 255, 190))
length_text    = Text(text='', position=(-0.87, 0.38), origin=(-0.5, 0.5),
                      scale=1.0, color=color.rgb(160, 170, 185))
speed_text     = Text(text='', position=(0.87, 0.44), origin=(0.5, 0.5),
                      scale=1.3, color=color.rgb(255, 205, 120))
hint_text      = Text(text='W A S D  /  ARROW KEYS  to steer          R  to restart',
                      position=(-0.87, -0.45), origin=(-0.5, -0.5),
                      scale=0.95, color=color.rgb(140, 150, 165))
game_over_text = Text(text='', position=(0, 0), origin=(0, 0),
                      scale=2.2, color=color.rgb(255, 95, 95))


# ----------------------------------------------------------------- game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.apple = Entity(model='cube', scale=0.78, color=color.rgb(236, 72, 90))
        self.apple_y = 0.62
        self.segments = []
        self.reset()

    # ----------------------------------------------------------- lifecycle
    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments = []

        mid = GRID // 2
        self.snake = [(mid, mid), (mid - 1, mid), (mid - 2, mid), (mid - 3, mid)]
        self.direction = DIRECTIONS['right']
        self.queue = []
        self.score = 0
        self.eaten = 0
        self.delay = START_DELAY
        self.timer = 0.0
        self.alive = True

        game_over_text.text = ''
        self.place_apple()
        self.refresh()
        self.refresh_hud()

    def end_game(self, message, won=False):
        if not self.alive:
            return
        self.alive = False
        self.refresh()
        head = 'YOU WIN!' if won else 'GAME OVER'
        game_over_text.text = '{0}\n\n{1}\n\nSCORE  {2}\n\nPress  R  to play again'.format(
            head, message, self.score)

    # -------------------------------------------------------------- visuals
    def place_apple(self):
        taken = set(self.snake)
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in taken]
        if not free:
            self.end_game('The board is completely full!', won=True)
            return
        self.apple_cell = random.choice(free)
        self.apple.position = cell_position(self.apple_cell[0],
                                            self.apple_cell[1],
                                            y=self.apple_y)

    def refresh(self):
        n = len(self.snake)

        while len(self.segments) < n:
            self.segments.append(Entity(model='cube'))
        while len(self.segments) > n:
            destroy(self.segments.pop())

        for i, seg in enumerate(self.segments):
            gx, gz = self.snake[i]
            seg.position = cell_position(gx, gz)
            if i == 0:
                seg.scale = 0.98
                seg.color = (color.rgb(150, 255, 165) if self.alive
                             else color.rgb(255, 85, 85))
            else:
                t = i / float(max(1, n - 1))
                seg.scale = 0.9 - 0.15 * t
                seg.color = (mix(color.rgb(60, 225, 135), color.rgb(25, 120, 175), t)
                             if self.alive else color.rgb(150, 60, 60))

    def refresh_hud(self):
        score_text.text = 'SCORE  {0}'.format(self.score)
        length_text.text = 'LENGTH  {0}'.format(len(self.snake))
        speed_text.text = 'SPEED  {0:.1f}x'.format(START_DELAY / self.delay)

    # ---------------------------------------------------------------- logic
    def step(self):
        if self.queue:
            self.direction = self.queue.pop(0)

        hx, hz = self.snake[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        if not (0 <= nx < GRID and 0 <= nz < GRID):
            self.end_game('You crashed into a wall.')
            return

        eats = ((nx, nz) == self.apple_cell)
        body = self.snake if eats else self.snake[:-1]
        if (nx, nz) in body:
            self.end_game('You bit yourself.')
            return

        self.snake.insert(0, (nx, nz))

        if eats:
            self.eaten += 1
            self.score += 1
            self.delay = max(MIN_DELAY, START_DELAY - self.eaten * SPEED_UP)
            self.place_apple()
            if not self.alive:
                return
        else:
            self.snake.pop()

        self.refresh()
        self.refresh_hud()

    # --------------------------------------------------------------- update
    def update(self):
        self.apple.rotation_y += 90 * time.dt
        self.apple.y = self.apple_y + 0.12 * math.sin(time.real_time * 4.0)

        if not self.alive:
            return

        self.timer += time.dt
        steps = 0
        while self.timer >= self.delay and self.alive and steps < 4:
            self.timer -= self.delay
            self.step()
            steps += 1

    # ---------------------------------------------------------------- input
    def input(self, key):
        k = str(key).lower().replace('-', ' ').replace('_', ' ').strip()

        if k == 'r':
            self.reset()
            return

        if not self.alive:
            return

        direction_name = KEYMAP.get(k)
        if direction_name is None:
            return

        target = self.queue[-1] if self.queue else self.direction
        if direction_name == target:
            return
        nx, nz = DIRECTIONS[direction_name]
        if (nx == -target[0]) and (nz == -target[1]):
            return
        if len(self.queue) >= QUEUE_MAX:
            return
        self.queue.append(direction_name)


game = SnakeGame()

app.run()
