from ursina import *
import random

GRID = 20
WALL_H = 1.0

app = Ursina()
window.title = '3D Snake'

# Camera looking down at an angle
camera.position = (0, 24, 24)
camera.look_at(Vec3(0, 0, 0))

def cell_to_world(i, j):
    return Vec3(i - GRID / 2 + 0.5, 0.5, j - GRID / 2 + 0.5)

# ---------- Board ----------
tile_a = Color(70, 70, 75)
tile_b = Color(45, 45, 50)
for i in range(GRID):
    for j in range(GRID):
        Entity(model='plane', scale=1,
               position=(i - GRID / 2 + 0.5, 0, j - GRID / 2 + 0.5),
               color=tile_a if (i + j) % 2 == 0 else tile_b,
               collider=None)

wall_color = Color(100, 100, 110)
half = GRID / 2
for pos, scl in [((0, WALL_H / 2, -half - 0.5), (GRID + 2, WALL_H, 1)),
                 ((0, WALL_H / 2,  half + 0.5), (GRID + 2, WALL_H, 1)),
                 ((-half - 0.5, WALL_H / 2, 0), (1, WALL_H, GRID + 2)),
                 (( half + 0.5, WALL_H / 2, 0), (1, WALL_H, GRID + 2))]:
    Entity(model='cube', position=pos, scale=scl, color=wall_color, collider=None)

Text(text='Arrows / WASD to steer   |   R to restart',
     position=(-0.85, -0.45), scale=1.2, color=color.white)

# ---------- Game ----------
class Game:
    def __init__(self):
        self.score_text = Text(text='Score: 0', position=(-0.85, 0.45),
                               scale=2, color=color.white)
        self.over_text = Text(text='GAME OVER\n\nPress R to restart',
                              origin=(0, 0), position=(0, 0),
                              scale=4, color=color.red)
        self.over_text.enabled = False
        self.segments = []
        self.food = None
        self.reset()

    def reset(self):
        for e in self.segments:
            destroy(e)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.food = None
        c = GRID // 2
        self.body = [(c, c), (c - 1, c), (c - 2, c)]
        self.direction = (1, 0)
        self.queued = None
        self.dead = False
        self.score = 0
        self.acc = 0.0
        for idx, cell in enumerate(self.body):
            seg = Entity(model='cube', scale=0.9, position=cell_to_world(*cell),
                         color=color.yellow if idx == 0 else color.green,
                         collider=None)
            self.segments.append(seg)
        self.over_text.enabled = False
        self.score_text.text = 'Score: 0'
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.body)
        free = [(i, j) for i in range(GRID) for j in range(GRID)
                if (i, j) not in occupied]
        if not free:
            return self.game_over()
        self.food_pos = random.choice(free)
        self.food = Entity(model='cube', scale=0.9,
                           position=cell_to_world(*self.food_pos),
                           color=color.red, collider=None)

    def step_interval(self):
        return max(0.08, 0.25 - self.score * 0.006)

    def game_over(self):
        self.dead = True
        self.over_text.enabled = True

    def step(self):
        if self.queued:
            qx, qz = self.queued
            dx, dz = self.direction
            if (qx, qz) != (-dx, -dz):
                self.direction = (qx, qz)
            self.queued = None

        dx, dz = self.direction
        hx, hz = self.body[0]
        new = (hx + dx, hz + dz)

        if not (0 <= new[0] < GRID and 0 <= new[1] < GRID):
            self.game_over()
            return

        growing = (new == self.food_pos)
        cells = set(self.body)
        if not growing:
            cells.discard(self.body[-1])
        if new in cells:
            self.game_over()
            return

        self.body.insert(0, new)
        seg = Entity(model='cube', scale=0.9, position=cell_to_world(*new),
                     color=color.green, collider=None)
        self.segments.insert(0, seg)
        self.segments[0].color = color.yellow

        if growing:
            self.score += 1
            self.score_text.text = f'Score: {self.score}'
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            old = self.segments.pop()
            destroy(old)

    def update(self):
        if self.food:
            self.food.rotation_y += time.dt * 120
            self.food.y = 0.6 + sin(time.time() * 5) * 0.15
        if self.dead:
            return
        self.acc += time.dt
        if self.acc >= self.step_interval():
            self.acc = 0.0
            self.step()

game = Game()

KEYS = {'up arrow': (0, -1), 'w': (0, -1),
        'down arrow': (0, 1), 's': (0, 1),
        'left arrow': (-1, 0), 'a': (-1, 0),
        'right arrow': (1, 0), 'd': (1, 0)}

def input(key):
    if key == 'r':
        game.reset()
    elif key in KEYS and not game.dead:
        game.queued = KEYS[key]

def update():
    game.update()

app.run()
