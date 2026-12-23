from ursina import *
import random
from collections import deque

GRID = 20
HALF = GRID / 2 - 0.5


def to_world(x, z):
    return Vec3(x - HALF, 0.55, z - HALF)


app = Ursina()
window.title = '3D Snake'
window.exit_button.visible = False
window.fps_counter.enabled = False

camera.position = (0, 24, -22)
camera.rotation_x = 47
camera.fov = 45

# --- board ---
floor = Entity(model='plane', scale=(GRID + 4, 1, GRID + 4),
               position=(0, -0.06, 0), color=color.gray.dark)

for x in range(GRID):
    for z in range(GRID):
        Entity(model='cube', scale=(1, 0.1, 1), position=(x - HALF, 0, z - HALF),
               color=color.gray.light if (x + z) % 2 else color.gray.lighter)

# --- walls ---
wall_color = color.maroon
Entity(model='cube', scale=(GRID + 1.2, 1, 0.6), position=(0, 0.5, -HALF - 0.85), color=wall_color)
Entity(model='cube', scale=(GRID + 1.2, 1, 0.6), position=(0, 0.5, HALF + 0.85), color=wall_color)
Entity(model='cube', scale=(0.6, 1, GRID + 1.2), position=(-HALF - 0.85, 0.5, 0), color=wall_color)
Entity(model='cube', scale=(0.6, 1, GRID + 1.2), position=(HALF + 0.85, 0.5, 0), color=wall_color)

# --- HUD ---
score_text = Text(text='', position=(-0.85, 0.45), scale=1.8, color=color.white)
hint_text = Text(text='Arrows / WASD to steer', position=(-0.85, -0.43), scale=1.2,
                 color=color.gray.lighter)
gameover_text = Text(text='', position=(0, 0.12), scale=3, color=color.orange, origin=(0, 0))


class SnakeGame:
    def __init__(self):
        self.segments = []
        self.pending = deque()
        self.food = None
        self.food_pos = None
        self.reset()

    def reset(self):
        for s in self.segments:
            destroy(s)
        self.segments.clear()
        if self.food:
            destroy(self.food)
            self.food = None
        gameover_text.text = ''

        self.snake = [(10, 9), (9, 9), (8, 9)]          # index 0 = head
        self.direction = (0, 1)
        self.pending.clear()
        self.timer = 0
        self.interval = 0.22
        self.score = 0
        self.alive = True

        for i, (x, z) in enumerate(self.snake):
            c = Entity(model='cube', scale=(0.92, 0.92, 0.92), position=to_world(x, z),
                       color=color.green.lighter if i == 0 else color.green)
            self.segments.append(c)

        score_text.text = f'Score: {self.score}'
        self.spawn_food()

    def spawn_food(self):
        occupied = set(self.snake)
        while True:
            pos = (random.randint(0, GRID - 1), random.randint(0, GRID - 1))
            if pos not in occupied:
                break
        self.food_pos = pos
        self.food = Entity(model='cube', scale=(0.8, 0.8, 0.8), position=to_world(*pos),
                           color=color.orange)

    def queue_direction(self, d):
        if not self.alive:
            return
        last = self.pending[-1] if self.pending else self.direction
        reverse = (-last[0], -last[1])
        if d != reverse and d != last and d not in self.pending:
            self.pending.append(d)

    def game_over(self):
        self.alive = False
        gameover_text.text = 'GAME OVER\nPress R to restart'

    def move(self):
        if self.pending:
            self.direction = self.pending.popleft()

        dx, dz = self.direction
        hx, hz = self.snake[0]
        nx, nz = hx + dx, hz + dz

        eating = (nx, nz) == self.food_pos
        body = self.snake if eating else self.snake[:-1]

        if not (0 <= nx < GRID and 0 <= nz < GRID) or (nx, nz) in body:
            self.game_over()
            return

        # add new head
        self.segments[0].color = color.green
        head = Entity(model='cube', scale=(0.92, 0.92, 0.92), position=to_world(nx, nz),
                      color=color.green.lighter)
        self.segments.insert(0, head)
        self.snake.insert(0, (nx, nz))

        if eating:
            self.score += 1
            score_text.text = f'Score: {self.score}'
            self.interval = max(0.08, 0.22 - self.score * 0.006)
            destroy(self.food)
            self.spawn_food()
        else:
            tail = self.segments.pop()
            self.snake.pop()
            destroy(tail)

    def update(self):
        if not self.alive:
            return
        if self.food:
            self.food.y = 0.55 + sin(time.time() * 4) * 0.12
            self.food.rotation_y += time.dt * 90

        self.timer += time.dt
        if self.timer >= self.interval:
            self.timer -= self.interval
            self.move()


game = SnakeGame()


def update():
    game.update()


def input(key):
    if key in ('up arrow', 'w'):
        game.queue_direction((0, 1))
    elif key in ('down arrow', 's'):
        game.queue_direction((0, -1))
    elif key in ('left arrow', 'a'):
        game.queue_direction((-1, 0))
    elif key in ('right arrow', 'd'):
        game.queue_direction((1, 0))
    elif key == 'r':
        game.reset()
    elif key == 'escape':
        application.quit()


app.run()
