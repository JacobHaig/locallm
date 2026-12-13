from ursina import *
import random

# ---------------- Constants ----------------
GRID = 20                     # 20x20 board
CELL = 1.0                    # world size of one cell
BASE_SPEED = 4.0              # steps per second at start
SPEED_GAIN = 0.15             # speed added per food eaten
MAX_SPEED = 12.0

# ---------------- App / Scene ----------------
app = Ursina()
window.title = '3D Snake'
window.borderless = False

sky.color = color.rgb(20, 20, 35)

# Camera looking down at an angle
camera.position = (0, 24, 17)
camera.rotation = (58, 0, 0)

# Board floor
floor = Entity(model='cube', color=color.rgb(30, 90, 40), scale=(GRID * CELL, 0.2, GRID * CELL),
               position=(0, -0.1, 0), collider=None)

# Checker pattern overlay for readability
for gx in range(GRID):
    for gy in range(GRID):
        if (gx + gy) % 2 == 0:
            Entity(model='cube', color=color.rgb(38, 110, 50),
                   scale=(CELL, 0.02, CELL),
                   position=(cellToWorld(gx)[0], 0.02, cellToWorld(gx)[1]),
                   collider=None)

# Walls
wall_h = 1.0
wall_mat = color.rgb(120, 120, 130)
half = GRID * CELL / 2
Entity(model='cube', color=wall_mat, scale=(GRID * CELL + 0.6, wall_h, 0.3), position=(0, wall_h / 2,  half + 0.15), collider=None)
Entity(model='cube', color=wall_mat, scale=(GRID * CELL + 0.6, wall_h, 0.3), position=(0, wall_h / 2, -half - 0.15), collider=None)
Entity(model='cube', color=wall_mat, scale=(0.3, wall_h, GRID * CELL + 0.6), position=( half + 0.15, wall_h / 2, 0), collider=None)
Entity(model='cube', color=wall_mat, scale=(0.3, wall_h, GRID * CELL + 0.6), position=(-half - 0.15, wall_h / 2, 0), collider=None)

# Score text
score_text = Text(text='Score: 0', position=(-0.87, 0.45), origin=(-0.5, 0.5),
                  scale=1.6, color=color.white)
speed_text = Text(text='', position=(-0.87, 0.38), origin=(-0.5, 0.5),
                  scale=1.2, color=color.light_gray)
gameover_text = Text(text='', position=(0, 0.5), origin=(0.5, 0.5),
                     scale=2.5, color=color.red)

# ---------------- Helpers ----------------
def cellToWorld(col, row):
    """Convert grid coordinates (0..GRID-1) to world x,z."""
    return ((col - GRID / 2 + 0.5) * CELL, (row - GRID / 2 + 0.5) * CELL)

