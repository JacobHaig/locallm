from ursina import *
import math
import random

# --------------------------------------------------------------- settings
GRID = 20              # board is GRID x GRID cells
HALF = GRID / 2.0
START_LEN = 4
BASE_DELAY = 0.22      # seconds per step at the beginning
MIN_DELAY = 0.07       # fastest allowed step
SPEEDUP = 0.008        # seconds shaved off every apple

app = Ursina()
window.title = '3D Snake  (Ursina)'
window.exit_button.visible = False
window.fps_counter.enabled = False
scene.background_color = color.rgb(18, 22, 34)

# camera looks down at the board from an angle
camera.position = (0, 24, -21)
camera.rotation = (50, 0, 0)
camera.fov = 60

sun = DirectionalLight()
sun.rotation = (55, -30, 0)


# --------------------------------------------------------------- board
def build_board():
    Entity(model='plane', scale=(GRID, 1, GRID), color=color.rgb(58, 92, 60),
           double_sided=True)
    line = color.rgb(95, 135, 100)
    for i in range(GRID + 1):
        Entity(model='cube', scale=(0.04, 0.02, GRID),
               position=(-HALF + i, 0.02, 0), color=line)
        Entity(model='cube', scale=(GRID, 0.02, 0.04),
               position=(0, 0.02, -HALF + i), color=line)

    wall = color.rgb(120, 132, 165)
    h = 1.2
    Entity(model='cube', scale=(GRID + 0.8, h, 0.4), position=(0, h / 2, -HALF - 0.2), color=wall)
    Entity(model='cube', scale=(GRID + 0.8, h, 0.4), position=(0, h / 2, HALF + 0.2), color=wall)
    Entity(model='cube', scale=(0.4, h, GRID + 0.8), position=(-HALF - 0.2, h / 2, 0), color=wall)
    Entity(model='cube', scale=(0.4, h, GRID + 0.8), position=(HALF + 0.2, h / 2, 0), color=wall)


build_board()

# --------------------------------------------------------------- ui
score_text = Text(text='Score: 0', position=(-0.87, 0.45), scale=1.5, color=color.white)
speed_text = Text(text='Speed: 1.00x', position=(-0.87, 0.39), scale=1.0, color=color.gold)
help_text = Text(text='Arrows / WASD to turn     |     R to restart     |     ESC to quit',
                 position=(0, -0.45), origin=(0, 0), scale=1.0, color=color.gray)
message = Text(text='', position=(0, 0.05), origin=(0, 0), scale=1.5, color=color.orange)


# --------------------------------------------------------------- game
class SnakeGame:

    def __init__(self):
        self.segs = []
        self.food = None
        self.food_cell = None
        self.reset()

    # ---------- helpers ----------
    def cell_pos(self, cell):
        return vec3(-HALF + cell[0] + 0.5, 0.5, -HALF + cell[1] + 0.5)

    def seg_color(self, i, n):
        if i == 0:
            return color.rgb(185, 255, 120)
        t = i / max(1, n - 1)
        return color.lerp(color.rgb(60, 205, 95), color.rgb(18, 105, 60), t)

    def yaw(self, d):
        dx, dy = d
        if dx > 0:
            return 90
        if dx < 0:
            return -90
        return 0 if dy > 0 else 180

    def make_seg(self, cell, head=False, direction=(1, 0)):
        seg = Entity(model='cube', scale=1.0 if head else 0.9,
                     position=self.cell_pos(cell), color=color.green)
        seg.rotation_y = self.yaw(direction) if head else 0
        if head:
            Entity(parent=seg, model='cube', scale=(0.16, 0.16, 0.16),
                   position=(0.28, 0.20, 0.36), color=color.black)
            Entity(parent=seg, model='cube', scale=(0.16, 0.16, 0.16),
                   position=(-0.28, 0.20, 0.36), color=color.black)
        return seg

    def recolor(self):
        n = len(self.segs)
        for i, s in enumerate(self.segs):
            s.color = self.seg_color(i, n)

    def clear(self):
        for s in self.segs:
            destroy(s)
        self.segs = []
        if self.food:
            destroy(self.food)
            self.food = None

    # ---------- state ----------
    def reset(self):
        self.clear()
        self.score = 0
        self.dead = False
        self.acc = 0.0
        mid = GRID // 2
        self.cells = [(mid - i, mid) for i in range(START_LEN)]   # index 0 = head
        self.dir = (1, 0)
        self.pending = (1, 0)
        for i, c in enumerate(self.cells):
            self.segs.append(self.make_seg(c, head=(i == 0), direction=self.dir))
        self.recolor()
        self.spawn_food()
        score_text.text = 'Score: 0'
        speed_text.text = 'Speed: %.2fx' % (BASE_DELAY / self.delay())
        message.text = ''

    def spawn_food(self):
        taken = set(self.cells)
        free = [(x, y) for x in range(GRID) for y in range(GRID) if (x, y) not in taken]
        if not free:
            self.dead = True
            message.text = 'YOU WIN!\nScore: %d\n\nPress R to play again' % self.score
            return
        self.food_cell = random.choice(free)
        self.food = Entity(model='cube', scale=0.8,
                           position=self.cell_pos(self.food_cell) + vec3(0, 0.5, 0),
                           color=color.rgb(235, 60, 60))

    def delay(self):
        return max(MIN_DELAY, BASE_DELAY - SPEEDUP * self.score)

    def turn(self, d):
        cur = self.pending
        if (d[0] == -cur[0] and d[1] == -cur[1]):
            return                     # can't reverse into yourself
        if d == cur:
            return
        self.pending = d

    def die(self, why):
        self.dead = True
        for s in self.segs:
            s.color = color.rgb(220, 70, 70)
        message.text = 'GAME OVER — %s\nScore: %d\n\nPress R to restart' % (why, self.score)

    def step(self):
        self.dir = self.pending
        hx, hy = self.cells[0]
        dx, dy = self.dir
        nx, ny = hx + dx, hy + dy

        if nx < 0 or ny < 0 or nx >= GRID or ny >= GRID:
            self.die('hit the wall')
            return

        grows = (nx, ny) == self.food_cell
        body = self.cells if grows else self.cells[:-1]
        if (nx, ny) in body:
            self.die('bit yourself')
            return

        self.cells.insert(0, (nx, ny))
        self.segs.insert(0, self.make_seg((nx, ny), head=True, direction=self.dir))

        if grows:
            self.score += 1
            score_text.text = 'Score: %d' % self.score
            speed_text.text = 'Speed: %.2fx' % (BASE_DELAY / self.delay())
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.segs.pop()

        self.recolor()


game = SnakeGame()


# --------------------------------------------------------------- loop
def update():
    if 'right arrow' in held_keys or 'd' in held_keys:
        game.turn((1, 0))
    elif 'left arrow' in held_keys or 'a' in held_keys:
        game.turn((-1, 0))
    elif 'up arrow' in held_keys or 'w' in held_keys:
        game.turn((0, 1))
    elif 'down arrow' in held_keys or 's' in held_keys:
        game.turn((0, -1))

    if game.food:
        game.food.rotation_y += time.dt * 120
        p = 0.75 + 0.12 * math.sin(time.time() * 6.0)
        game.food.scale = (p, p, p)

    if game.dead:
        return

    game.acc += time.dt
    if game.acc >= game.delay():
        game.acc = 0.0
        game.step()


def input(key):
    if key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


app.run()
