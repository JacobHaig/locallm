from ursina import *
import random

# ------------------------------------------------------------------ settings
GRID = 20                  # 20 x 20 board
CELL = 1.0                 # world units per cell
START_INTERVAL = 0.28      # seconds per step at the beginning
MIN_INTERVAL = 0.085       # fastest step time allowed
SPEEDUP_PER_FOOD = 0.006   # speed gain per apple

# The camera sits on the "south" side looking towards +z and downwards,
# therefore screen-up = +z and screen-right = -x.
KEYMAP = {
    'up arrow':    (0, 1),   'w': (0, 1),
    'down arrow':  (0, -1),  's': (0, -1),
    'left arrow':  (1, 0),   'a': (1, 0),
    'right arrow': (-1, 0),  'd': (-1, 0),
}


def cell_pos(col, row, y=0.45):
    """World position of the centre of grid cell (col, row)."""
    return Vec3((col - GRID / 2 + 0.5) * CELL, y, (row - GRID / 2 + 0.5) * CELL)


# ------------------------------------------------------------------ window
app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera = Camera(position=Vec3(0, 20, -18))
camera.look_at(Vec3(0, 0, 1))
try:
    camera.fov = 60
except Exception:
    pass


# ------------------------------------------------------------------ board
def build_board():
    half = GRID * CELL / 2

    # ground plate
    Entity(model='cube', scale=(GRID * CELL + 1.2, 0.5, GRID * CELL + 1.2),
           position=(0, -0.26, 0), color=color.rgb(38, 45, 58))

    # grid lines
    line = color.rgb(66, 77, 97)
    for i in range(GRID + 1):
        p = -half + i * CELL
        Entity(model='cube', scale=(0.035, 0.035, GRID * CELL),
               position=(p, 0.02, 0), color=line)
        Entity(model='cube', scale=(GRID * CELL, 0.035, 0.035),
               position=(0, 0.02, p), color=line)

    # border walls
    t = 0.4
    wall = color.rgb(96, 66, 46)
    Entity(model='cube', scale=(GRID * CELL + 2 * t, 0.7, t),
           position=(0, 0.35, half + t / 2), color=wall)
    Entity(model='cube', scale=(GRID * CELL + 2 * t, 0.7, t),
           position=(0, 0.35, -(half + t / 2)), color=wall)
    Entity(model='cube', scale=(t, 0.7, GRID * CELL),
           position=(half + t / 2, 0.35, 0), color=wall)
    Entity(model='cube', scale=(t, 0.7, GRID * CELL),
           position=(-(half + t / 2), 0.35, 0), color=wall)


build_board()


# ------------------------------------------------------------------ game
class SnakeGame(Entity):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.cells = []
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.timer = 0.0
        self.interval = START_INTERVAL
        self.alive = True
        self.score = 0
        self.food = None
        self.food_cell = None

        self.score_text = Text(text='', position=(-0.86, 0.44), scale=1.5,
                               color=color.rgb(190, 255, 130))
        self.speed_text = Text(text='', position=(-0.86, 0.37), scale=1.0,
                               color=color.gray)
        self.state_text = Text(text='', position=(0, 0.02), scale=2.2,
                               color=color.rgb(255, 120, 120))
        Text(text='Arrow keys / WASD to steer      R to restart',
             position=(0, -0.45), scale=1.0, color=color.gray)

        self.reset()

    # ---------------- setup / reset ----------------
    def reset(self):
        for p in self.parts:
            destroy(p)
        self.parts.clear()
        self.cells.clear()
        if self.food:
            destroy(self.food)
            self.food = None
        self.food_cell = None

        col_mid = GRID // 2
        row = GRID // 2 - 2
        for c in (col_mid, col_mid - 1, col_mid - 2):
            self.cells.append((c, row))
            self.parts.append(self.make_segment((c, row), len(self.parts)))

        self.direction = (0, 1)
        self.pending = (0, 1)
        self.interval = START_INTERVAL
        self.alive = True
        self.score = 0
        self.timer = 0.0
        self.state_text.text = ''
        self.spawn_food()
        self.update_texts()

    def seg_color(self, i):
        if i == 0:
            return color.rgb(190, 255, 130)
        return color.rgb(70, 205, 115) if i % 2 else color.rgb(40, 165, 95)

    def make_segment(self, cell, i):
        s = 0.98 if i == 0 else 0.88
        return Entity(model='cube', scale=s,
                      position=cell_pos(cell[0], cell[1], y=s / 2),
                      color=self.seg_color(i))

    def spawn_food(self):
        occupied = set(self.cells)
        free = [(c, r) for c in range(GRID) for r in range(GRID)
                if (c, r) not in occupied]
        if not free:
            self.finish('YOU WIN!  press R to play again')
            return
        cell = random.choice(free)
        self.food_cell = cell
        if self.food is None:
            self.food = Entity(model='cube', scale=0.85,
                               color=color.rgb(255, 80, 80),
                               position=cell_pos(cell[0], cell[1], y=0.5))
        else:
            self.food.position = cell_pos(cell[0], cell[1], y=0.5)

    # ---------------- input ----------------
    def steer(self, new_dir):
        if not self.alive:
            return
        dx, dz = new_dir
        cdx, cdz = self.direction
        if dx == -cdx and dz == -cdz:      # no 180 degree turns
            return
        self.pending = new_dir

    # ---------------- loop ----------------
    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 110
            self.food.y = 0.5 + sin(time.time() * 3) * 0.12
        if not self.alive:
            return
        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()

    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        hcol, hrow = self.cells[0]
        ncol, nrow = hcol + dx, hrow + dz

        # wall
        if not (0 <= ncol < GRID and 0 <= nrow < GRID):
            self.finish('CRASHED INTO A WALL!  press R to restart')
            return

        new_cell = (ncol, nrow)
        eating = (new_cell == self.food_cell)

        # self collision (tail cell frees up when not growing)
        body_check = self.cells if eating else self.cells[:-1]
        if new_cell in body_check:
            self.finish('YOU BIT YOURSELF!  press R to restart')
            return

        # head becomes body, new head is added in front
        self.parts[0].color = self.seg_color(1)
        self.cells.insert(0, new_cell)
        self.parts.insert(0, self.make_segment(new_cell, 0))

        if eating:
            self.score += 1
            self.interval = max(MIN_INTERVAL, self.interval - SPEEDUP_PER_FOOD)
            self.spawn_food()
        else:
            destroy(self.parts.pop())
            self.cells.pop()

        self.update_texts()

    # ---------------- misc ----------------
    def finish(self, message):
        self.alive = False
        self.state_text.text = message
        for p in self.parts:
            p.color = color.rgb(210, 70, 70)
        if self.food:
            self.food.color = color.gray
        self.update_texts()

    def update_texts(self):
        level = int((START_INTERVAL - self.interval) / SPEEDUP_PER_FOOD) + 1
        self.score_text.text = 'Score: %d' % self.score
        self.speed_text.text = 'Speed level: %d' % level


game = SnakeGame()


def input(key):
    if key in KEYMAP:
        game.steer(KEYMAP[key])
    elif key == 'r':
        game.reset()


app.run()
