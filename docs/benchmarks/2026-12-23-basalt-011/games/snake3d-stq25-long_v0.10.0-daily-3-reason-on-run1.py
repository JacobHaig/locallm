from ursina import *
import random
import math
import time as clock

# --------------------------------------------------------------- config ----
GRID       = 20                 # board is GRID x GRID cells
HALF       = (GRID - 1) / 2.0   # world offset so the board is centred on origin
SEG        = 0.9                # size of one snake segment cube
START_LEN  = 3
BASE_DELAY = 0.24               # seconds per step at score 0
MIN_DELAY  = 0.07               # fastest possible step time
DELAY_STEP = 0.007              # how much faster the game gets per food eaten

DIRS     = {'up': (0, 1), 'down': (0, -1), 'left': (-1, 0), 'right': (1, 0)}
OPPOSITE = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
KEYMAP   = {
    'up arrow':    'up',    'w': 'up',    'W': 'up',
    'down arrow':  'down',  's': 'down',  'S': 'down',
    'left arrow':  'left',  'a': 'left',  'A': 'left',
    'right arrow': 'right', 'd': 'right', 'D': 'right',
}

# ----------------------------------------------------------------- app -----
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 19, -19)   # up and behind the board ...
camera.rotation_x = 45           # ... looking down at an angle towards the middle
camera.fov = 75