# ---------------- Game State ----------------
class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        # Clear old segments / food
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)

        self.segments = []
        self.food = None
        self.direction = Vec3(1, 0, 0)      # moving +x initially
        self.dir_queue = []
        self.score = 0
        self.speed = BASE_SPEED
        self.step_timer = 0.0
        self.game_over = False

        # Start snake: 3 segments in the middle
        start_row = GRID // 2
        start_col = GRID // 2 - 2
        self.body_cells = [(start_col, start_row),
                           (start_col - 1, start_row),
                           (start_col - 2, start_row)]
        for i, (c, r) in enumerate(self.body_cells):
            col = color.rgb(0, 200, 80) if i == 0 else color.rgb(0, 150, 60)
            e = Entity(model='cube', color=col, scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                       position=(cellToWorld(c, r)[0], CELL * 0.5, cellToWorld(c, r)[1]),
                       collider=None)
            self.segments.append(e)

        self.spawn_food()
        self.update_score_text()
        gameover_text.text = ''

    def spawn_food(self):
        free = [(c, r) for c in range(GRID) for r in range(GRID) if (c, r) not in self.body_cells]
        if not free:
            self.win()
            return
        c, r = random.choice(free)
        self.food = Entity(model='cube', color=color.rgb(230, 60, 60),
                           scale=(CELL * 0.8, CELL * 0.8, CELL * 0.8),
                           position=(cellToWorld(c, r)[0], CELL * 0.5, cellToWorld(c, r)[1]),
                           collider=None)
        self.food.anim = animate('rotation_y', 0, 360, duration=2, loop=True,
                                 curve=curve.linear)
        self.food.anim2 = animate('y', CELL * 0.5, CELL * 0.7, duration=0.6,
                                  loop=True, direction='alternate')

    def queue_direction(self, new_dir):
        last = self.dir_queue[-1] if self.dir_queue else self.direction
        # Prevent reversing into yourself
        if new_dir + last == Vec3(0, 0, 0):
            return
        if new_dir == last:
            return
        if len(self.dir_queue) < 3:
            self.dir_queue.append(new_dir)

    def step(self):
        if self.game_over:
            return

        if self.dir_queue:
            self.direction = self.dir_queue.pop(0)

        head = self.body_cells[0]
        nx, nz = head[0] + int(self.direction.x), head[1] + int(self.direction.z)

        # Wall collision
        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.die()
            return

        new_head = (nx, nz)
        # Self collision (ignore tail tip because it moves away, unless we grow)
        growing = (new_head == (self.food.x / 1 + GRID / 2 - 0.5, 0))  # placeholder, replaced below
        food_cell = None
        if self.food:
            fc = int(round(self.food.x / CELL + GRID / 2 - 0.5))
            fr = int(round(self.food.z / CELL + GRID / 2 - 0.5))
            food_cell = (fc, fr)
        growing = (new_head == food_cell)

        check_cells = self.body_cells if growing else self.body_cells[:-1]
        if new_head in check_cells:
            self.die()
            return

        # Move: insert new head
        self.body_cells.insert(0, new_head)
        hx, hz = cellToWorld(nx, nz)
        head_ent = Entity(model='cube', color=color.rgb(0, 220, 90),
                          scale=(CELL * 0.95, CELL * 0.95, CELL * 0.95),
                          position=(hx, CELL * 0.5, hz), collider=None)
        self.segments.insert(0, head_ent)

        # Eat food?
        if food_cell == new_head:
            self.score += 1
            self.speed = min(MAX_SPEED, BASE_SPEED + self.score * SPEED_GAIN)
            self.update_score_text()
            if self.food:
                destroy(self.food)
                self.food = None
            self.spawn_food()
        else:
            # Remove tail
            self.body_cells.pop()
            tail = self.segments.pop()
            destroy(tail)

    def die(self):
        self.game_over = True
        gameover_text.text = 'GAME OVER\nPress R to restart'
        for s in self.segments:
            s.color = color.rgb(200, 60, 60)

    def win(self):
        self.game_over = True
        gameover_text.text = 'YOU WIN!\nPress R to restart'

    def update_score_text(self):
        score_text.text = f'Score: {self.score}'
        speed_text.text = f'Speed: {self.speed:.1f}'

# ---------------- Input ----------------
def queue_dir(x, z):
    if game and not game.game_over:
        game.queue_direction(Vec3(x, 0, z))

def input(key):
    if key in ('up arrow', 'w'):
        queue_dir(0, -1)
    if key in ('down arrow', 's'):
        queue_dir(0, 1)
    if key in ('left arrow', 'a'):
        queue_dir(-1, 0)
    if key in ('right arrow', 'd'):
        queue_dir(1, 0)
    if key == 'r':
        game.reset()

# ---------------- Main loop ----------------
game = Game()

def update():
    if game.game_over:
        return
    game.step_timer += time.dt
    interval = 1.0 / game.speed
    while game.step_timer >= interval and not game.game_over:
        game.step_timer -= interval
        game.step()

app.run()
