from ursina import *
import math
import random

# ---------------------------------------------------------------- settings
GRID = 20                          # 20 x 20 board
HALF = (GRID - 1) / 2.0
SEG = 0.9                          # size of one snake segment
SEG_Y = SEG / 2.0                  # y so segments rest on the board
START_DELAY = 0.24                 # seconds per step (slowest)
MIN_DELAY = 0.07                   # seconds per step (fastest)
SPEED_UP = 0.007                   # delay removed per food eaten

app = Ursina(title='3D Snake', fullscreen=False, vsync=False)
window.color = Color.rgb(14, 17, 26)
window.exit_button.visible = False
window.fps_counter.enabled = False

# ---------------------------------------------------------------- lights
DirectionalLight(rotation=(48, -35, 0), color=color.rgba(255, 250, 220, 255))
AmbientLight(color=color.rgb(58, 62, 82))

# ---------------------------------------------------------------- board
Entity(model='cube', scale=(GRID, 1, GRID), position=(0, -0.5, 0),
       color=Color.rgb(36, 88, 55))
for i in range(GRID):
    for j in range(GRID):
        if (i + j) % 2 == 0:
            Entity(model='cube', scale=(1, 0.02, 1), position=(i - HALF, 0.01, j - HALF),
                   color=Color.rgb(52, 112, 72))

WALL_H = 0.8
Entity(model='cube', scale=(GRID + 2, WALL_H, 1), position=(0, WALL_H / 2, GRID / 2 + 0.5),
       color=Color.rgb(155, 104, 72))
Entity(model='cube', scale=(GRID + 2, WALL_H, 1), position=(0, WALL_H / 2, -(GRID / 2 + 0.5)),
       color=Color.rgb(155, 104, 72))
Entity(model='cube', scale=(1, WALL_H, GRID + 2), position=(GRID / 2 + 0.5, WALL_H / 2, 0),
       color=Color.rgb(140, 94, 64))
Entity(model='cube', scale=(1, WALL_H, GRID + 2), position=(-(GRID / 2 + 0.5), WALL_H / 2, 0),
       color=Color.rgb(140, 94, 64))

# ---------------------------------------------------------------- camera (looking down at an angle)
camera.position = (0, 22, -22)
camera.rotation_x = 45

# ---------------------------------------------------------------- ui
score_text = Text(text='SCORE  0', parent=camera, position=(-0.87, 0.43),
                  scale=1.7, color=color.rgb(235, 240, 255))
len_text = Text(text='', parent=camera, position=(-0.87, 0.33),
                scale=1.1, color=color.rgb(180, 190, 205))
hint_text = Text(text='', parent=camera, position=(-0.87, -0.45),
                 scale=1.1, color=color.rgb(175, 185, 200))
over_text = Text(text='', parent=camera, position=(0, 0), origin=(0, 0),
                 scale=2.6, color=color.rgb(255, 95, 95))


# ---------------------------------------------------------------- game
class SnakeGame:
    def __init__(self):
        self.ents = []
        self.cells = []
        self.food = Entity(model='cube', scale=SEG, color=color.rgb(236, 78, 78))
        self.food_cell = (0, 0)
        self.over = False
        self.reset()

    # ---------- setup ----------
    def reset(self):
        self.over = False
        self.score = 0
        self.delay = START_DELAY
        self.timer = 0.0
        self.anim = 0.0
        self.direction = Vec3(0, 0, 1)
        self.pending = None

        for e in self.ents:
            destroy(e)
        self.ents = []

        c = GRID // 2
        self.cells = [(c, c), (c - 1, c), (c - 2, c)]
        for (i, j) in self.cells:
            self.ents.append(Entity(model='cube', scale=SEG,
                                    position=(i - HALF, SEG_Y, j - HALF)))

        self.spawn_food()
        score_text.text = 'SCORE  0'
        len_text.text = 'length  %d   speed  %d%%' % (len(self.cells), 100)
        hint_text.text = 'arrows / WASD to turn     -     R to restart'
        over_text.text = ''
        self.paint()

    def paint(self):
        n = len(self.ents)
        for idx, e in enumerate(self.ents):
            t = idx / max(1, n - 1)
            if idx == 0:
                e.color = color.rgb(190, 255, 165)
            else:
                e.color = color.rgb(int(70 + 60 * t), int(215 - 95 * t), int(115 - 55 * t))

    def spawn_food(self):
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in self.cells]
        if not free:
            self.over = True
            over_text.text = 'YOU  WIN!     -     press R to play again'
            hint_text.text = ''
            return
        self.food_cell = random.choice(free)
        self.food.position = (self.food_cell[0] - HALF, SEG_Y + 0.15,
                              self.food_cell[1] - HALF)

    # ---------- input ----------
    def turn(self, dx, dz):
        ref = self.pending if self.pending is not None else self.direction
        if (dx, dz) == (-int(ref.x), -int(ref.z)):   # no 180 degree turns
            return
        self.pending = Vec3(dx, 0, dz)

    # ---------- loop ----------
    def tick(self, dt):
        self.anim += dt
        self.food.rotation_y += dt * 110
        self.food.y = SEG_Y + 0.15 + 0.08 * math.sin(self.anim * 3.5)
        if self.over:
            return
        self.timer += dt
        if self.timer >= self.delay:
            self.timer = 0.0
            self.step()

    def step(self):
        if self.pending is not None:
            self.direction = self.pending
            self.pending = None

        d = self.direction
        i = self.cells[0][0] + int(d.x)
        j = self.cells[0][1] + int(d.z)

        # wall
        if not (0 <= i < GRID and 0 <= j < GRID):
            self.end('GAME  OVER   -   you hit a wall   -   press R to restart')
            return

        eating = ((i, j) == self.food_cell)
        occupied = self.cells if eating else self.cells[:-1]
        if (i, j) in occupied:                       # self
            self.end('GAME  OVER   -   you hit yourself   -   press R to restart')
            return

        if not eating:
            destroy(self.ents.pop())
            self.cells.pop()

        self.cells.insert(0, (i, j))
        self.ents.insert(0, Entity(model='cube', scale=SEG,
                                   position=(i - HALF, SEG_Y, j - HALF)))

        if eating:
            self.score += 1
            self.delay = max(MIN_DELAY, START_DELAY - (self.score - 1) * SPEED_UP)
            score_text.text = 'SCORE  %d' % self.score
            self.spawn_food()

        len_text.text = 'length  %d   speed  %d%%' % (
            len(self.cells), int(START_DELAY / self.delay * 100))
        self.paint()

    def end(self, message):
        self.over = True
        over_text.text = message
        hint_text.text = ''
        for e in self.ents:
            e.color = color.rgb(200, 62, 62)


game = SnakeGame()


# ---------------------------------------------------------------- ursina callbacks
def update():
    game.tick(time.dt)


def input(key):
    k = key.lower()
    if k == 'r':
        game.reset()
        return
    if game.over:
        return
    if k in ('up arrow', 'w'):
        game.turn(0, 1)
    elif k in ('down arrow', 's'):
        game.turn(0, -1)
    elif k in ('left arrow', 'a'):
        game.turn(-1, 0)
    elif k in ('right arrow', 'd'):
        game.turn(1, 0)


app.run()
