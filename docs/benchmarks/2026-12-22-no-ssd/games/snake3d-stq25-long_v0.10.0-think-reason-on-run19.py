from ursina import *
import random
import math
import time

GRID = 20
BASE_INTERVAL = 0.18   # seconds per step at start
MIN_INTERVAL = 0.06    # fastest allowed step time

app = Ursina()
window.title = '3D Snake'
window.color = color.Color(30, 30, 38)

camera = Camera()
camera.position = (0, 23, -19)
camera.rotation = (50, 0, 0)

# ---------- board ----------
board = Entity(model='cube', scale=(GRID, 0.2, GRID), position=(0, -0.1, 0),
               color=color.Color(48, 52, 60))

# subtle grid lines
for i in range(GRID + 1):
    Entity(model='cube', scale=(0.03, 0.02, GRID), position=(i - GRID / 2, 0.02, 0),
           color=color.Color(70, 74, 84))
    Entity(model='cube', scale=(GRID, 0.02, 0.03), position=(0, 0.02, i - GRID / 2),
           color=color.Color(70, 74, 84))

# walls
for pos, scale in [
    ((0, 0.35, -GRID / 2 - 0.35), (GRID + 1.4, 0.7, 0.7)),
    ((0, 0.35,  GRID / 2 + 0.35), (GRID + 1.4, 0.7, 0.7)),
    ((-GRID / 2 - 0.35, 0.35, 0), (0.7, 0.7, GRID + 1.4)),
    (( GRID / 2 + 0.35, 0.35, 0), (0.7, 0.7, GRID + 1.4)),
]:
    Entity(model='cube', position=pos, scale=scale, color=color.Color(120, 70, 40))

# ---------- UI ----------
score_text = Text(text='Score: 0', position=(-0.85, 0.44), scale=1.6, color=color.white)
hint_text = Text(text='Arrows / WASD to steer', position=(-0.85, -0.44), scale=1.1,
                 color=color.Color(180, 180, 180))
over_text = Text(text='GAME OVER\nPress R to restart', position=(0, 0), scale=2.2,
                 color=color.red, enabled=False)


def cell_to_world(cell):
    x, z = cell
    return Vec3(x - GRID / 2 + 0.5, 0.5, z - GRID / 2 + 0.5)


class SnakeGame:
    def __init__(self):
        self.snake = []
        self.segments = []
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.food_pos = None
        self.food = None
        self.score = 0
        self.over = False
        self.timer = 0.0
        self.interval = BASE_INTERVAL
        self.reset()

    # ---------- setup ----------
    def make_segment(self, cell, head=False):
        return Entity(model='cube', scale=0.95,
                      color=color.Color(60, 220, 90) if head else color.green,
                      position=cell_to_world(cell))

    def spawn_food(self):
        free = [(x, z) for x in range(GRID) for z in range(GRID)
                if (x, z) not in self.snake]
        if not free:
            self.win()
            return
        self.food_pos = random.choice(free)
        if self.food:
            destroy(self.food)
        self.food = Entity(model='cube', scale=0.9, color=color.red,
                           position=cell_to_world(self.food_pos))

    def reset(self):
        for seg in self.segments:
            destroy(seg)
        if self.food:
            destroy(self.food)
        self.segments = []
        self.food = None
        self.snake = [(10, 10), (10, 9), (10, 8)]
        for i, cell in enumerate(self.snake):
            self.segments.append(self.make_segment(cell, head=(i == 0)))
        self.direction = (0, 1)
        self.pending = (0, 1)
        self.score = 0
        self.over = False
        self.timer = 0.0
        self.interval = BASE_INTERVAL
        score_text.text = 'Score: 0'
        over_text.text = 'GAME OVER\nPress R to restart'
        over_text.enabled = False
        self.spawn_food()

    # ---------- control ----------
    def steer(self, d):
        if self.over:
            return
        if d == self.pending:
            return
        if d[0] == -self.direction[0] and d[1] == -self.direction[1]:
            return  # no 180-degree turns
        self.pending = d

    # ---------- game flow ----------
    def end_game(self):
        self.over = True
        over_text.text = 'GAME OVER\nPress R to restart'
        over_text.enabled = True

    def win(self):
        self.over = True
        over_text.text = 'YOU WIN!\nPress R to restart'
        over_text.enabled = True

    def step(self):
        self.direction = self.pending
        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        if nx < 0 or nx >= GRID or nz < 0 or nz >= GRID:
            self.end_game()
            return

        eating = (nx, nz) == self.food_pos
        body = self.snake if eating else self.snake[:-1]
        if (nx, nz) in body:
            self.end_game()
            return

        self.snake.insert(0, (nx, nz))
        self.segments.insert(0, self.make_segment((nx, nz), head=True))
        if len(self.segments) > 1:
            self.segments[1].color = color.green

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(MIN_INTERVAL, BASE_INTERVAL - self.score * 0.004)
            destroy(self.food)
            self.food = None
            self.spawn_food()
        else:
            self.snake.pop()
            destroy(self.segments.pop())

    def update(self, dt):
        if self.food:
            self.food.rotation_y += dt * 120
            self.food.scale = 0.75 + 0.2 * (0.5 + 0.5 * math.sin(time.time() * 5))
        if self.over:
            return
        self.timer += dt
        if self.timer >= self.interval:
            self.timer = 0.0
            self.step()


game = SnakeGame()


def update(dt):
    game.update(dt)


def input(key):
    if game.over:
        if key == 'r':
            game.reset()
        return
    if key in ('up arrow', 'w'):
        game.steer((0, 1))
    elif key in ('down arrow', 's'):
        game.steer((0, -1))
    elif key in ('left arrow', 'a'):
        game.steer((-1, 0))
    elif key in ('right arrow', 'd'):
        game.steer((1, 0))
    elif key == 'escape':
        application.quit


app.run()