class SnakeGame(Entity):
    """All game logic + visuals."""

    def __init__(self):
        super().__init__()
        self.last_time = clock.perf_counter()
        self.elapsed   = 0.0
        self.prev_keys = {}
        self.snake     = []          # list of cube entities (head first)
        self.cells     = []          # list of (x, z) grid coords (head first)

        self._build_board()
        self._build_ui()

        self.food = Entity(model='cube', scale=0.8, color=color.red,
                           position=(0, 0.55, 0))

        self.reset()

    # ------------------------------------------------------------ helpers --
    def wp(self, cx, cz, y=0.5):
        """Grid cell -> world position."""
        return Vec3(cx - HALF, y, cz - HALF)

    def _build_board(self):
        Entity(model='plane', scale=(GRID, 1, GRID), position=(0, -0.02, 0),
               color=color(35, 60, 40))

        line_col = color(75, 115, 80)
        for i in range(GRID + 1):
            c = i - HALF - 0.5
            Entity(model='cube', scale=(0.05, 0.03, GRID), position=(c, 0.01, 0),
                   color=line_col)
            Entity(model='cube', scale=(GRID, 0.03, 0.05), position=(0, 0.01, c),
                   color=line_col)

        edge = HALF + 0.5
        wall = color.maroon
        Entity(model='cube', scale=(GRID + 1, 0.9, 0.4), position=(0, 0.3, -(edge + 0.2)), color=wall)
        Entity(model='cube', scale=(GRID + 1, 0.9, 0.4), position=(0, 0.3,  (edge + 0.2)), color=wall)
        Entity(model='cube', scale=(0.4, 0.9, GRID + 1), position=(-(edge + 0.2), 0.3, 0), color=wall)
        Entity(model='cube', scale=(0.4, 0.9, GRID + 1), position=( (edge + 0.2), 0.3, 0), color=wall)

    def _build_ui(self):
        self.score_text = Text(text='Score: 0', position=(-0.87, 0.44),
                               scale=1.8, color=color.white)
        self.speed_text = Text(text='', position=(-0.87, 0.38),
                               scale=1.0, color=color.gray)
        self.help_text = Text(text='Arrows / WASD to steer   |   R to restart   |   ESC to quit',
                              position=(-0.87, -0.46), scale=1.0, color=color.gray)
        self.over_text = Text(text='', position=(0, 0.08), scale=2.0, color=color.orange)

    # ------------------------------------------------------------- state --
    def reset(self):
        for ent in self.snake:
            ent.destroy()
        self.snake = []
        self.cells = []

        col, row = GRID // 2, GRID // 2
        for i in range(START_LEN):
            cell = (col, row - i)              # body trails downwards, head faces +z
            self.cells.append(cell)
            self.snake.append(Entity(model='cube', scale=SEG,
                                     position=self.wp(*cell),
                                     color=color.green, parent=self))

        self.dir_key   = 'up'
        self.direction = DIRS['up']
        self.score     = 0
        self.delay     = BASE_DELAY
        self.timer     = 0.0
        self.dead      = False
        self.over_text.text = ''
        self.food.enabled   = True
        self.spawn_food()
        self._sync()
        self._update_hud()

    def spawn_food(self):
        taken = set(self.cells)
        free  = [(x, z) for x in range(GRID) for z in range(GRID)
                 if (x, z) not in taken]
        if not free:                                   # board completely filled
            self.dead = True
            self.food.enabled = False
            self.over_text.text = 'YOU WIN!  -  press R to play again'
            return
        cell = random.choice(free)
        self.food_cell  = cell
        self.food.position = self.wp(*cell, y=0.55)
        self.food.enabled  = True

    def _sync(self):
        for i, (ent, (cx, cz)) in enumerate(zip(self.snake, self.cells)):
            ent.position = self.wp(cx, cz)
            if i == 0:
                ent.color = color.lime
            else:
                ent.color = color.green if i % 2 else color.dark_green

    def _update_hud(self):
        self.score_text.text = 'Score: {}'.format(self.score)
        self.speed_text.text = 'Speed: {:.1f} steps/sec'.format(1.0 / self.delay)

    def die(self):
        self.dead = True
        self.food.enabled = False
        self.over_text.text = 'GAME OVER  -  score {}  -  press R to restart'.format(self.score)
        for ent in self.snake:
            ent.color = color.maroon

    # -------------------------------------------------------------- step --
    def step(self):
        hx, hz = self.cells[0]
        dx, dz = self.direction
        nx, nz = hx + dx, hz + dz

        will_grow = ((nx, nz) == self.food_cell)

        occupied = set(self.cells)
        if not will_grow:                     # the tail cell frees up this step
            occupied.discard(self.cells[-1])

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in occupied:
            self.die()
            return

        self.cells.insert(0, (nx, nz))

        if will_grow:
            self.score += 1
            tail = self.cells[-1]              # keep the tail -> snake grows by one
            self.snake.append(Entity(model='cube', scale=SEG,
                                     position=self.wp(*tail),
                                     color=color.green, parent=self))
            self.delay = max(MIN_DELAY, BASE_DELAY - DELAY_STEP * self.score)
            self.spawn_food()
            self._update_hud()
        else:
            self.snake.pop().destroy()

        self._sync()

    # --------------------------------------------------------------- i/o --
    def _handle_keys(self):
        pressed = []
        for key, action in KEYMAP.items():
            now = held_keys.get(key, 0)
            if now and not self.prev_keys.get(key, 0):
                pressed.append(action)
            self.prev_keys[key] = now

        r_now = held_keys.get('r', 0)
        if r_now and not self.prev_keys.get('r', 0):
            self.reset()
        self.prev_keys['r'] = r_now

        if held_keys.get('escape', 0):
            application.quit()

        for action in pressed:                 # ignore instant 180 degree turns
            if OPPOSITE[action] != self.dir_key:
                self.dir_key   = action
                self.direction = DIRS[action]

    # ------------------------------------------------------------ update --
    def update(self):
        now = clock.perf_counter()
        dt  = min(now - self.last_time, 0.1)
        self.last_time = now
        self.elapsed  += dt

        self._handle_keys()

        if self.dead:
            return

        self.food.y = 0.55 + 0.12 * math.sin(self.elapsed * 5.0)
        self.food.rotation_y += 120 * dt

        self.timer += dt
        while self.timer >= self.delay and not self.dead:
            self.timer -= self.delay
            self.step()


game = SnakeGame()
app.run()
